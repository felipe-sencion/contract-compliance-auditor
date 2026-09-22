"""Evaluation harness — scores audit findings against known ground truth.

This is the "closed loop" that turns the auditor from a demo into something
*verifiable*. The dataset in ``data/contracts.json`` + ``data/ledger_entries.json``
contains deliberately **planted** anomalies (expired contracts that keep
accruing) alongside genuinely **clean** contracts. This module compares a set of
detected (flagged) contracts against that ground truth and computes standard
detection metrics: **precision, recall, and F1**.

Two things are scored here:

* the **deterministic oracle** (``src.demo_audit.compute_findings``), which is
  the reference detector, and
* an **LLM audit report** (free text from Claude on Bedrock), whose flagged
  contract IDs are extracted and scored the same way — so the *live* path can be
  held to the same standard, not just the demo path.

Ground truth is defined two ways that must agree:

1. an **explicit, human-authored label set** (``GROUND_TRUTH_FLAGGED``) — the
   anomalies as designed, so the labels are auditable and independent of code, and
2. the **oracle-derived** set computed from the data.

``verify_ground_truth_consistency`` asserts these two agree, so the labels can't
silently drift from the data.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .data_loader import load_contracts
from .demo_audit import compute_findings


# --- Ground truth ---------------------------------------------------------
#
# The contracts with planted post-expiry ("phantom") accruals. These are the
# anomalies the dataset was designed to contain — authored by hand so the label
# set is independent of the detection code and can be reviewed on its own.
GROUND_TRUTH_FLAGGED: set[str] = {
    "ROYALTY-2018-001",  # Broadcom (Avago) — expired 2022-10-01, accruals through 2025-03
    "ROYALTY-2019-008",  # Qualcomm — expired 2024-12-31, accruals in 2025
    "ROYALTY-2021-022",  # NFL Properties — expired 2024-08-31, accruals through 2025-01
    "ROYALTY-2017-003",  # Nokia Technologies — expired 2023-05-31, accruals through 2023-08
}


@dataclass
class EvalResult:
    """Outcome of scoring a set of predictions against ground truth."""

    true_positives: set[str] = field(default_factory=set)
    false_positives: set[str] = field(default_factory=set)
    false_negatives: set[str] = field(default_factory=set)
    true_negatives: set[str] = field(default_factory=set)

    @property
    def precision(self) -> float:
        tp, fp = len(self.true_positives), len(self.false_positives)
        return tp / (tp + fp) if (tp + fp) else 0.0

    @property
    def recall(self) -> float:
        tp, fn = len(self.true_positives), len(self.false_negatives)
        return tp / (tp + fn) if (tp + fn) else 0.0

    @property
    def f1(self) -> float:
        p, r = self.precision, self.recall
        return 2 * p * r / (p + r) if (p + r) else 0.0

    @property
    def accuracy(self) -> float:
        correct = len(self.true_positives) + len(self.true_negatives)
        total = correct + len(self.false_positives) + len(self.false_negatives)
        return correct / total if total else 0.0


def score(
    predicted_flagged: set[str],
    ground_truth: set[str] | None = None,
    universe: set[str] | None = None,
) -> EvalResult:
    """Score predicted flagged contract IDs against ground truth.

    Args:
        predicted_flagged: contract IDs the detector flagged as anomalous.
        ground_truth: contract IDs that truly are anomalous. Defaults to
            ``GROUND_TRUTH_FLAGGED``.
        universe: the full set of contract IDs under consideration, used to
            compute true negatives. Defaults to all contracts in the dataset.
    """
    if ground_truth is None:
        ground_truth = set(GROUND_TRUTH_FLAGGED)
    if universe is None:
        universe = {c["contract_id"] for c in load_contracts()}

    predicted = set(predicted_flagged) & universe
    truth = set(ground_truth) & universe

    return EvalResult(
        true_positives=predicted & truth,
        false_positives=predicted - truth,
        false_negatives=truth - predicted,
        true_negatives=universe - predicted - truth,
    )


def oracle_flagged() -> set[str]:
    """Contract IDs flagged by the deterministic oracle (demo_audit)."""
    return {f["contract_id"] for f in compute_findings()}


# Contract-ID pattern used across the dataset, e.g. ROYALTY-2018-001.
_CONTRACT_ID_RE = re.compile(r"ROYALTY-\d{4}-\d{3}")

# Severity keywords that mark a line as an actual *finding* (a flagged contract),
# as opposed to a passing mention (e.g. the "clean contracts" summary list). Both
# the deterministic report and the LLM system prompt attach a severity to every
# finding, so this generalizes across the demo and live paths.
_SEVERITY_RE = re.compile(r"\b(CRITICAL|HIGH|MEDIUM|LOW)\b")

# Lines that enumerate contracts explicitly cleared of anomalies. IDs on these
# lines are NOT flagged and must be excluded to avoid false positives.
_CLEAN_LINE_RE = re.compile(
    r"(no post-expiry|no .*anomal|reviewed with no|clean|cleared)", re.IGNORECASE
)


def extract_flagged_from_report(report_text: str, universe: set[str] | None = None) -> set[str]:
    """Extract flagged contract IDs from a free-text audit report.

    A contract is considered *flagged* only when its ID appears on a line that
    also carries a severity marker (CRITICAL/HIGH/MEDIUM/LOW) — i.e. an actual
    finding line — and is not on a line that explicitly clears contracts of
    anomalies. This avoids the classic parsing trap where the "clean contracts"
    summary list gets mistaken for findings.

    Both the demo report and the LLM system prompt structure findings with a
    per-finding severity, so this extractor works for the demo and live paths.

    Args:
        report_text: the audit report string.
        universe: restrict matches to known contract IDs (recommended).
    """
    flagged: set[str] = set()
    for line in (report_text or "").splitlines():
        if _CLEAN_LINE_RE.search(line):
            continue  # explicitly-cleared contracts are not findings
        if not _SEVERITY_RE.search(line):
            continue  # only lines that assign a severity are findings
        flagged.update(_CONTRACT_ID_RE.findall(line))

    if universe is not None:
        flagged &= universe
    return flagged


def verify_ground_truth_consistency() -> bool:
    """Assert the hand-authored labels match the oracle-derived labels.

    Returns True if consistent; raises AssertionError otherwise. This guards
    against the label set silently drifting away from the data.
    """
    oracle = oracle_flagged()
    if oracle != GROUND_TRUTH_FLAGGED:
        raise AssertionError(
            "Ground-truth labels disagree with the oracle.\n"
            f"  Hand-authored labels: {sorted(GROUND_TRUTH_FLAGGED)}\n"
            f"  Oracle-derived:       {sorted(oracle)}\n"
            f"  In labels only:       {sorted(GROUND_TRUTH_FLAGGED - oracle)}\n"
            f"  In oracle only:       {sorted(oracle - GROUND_TRUTH_FLAGGED)}"
        )
    return True


def format_report(result: EvalResult, title: str = "Evaluation") -> str:
    """Render an EvalResult as a readable text block."""
    lines = [
        f"=== {title} ===",
        f"Precision: {result.precision:.3f}",
        f"Recall:    {result.recall:.3f}",
        f"F1:        {result.f1:.3f}",
        f"Accuracy:  {result.accuracy:.3f}",
        "",
        f"True Positives  ({len(result.true_positives)}): "
        f"{', '.join(sorted(result.true_positives)) or '—'}",
        f"False Positives ({len(result.false_positives)}): "
        f"{', '.join(sorted(result.false_positives)) or '—'}",
        f"False Negatives ({len(result.false_negatives)}): "
        f"{', '.join(sorted(result.false_negatives)) or '—'}",
        f"True Negatives  ({len(result.true_negatives)}): "
        f"{', '.join(sorted(result.true_negatives)) or '—'}",
    ]
    return "\n".join(lines)


def evaluate_oracle() -> EvalResult:
    """Convenience: score the deterministic oracle against ground truth."""
    return score(oracle_flagged())


def evaluate_report(report_text: str) -> EvalResult:
    """Convenience: score an LLM/demo audit report against ground truth."""
    universe = {c["contract_id"] for c in load_contracts()}
    return score(extract_flagged_from_report(report_text, universe))
