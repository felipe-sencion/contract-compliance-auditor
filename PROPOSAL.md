# Contract Compliance Auditor — AI POC Proposal

## Executive Summary

We propose building an AI-powered Contract Compliance Auditor that autonomously identifies discrepancies between royalty contracts and accounting records. This directly addresses the systemic risk exposed by the Broadcom/Avago COE ($22M phantom accrual) and aligns with the team's vision of a "super-accountant" agent.

## Problem Statement

The Broadcom incident revealed that our current systems and processes cannot reliably detect when accounting entries fall out of sync with contractual obligations. The root causes — system limitations, employee turnover, and lack of cross-functional review — are structural. While the specific end-date bug was fixed, the broader class of contract-vs-books mismatches remains unaddressed.

## What This POC Demonstrates

An AI agent that:

1. **Reads and understands contracts** — extracts key terms (dates, amounts, frequency, payment type) from contract documents
2. **Analyzes accounting records** — ingests ledger/accrual data and understands the financial picture
3. **Autonomously identifies anomalies** — without pre-programmed rules, reasons about whether the books align with the contracts
4. **Explains its findings** — produces human-readable reports with severity, evidence, and recommended actions
5. **Answers follow-up questions** — interactive Q&A for deeper investigation

## Key Scenarios Covered

| Scenario | Journey Map Reference | COE Relevance |
|----------|----------------------|---------------|
| Accruals continuing past contract end date | Finance: "Contract gets flagged as expired" | Direct Broadcom case |
| Growing balance with no payment activity | Finance: "Payment activity vs accrual" | Early warning signal |
| Lump-sum contracts not expiring | Finance: "Capture lumpsum payment event and force expiration" | Prevention |
| Amount mismatches | Accounting: "Recon mistakes due to manual multi-source checks" | Broader coverage |
| Contract data completeness | Accounting: "Contract database need to cover 100% of contracts" | Data quality |

## Technical Approach

- **LLM**: Amazon Bedrock (Claude) — internal, secure, no data exfiltration concerns
- **Architecture**: Python application with prompt-based reasoning over structured data
- **Data**: Synthetic contracts and ledger entries modeled after real scenarios
- **Interface**: Streamlit web UI for interactive demo
- **Deployment**: Local execution (laptop/Cloud9) — no infrastructure dependencies

## What This Is NOT

- Not a production system
- Not connected to real Salesforce/Prophecy/Royalty Engine data
- Not a replacement for the end-date fix already implemented
- Not a rule engine — it's an LLM reasoning about data

## Demo Flow

1. Load synthetic Broadcom-like contract + ledger data
2. Agent identifies the phantom accrual anomaly
3. Agent explains why it's a problem and recommends action
4. User asks: "Are there other contracts with similar patterns?"
5. Agent scans portfolio and finds additional issues
6. User asks: "Generate a quarterly audit checklist"
7. Agent produces recommendations based on patterns observed

## Timeline

| Week | Milestone |
|------|-----------|
| 1 | Core agent logic + mock data + basic anomaly detection |
| 2 | Interactive UI + multi-contract analysis + report generation |
| 3 | Polish, edge cases, demo preparation |

## Success Criteria

- Agent correctly identifies the Broadcom scenario from synthetic data
- Agent discovers at least 2 additional anomaly types without explicit rules
- Agent provides actionable, explainable findings
- Demo runs end-to-end without manual intervention
- Stakeholders can interact with it and ask ad-hoc questions

## Next Steps After POC

If validated:
1. Connect to real data sources (Salesforce, Prophecy, Royalty Engine exports)
2. Package as internal service (Brazil/Bindle)
3. Add scheduled scanning (monthly/quarterly automated runs)
4. Expand to additional contract types and business groups
5. Integrate with existing review workflows

## Team

- **Felipe Sencion** — Development & Architecture
- **Rodrigo Teixeira** — Vision & Stakeholder Alignment
- **Jineesh** — Domain Expertise & Requirements
