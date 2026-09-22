"""Tests for the evaluation harness (precision/recall/F1 against ground truth)."""

from src import evaluation
from src.demo_audit import run_full_audit


def test_ground_truth_matches_oracle():
    """Hand-authored labels must agree with the oracle-derived labels."""
    assert evaluation.verify_ground_truth_consistency() is True
    assert evaluation.oracle_flagged() == evaluation.GROUND_TRUTH_FLAGGED


def test_oracle_scores_perfectly():
    """The deterministic oracle should get precision=recall=F1=1.0."""
    result = evaluation.evaluate_oracle()
    assert result.precision == 1.0
    assert result.recall == 1.0
    assert result.f1 == 1.0
    assert len(result.true_positives) == 4
    assert len(result.false_positives) == 0
    assert len(result.false_negatives) == 0
    assert len(result.true_negatives) == 3


def test_demo_report_scores_perfectly():
    """The demo audit report, scored via ID extraction, matches ground truth."""
    report = run_full_audit()
    result = evaluation.evaluate_report(report)
    assert result.recall == 1.0
    assert result.precision == 1.0
    assert result.f1 == 1.0


def test_perfect_prediction():
    result = evaluation.score(evaluation.GROUND_TRUTH_FLAGGED)
    assert result.precision == 1.0
    assert result.recall == 1.0
    assert result.f1 == 1.0


def test_missed_one_lowers_recall():
    """Missing one true anomaly (a false negative) drops recall, keeps precision."""
    predicted = set(evaluation.GROUND_TRUTH_FLAGGED)
    predicted.discard("ROYALTY-2017-003")  # miss Nokia
    result = evaluation.score(predicted)
    assert result.precision == 1.0            # no false positives
    assert result.recall == 3 / 4             # 3 of 4 caught
    assert len(result.false_negatives) == 1


def test_false_alarm_lowers_precision():
    """Flagging a clean contract (a false positive) drops precision, keeps recall."""
    predicted = set(evaluation.GROUND_TRUTH_FLAGGED)
    predicted.add("ROYALTY-2022-030")  # Oracle contract is clean (active)
    result = evaluation.score(predicted)
    assert result.recall == 1.0               # still caught all real ones
    assert result.precision == 4 / 5          # 4 of 5 flags were correct
    assert len(result.false_positives) == 1


def test_extractor_finds_contract_ids_on_finding_lines():
    """IDs on severity-bearing finding lines are extracted."""
    text = (
        "### CRITICAL — ROYALTY-2018-001 (Broadcom)\n"
        "### HIGH — ROYALTY-2019-008 (Qualcomm)\n"
    )
    universe = {"ROYALTY-2018-001", "ROYALTY-2019-008", "ROYALTY-2020-015"}
    assert evaluation.extract_flagged_from_report(text, universe) == {
        "ROYALTY-2018-001",
        "ROYALTY-2019-008",
    }


def test_extractor_ignores_clean_summary_line():
    """IDs on a 'clean/no anomalies' line must NOT be counted as findings."""
    text = (
        "### CRITICAL — ROYALTY-2018-001 (Broadcom)\n"
        "Contracts reviewed with no post-expiry anomalies: "
        "ROYALTY-2020-015, ROYALTY-2022-030.\n"
    )
    universe = {"ROYALTY-2018-001", "ROYALTY-2020-015", "ROYALTY-2022-030"}
    assert evaluation.extract_flagged_from_report(text, universe) == {
        "ROYALTY-2018-001",
    }


def test_empty_prediction_zero_recall():
    result = evaluation.score(set())
    assert result.recall == 0.0
    assert result.precision == 0.0
    assert result.f1 == 0.0
    assert len(result.false_negatives) == 4
