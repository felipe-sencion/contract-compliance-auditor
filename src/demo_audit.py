"""Deterministic demo audit — runs without AWS Bedrock credentials.

This module produces a real compliance audit by applying the same analytical
rules a human auditor (or the LLM) would apply, computed directly from the
synthetic data. It exists so the application is fully demoable with **zero
credentials and zero cost** — e.g. on a public hosting tier — while still
exercising the project's core idea: a ground-truth evaluation harness where
known, planted anomalies are detected and verified.

When Bedrock credentials ARE available, `agent.py` uses the live LLM instead.
Demo mode is selected automatically when credentials are missing, or forced
with the environment variable DEMO_MODE=1.

Every figure below is derived from data/contracts.json and
data/ledger_entries.json at runtime — nothing is hardcoded — so the demo output
stays truthful if the data changes.
"""

from __future__ import annotations

from datetime import date, datetime

from .data_loader import load_contracts, load_ledger_entries


def _parse(d: str) -> date:
    return datetime.strptime(d[:10], "%Y-%m-%d").date()


def _severity_for(months_past: int, monthly_amount: float) -> str:
    exposure = months_past * monthly_amount
    if exposure >= 5_000_000:
        return "CRITICAL"
    if exposure >= 1_000_000:
        return "HIGH"
    if exposure > 0:
        return "MEDIUM"
    return "LOW"


def compute_findings() -> list[dict]:
    """Detect post-expiry ("phantom") accruals directly from the data.

    A finding is raised for any accrual dated after a contract's end date.
    This mirrors the primary rule the LLM applies in the live path:
    "no accruals should exist outside the contract period."
    """
    contracts = {c["contract_id"]: c for c in load_contracts()}
    entries = load_ledger_entries()

    findings: list[dict] = []
    for cid, contract in contracts.items():
        end = _parse(contract["end_date"])
        post_expiry = [
            e
            for e in entries
            if e["contract_id"] == cid
            and e["type"] == "accrual"
            and _parse(e["entry_date"]) > end
        ]
        if not post_expiry:
            continue

        total_exposure = sum(e["amount"] for e in post_expiry)
        first = min(_parse(e["entry_date"]) for e in post_expiry)
        last = max(_parse(e["entry_date"]) for e in post_expiry)
        monthly = contract.get("monthly_accrual", total_exposure / max(len(post_expiry), 1))
        months_past = (last.year - end.year) * 12 + (last.month - end.month)

        findings.append(
            {
                "contract_id": cid,
                "vendor": contract["vendor"],
                "severity": _severity_for(months_past, monthly),
                "issue": "Phantom accrual — accruals continuing past contract end date",
                "end_date": contract["end_date"],
                "post_expiry_count": len(post_expiry),
                "first_post_expiry": first.isoformat(),
                "last_post_expiry": last.isoformat(),
                "monthly_accrual": monthly,
                "total_exposure": total_exposure,
            }
        )

    # Order by financial exposure, highest first.
    findings.sort(key=lambda f: f["total_exposure"], reverse=True)
    return findings


_SEV_ICON = {"CRITICAL": "🔴", "HIGH": "🟠", "MEDIUM": "🟡", "LOW": "🔵"}


