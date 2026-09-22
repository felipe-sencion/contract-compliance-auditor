"""Core agent logic — invokes Bedrock Claude for contract compliance analysis.

Runs in one of two modes:

* **Live mode** — invokes Claude on Amazon Bedrock (requires AWS credentials
  with Bedrock access).
* **Demo mode** — a deterministic, credential-free path (`src/demo_audit.py`)
  that computes the same findings directly from the data. Selected automatically
  when Bedrock is unavailable, or forced with the environment variable
  ``DEMO_MODE=1``. This lets the app be deployed and clicked through publicly at
  zero cost while still demonstrating the ground-truth evaluation harness.
"""

import json
import logging
import os
from typing import Any

from .config import AWS_REGION, BEDROCK_MODEL_ID, MAX_TOKENS, TEMPERATURE, ANALYSIS_DATE
from .data_loader import prepare_data_context
from .prompts import SYSTEM_PROMPT, AUDIT_PROMPT, FOLLOWUP_PROMPT, CHECKLIST_PROMPT
from . import demo_audit

logger = logging.getLogger(__name__)


def _demo_mode_requested() -> bool:
    """True if demo mode is explicitly requested via env var."""
    return os.environ.get("DEMO_MODE", "").strip().lower() in ("1", "true", "yes")


class ContractComplianceAgent:
    """AI agent that audits contract compliance against accounting records.

    If Bedrock cannot be initialized (no credentials / boto3 missing) or
    ``DEMO_MODE`` is set, the agent transparently falls back to the deterministic
    demo path so callers get a working audit instead of an error.
    """

    def __init__(self, region: str = AWS_REGION, model_id: str = BEDROCK_MODEL_ID):
        self.model_id = model_id
        self.system_prompt = SYSTEM_PROMPT.format(analysis_date=ANALYSIS_DATE)
        self.conversation_history: list[dict[str, str]] = []
        self._data_context: str | None = None
        self.demo_mode = False
        self.client = None

        if _demo_mode_requested():
            logger.info("DEMO_MODE set — using deterministic demo audit (no Bedrock).")
            self.demo_mode = True
            return

        # Try to initialize the Bedrock client; fall back to demo mode on failure.
        try:
            import boto3  # imported lazily so the app runs without boto3 installed

            self.client = boto3.client("bedrock-runtime", region_name=region)
            # Presence of credentials is validated on first invocation; if they
            # are missing or invalid, _invoke_model triggers the demo fallback.
        except Exception as exc:  # pragma: no cover - environment dependent
            logger.warning("Bedrock unavailable (%s); using demo mode.", exc)
            self.demo_mode = True

    @property
    def data_context(self) -> str:
        """Lazy-load the data context."""
        if self._data_context is None:
            self._data_context = prepare_data_context()
        return self._data_context

    def _invoke_model(self, messages: list[dict[str, Any]]) -> str:
        """Invoke Bedrock Claude with the given messages."""
        body = {
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": MAX_TOKENS,
            "temperature": TEMPERATURE,
            "system": self.system_prompt,
            "messages": messages,
        }

        response = self.client.invoke_model(
            modelId=self.model_id,
            contentType="application/json",
            accept="application/json",
            body=json.dumps(body),
        )

        response_body = json.loads(response["body"].read())
        return response_body["content"][0]["text"]

    def run_full_audit(self) -> str:
        """Run a comprehensive audit of all contracts and ledger entries.

        Returns the full audit report as a string.
        """
        if self.demo_mode:
            report = demo_audit.run_full_audit()
            self.conversation_history = [{"role": "assistant", "content": report}]
            return report

        logger.info("Starting full contract compliance audit...")

        audit_message = AUDIT_PROMPT.format(data_context=self.data_context)

        messages = [{"role": "user", "content": audit_message}]

        try:
            result = self._invoke_model(messages)
        except Exception as exc:
            logger.warning("Bedrock invocation failed (%s); falling back to demo mode.", exc)
            self.demo_mode = True
            return self.run_full_audit()

        # Store in conversation history for follow-up questions
        self.conversation_history = [
            {"role": "user", "content": audit_message},
            {"role": "assistant", "content": result},
        ]

        logger.info("Audit complete.")
        return result

    def ask_followup(self, question: str) -> str:
        """Ask a follow-up question about the audit findings.

        If no audit has been run yet, runs one first.
        """
        if self.demo_mode:
            return demo_audit.ask_followup(question)

        if not self.conversation_history:
            self.run_full_audit()
            if self.demo_mode:  # fallback may have triggered during the audit
                return demo_audit.ask_followup(question)

        followup_message = FOLLOWUP_PROMPT.format(question=question)

        messages = self.conversation_history + [
            {"role": "user", "content": followup_message}
        ]

        try:
            result = self._invoke_model(messages)
        except Exception as exc:
            logger.warning("Bedrock invocation failed (%s); falling back to demo mode.", exc)
            self.demo_mode = True
            return demo_audit.ask_followup(question)

        # Append to conversation history
        self.conversation_history.append({"role": "user", "content": followup_message})
        self.conversation_history.append({"role": "assistant", "content": result})

        return result

    def generate_checklist(self) -> str:
        """Generate a quarterly audit checklist based on findings.

        If no audit has been run yet, runs one first.
        """
        if self.demo_mode:
            return demo_audit.generate_checklist()

        if not self.conversation_history:
            self.run_full_audit()
            if self.demo_mode:
                return demo_audit.generate_checklist()

        messages = self.conversation_history + [
            {"role": "user", "content": CHECKLIST_PROMPT}
        ]

        try:
            result = self._invoke_model(messages)
        except Exception as exc:
            logger.warning("Bedrock invocation failed (%s); falling back to demo mode.", exc)
            self.demo_mode = True
            return demo_audit.generate_checklist()

        self.conversation_history.append({"role": "user", "content": CHECKLIST_PROMPT})
        self.conversation_history.append({"role": "assistant", "content": result})

        return result

    def reset(self):
        """Reset conversation history for a fresh analysis."""
        self.conversation_history = []
        self._data_context = None
