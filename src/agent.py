"""Core agent logic — invokes Bedrock Claude for contract compliance analysis."""

import json
import logging
from typing import Any

import boto3

from .config import AWS_REGION, BEDROCK_MODEL_ID, MAX_TOKENS, TEMPERATURE, ANALYSIS_DATE
from .data_loader import prepare_data_context
from .prompts import SYSTEM_PROMPT, AUDIT_PROMPT, FOLLOWUP_PROMPT, CHECKLIST_PROMPT

logger = logging.getLogger(__name__)


class ContractComplianceAgent:
    """AI agent that audits contract compliance against accounting records."""

    def __init__(self, region: str = AWS_REGION, model_id: str = BEDROCK_MODEL_ID):
        self.model_id = model_id
        self.client = boto3.client("bedrock-runtime", region_name=region)
        self.system_prompt = SYSTEM_PROMPT.format(analysis_date=ANALYSIS_DATE)
        self.conversation_history: list[dict[str, str]] = []
        self._data_context: str | None = None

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
        logger.info("Starting full contract compliance audit...")

        audit_message = AUDIT_PROMPT.format(data_context=self.data_context)

        messages = [{"role": "user", "content": audit_message}]

        result = self._invoke_model(messages)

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
        if not self.conversation_history:
            self.run_full_audit()

        followup_message = FOLLOWUP_PROMPT.format(question=question)

        messages = self.conversation_history + [
            {"role": "user", "content": followup_message}
        ]

        result = self._invoke_model(messages)

        # Append to conversation history
        self.conversation_history.append({"role": "user", "content": followup_message})
        self.conversation_history.append({"role": "assistant", "content": result})

        return result

    def generate_checklist(self) -> str:
        """Generate a quarterly audit checklist based on findings.

        If no audit has been run yet, runs one first.
        """
        if not self.conversation_history:
            self.run_full_audit()

        messages = self.conversation_history + [
            {"role": "user", "content": CHECKLIST_PROMPT}
        ]

        result = self._invoke_model(messages)

        self.conversation_history.append({"role": "user", "content": CHECKLIST_PROMPT})
        self.conversation_history.append({"role": "assistant", "content": result})

        return result

    def reset(self):
        """Reset conversation history for a fresh analysis."""
        self.conversation_history = []
        self._data_context = None
