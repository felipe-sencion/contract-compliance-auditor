"""Load and prepare contract and ledger data for analysis."""

import json
from datetime import datetime
from typing import Any

import pandas as pd

from .config import CONTRACTS_FILE, LEDGER_FILE


def load_contracts() -> list[dict[str, Any]]:
    """Load contract data from JSON file."""
    with open(CONTRACTS_FILE, "r") as f:
        return json.load(f)


def load_ledger_entries() -> list[dict[str, Any]]:
    """Load accounting ledger entries from JSON file."""
    with open(LEDGER_FILE, "r") as f:
        return json.load(f)


def get_contracts_dataframe() -> pd.DataFrame:
    """Load contracts as a pandas DataFrame with parsed dates."""
    contracts = load_contracts()
    df = pd.DataFrame(contracts)
    df["start_date"] = pd.to_datetime(df["start_date"])
    df["end_date"] = pd.to_datetime(df["end_date"])
    return df


def get_ledger_dataframe() -> pd.DataFrame:
    """Load ledger entries as a pandas DataFrame with parsed dates."""
    entries = load_ledger_entries()
    df = pd.DataFrame(entries)
    df["entry_date"] = pd.to_datetime(df["entry_date"])
    return df


def get_contract_summary(contract_id: str) -> dict[str, Any] | None:
    """Get a single contract's details."""
    contracts = load_contracts()
    for contract in contracts:
        if contract["contract_id"] == contract_id:
            return contract
    return None


def get_ledger_for_contract(contract_id: str) -> list[dict[str, Any]]:
    """Get all ledger entries for a specific contract."""
    entries = load_ledger_entries()
    return [e for e in entries if e["contract_id"] == contract_id]


def prepare_data_context() -> str:
    """Prepare a text summary of all data for the LLM context.

    Returns a structured text representation of contracts and their
    associated ledger entries, suitable for inclusion in an LLM prompt.
    """
    contracts = load_contracts()
    entries = load_ledger_entries()

    context_parts = []
    context_parts.append("=" * 60)
    context_parts.append("CONTRACT PORTFOLIO")
    context_parts.append("=" * 60)

    for contract in contracts:
        context_parts.append(f"\n--- Contract: {contract['contract_id']} ---")
        context_parts.append(f"  Vendor: {contract['vendor']}")
        context_parts.append(f"  Type: {contract['type']}")
        context_parts.append(f"  Payment Structure: {contract['payment_structure']}")
        context_parts.append(f"  Start Date: {contract['start_date']}")
        context_parts.append(f"  End Date: {contract['end_date']}")
        context_parts.append(f"  Auto-Renew: {contract['auto_renew']}")
        context_parts.append(f"  Status: {contract['status']}")
        context_parts.append(f"  Description: {contract['description']}")

        if "annual_amount" in contract:
            context_parts.append(f"  Annual Amount: ${contract['annual_amount']:,.2f}")
        if "monthly_accrual" in contract:
            context_parts.append(f"  Monthly Accrual: ${contract['monthly_accrual']:,.2f}")
        if "quarterly_amount" in contract:
            context_parts.append(f"  Quarterly Amount: ${contract['quarterly_amount']:,.2f}")
        if "rate_per_unit" in contract:
            context_parts.append(f"  Rate Per Unit: ${contract['rate_per_unit']}")
        if "total_prepaid_amount" in contract:
            context_parts.append(f"  Total Prepaid: ${contract['total_prepaid_amount']:,.2f}")
            context_parts.append(f"  Annual Amortization: ${contract['annual_amortization']:,.2f}")
        if "minimum_annual_guarantee" in contract:
            context_parts.append(f"  Minimum Annual Guarantee: ${contract['minimum_annual_guarantee']:,.2f}")

        # Associated ledger entries
        contract_entries = [e for e in entries if e["contract_id"] == contract["contract_id"]]
        if contract_entries:
            context_parts.append(f"\n  Ledger Entries ({len(contract_entries)} records):")
            accruals = [e for e in contract_entries if e["type"] == "accrual"]
            payments = [e for e in contract_entries if e["type"] == "payment"]

            if accruals:
                total_accrued = sum(e["amount"] for e in accruals)
                first_accrual = min(e["entry_date"] for e in accruals)
                last_accrual = max(e["entry_date"] for e in accruals)
                context_parts.append(f"    Accruals: {len(accruals)} entries, total ${total_accrued:,.2f}")
                context_parts.append(f"    Accrual period: {first_accrual} to {last_accrual}")

            if payments:
                total_paid = sum(e["amount"] for e in payments)
                last_payment = max(e["entry_date"] for e in payments)
                context_parts.append(f"    Payments: {len(payments)} entries, total ${abs(total_paid):,.2f}")
                context_parts.append(f"    Last payment: {last_payment}")
            else:
                context_parts.append("    Payments: NONE RECORDED")

            # List individual entries
            context_parts.append("    Detail:")
            for entry in sorted(contract_entries, key=lambda x: x["entry_date"]):
                sign = "+" if entry["amount"] > 0 else ""
                context_parts.append(
                    f"      {entry['entry_date']} | {entry['type']:8s} | "
                    f"{sign}${entry['amount']:>12,.2f} | {entry['description']}"
                )

    return "\n".join(context_parts)
