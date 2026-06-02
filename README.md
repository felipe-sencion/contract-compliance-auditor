# Contract Compliance Auditor — AI POC

An AI-powered agent that autonomously identifies discrepancies between royalty contracts and accounting records.

## Quick Start

### Prerequisites
- Python 3.11+
- AWS credentials with Bedrock access (Claude models)

### Setup

```bash
cd contract-compliance-auditor-poc

# Create virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### Run the CLI

```bash
# Full audit
python -m src.cli --audit

# Audit + interactive Q&A
python -m src.cli --interactive

# Ask a specific question
python -m src.cli --question "Which contracts have accruals past their end date?"

# Generate quarterly checklist
python -m src.cli --checklist
```

### Run the Streamlit UI

```bash
streamlit run app.py
```

Then open http://localhost:8501 in your browser.

## Project Structure

```
contract-compliance-auditor-poc/
├── README.md                 # This file
├── PROPOSAL.md              # Stakeholder proposal document
├── PROJECT_PLAN.md          # Development timeline and milestones
├── requirements.txt         # Python dependencies
├── app.py                   # Streamlit web UI
├── data/
│   ├── contracts.json       # Synthetic contract data
│   └── ledger_entries.json  # Synthetic accounting entries
└── src/
    ├── __init__.py
    ├── config.py            # Configuration (region, model, paths)
    ├── data_loader.py       # Data loading and preparation
    ├── prompts.py           # LLM system prompts and templates
    ├── agent.py             # Core agent logic (Bedrock invocation)
    └── cli.py              # Command-line interface
```

## Configuration

Set environment variables to override defaults:

```bash
export AWS_REGION=us-east-1
export BEDROCK_MODEL_ID=anthropic.claude-sonnet-4-20250514
export ANALYSIS_DATE=2025-06-01
```

## What It Detects

The agent autonomously identifies (without hardcoded rules):
- Accruals continuing past contract end dates (phantom accruals)
- Growing balances with no corresponding payment activity
- Amount mismatches between contract terms and actual entries
- Lump-sum contracts that should have expired
- Missing accruals for active contracts
- Patterns suggesting systemic process failures

## Demo Scenarios in Mock Data

| Contract | Vendor | Issue |
|----------|--------|-------|
| ROYALTY-2018-001 | Broadcom (Avago) | Phantom accrual — $750K/month continuing 2+ years past expiration |
| ROYALTY-2019-008 | Qualcomm | Accruals continuing 3 months past contract end |
| ROYALTY-2021-022 | NFL Properties | Small but persistent accruals past expiration |
| ROYALTY-2017-003 | Nokia Technologies | Accruals for 3 months past contract end |
| ROYALTY-2020-015 | Dolby Laboratories | Clean — active contract with matching payments |
| ROYALTY-2022-030 | Oracle Corporation | Clean — active prepaid amortization |
| ROYALTY-2023-041 | ARM Holdings | Clean — active with payments |