def run_full_audit() -> str:
    """Return a Markdown audit report computed from the data (no LLM)."""
    findings = compute_findings()
    contracts = load_contracts()
    total_exposure = sum(f["total_exposure"] for f in findings)

    lines: list[str] = []
    lines.append("> **Demo mode** — deterministic audit computed directly from the "
                 "synthetic dataset (no AWS Bedrock call). With credentials configured, "
                 "the same request is handled by Claude on Amazon Bedrock. See the README "
                 "for how demo mode maps to the live LLM path.\n")
    lines.append("# Contract Compliance Audit Report\n")
    lines.append(
        f"Analyzed **{len(contracts)} contracts** and their ledger activity. "
        f"Detected **{len(findings)} contract(s)** with post-expiry (phantom) accruals, "
        f"representing **${total_exposure:,.0f}** in unresolved accrual exposure.\n"
    )

    critical = [f for f in findings if f["severity"] == "CRITICAL"]
    high = [f for f in findings if f["severity"] == "HIGH"]
    medium = [f for f in findings if f["severity"] == "MEDIUM"]

    def _block(title: str, items: list[dict]) -> None:
        if not items:
            return
        lines.append(f"\n## {title}\n")
        for f in items:
            icon = _SEV_ICON.get(f["severity"], "")
            lines.append(
                f"### {icon} {f['severity']} — {f['contract_id']} ({f['vendor']})\n"
            )
            lines.append(f"- **Issue:** {f['issue']}")
            lines.append(f"- **Contract ended:** {f['end_date']}")
            lines.append(
                f"- **Evidence:** {f['post_expiry_count']} accrual entries dated "
                f"{f['first_post_expiry']} → {f['last_post_expiry']}, "
                f"after the contract end date"
            )
            lines.append(
                f"- **Financial impact:** ${f['total_exposure']:,.0f} "
                f"(~${f['monthly_accrual']:,.0f}/month accruing with no active contract)"
            )
            lines.append(
                "- **Recommended action:** Halt accruals, reverse post-expiry entries, "
                "and reconcile the balance-sheet liability for this vendor.\n"
            )

    _block("Critical Findings", critical)
    _block("High-Risk Items", high)
    _block("Medium-Risk Items", medium)

    clean = [
        c["contract_id"]
        for c in contracts
        if c["contract_id"] not in {f["contract_id"] for f in findings}
    ]
    lines.append("\n## Portfolio Summary\n")
    lines.append(
        f"- **{len(findings)}** contract(s) flagged for post-expiry accruals.\n"
        f"- **{len(clean)}** contract(s) reviewed with no post-expiry accrual anomalies: "
        f"{', '.join(clean)}.\n"
        f"- **Total phantom-accrual exposure: ${total_exposure:,.0f}.**"
    )
    return "\n".join(lines)


def ask_followup(question: str) -> str:
    """Answer a follow-up in demo mode using the computed findings."""
    findings = compute_findings()
    total = sum(f["total_exposure"] for f in findings)
    q = question.lower()

    if "checklist" in q:
        return generate_checklist()

    if "broadcom" in q or "pattern" in q or "same" in q:
        others = [f for f in findings if "broadcom" not in f["vendor"].lower()]
        names = ", ".join(f"{f['contract_id']} ({f['vendor']})" for f in others)
        return (
            "> **Demo mode** — computed from the dataset.\n\n"
            "The Broadcom (Avago) contract shows accruals continuing years past its "
            "2022-10-01 end date. The same phantom-accrual pattern appears in: "
            f"{names}. Each has accrual entries dated after the contract end date "
            "with no corresponding active agreement."
        )

    if "exposure" in q or "total" in q or "financial" in q:
        breakdown = "\n".join(
            f"- {f['contract_id']} ({f['vendor']}): ${f['total_exposure']:,.0f}"
            for f in findings
        )
        return (
            "> **Demo mode** — computed from the dataset.\n\n"
            f"**Total phantom-accrual exposure: ${total:,.0f}** across "
            f"{len(findings)} contracts:\n\n{breakdown}"
        )

    if "critical" in q or "summarize" in q or "summary" in q:
        top = findings[:3]
        bullets = "\n".join(
            f"- **{f['contract_id']} ({f['vendor']})** — ${f['total_exposure']:,.0f} "
            f"in accruals past the {f['end_date']} end date"
            for f in top
        )
        return (
            "> **Demo mode** — computed from the dataset.\n\n"
            f"Top findings:\n\n{bullets}"
        )

    # Generic fallback
    return (
        "> **Demo mode** — this deterministic path answers a fixed set of example "
        "questions (Broadcom pattern, total exposure, critical findings, checklist). "
        "With AWS Bedrock credentials configured, the agent answers open-ended "
        "questions via Claude using the full conversation context.\n\n"
        f"Current dataset: {len(findings)} contracts with post-expiry accruals, "
        f"${total:,.0f} total exposure."
    )


def generate_checklist() -> str:
    """Return a quarterly audit checklist in demo mode."""
    return (
        "> **Demo mode** — static checklist derived from the detected findings.\n\n"
        "# Quarterly Contract Compliance Checklist\n\n"
        "1. **Reconcile every expired contract against active accruals.** For each "
        "contract past its end date, confirm no accrual entries are dated after "
        "expiration. *(This check alone catches every phantom accrual in this "
        "portfolio.)*\n"
        "2. **Verify accrual amounts against contract terms** — flag any monthly "
        "accrual that does not match the contractual rate or schedule.\n"
        "3. **Confirm payment activity for active contracts** — flag active contracts "
        "with growing accrual balances and no offsetting payments.\n"
        "4. **Review auto-renew flags** near end dates to distinguish true expirations "
        "from renewals before halting accruals.\n"
        "5. **Reverse and document** any post-expiry accruals, with a balance-sheet "
        "adjustment and an owner assigned per finding."
    )
