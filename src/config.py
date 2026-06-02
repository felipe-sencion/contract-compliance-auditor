"""Configuration for the Contract Compliance Auditor POC."""

import os

# AWS Bedrock Configuration
AWS_REGION = os.environ.get("AWS_REGION", "us-east-1")
BEDROCK_MODEL_ID = os.environ.get("BEDROCK_MODEL_ID", "us.anthropic.claude-sonnet-4-20250514-v1:0")

# Data paths
DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
CONTRACTS_FILE = os.path.join(DATA_DIR, "contracts.json")
LEDGER_FILE = os.path.join(DATA_DIR, "ledger_entries.json")

# Analysis parameters
ANALYSIS_DATE = os.environ.get("ANALYSIS_DATE", "2025-06-01")  # "Today" for the POC
MAX_TOKENS = 4096
TEMPERATURE = 0.1  # Low temperature for analytical accuracy
