"""Streamlit UI for the Contract Compliance Auditor POC."""

import streamlit as st
import pandas as pd

from src.agent import ContractComplianceAgent
from src.data_loader import get_contracts_dataframe, get_ledger_dataframe


# --- Page Config ---
st.set_page_config(
    page_title="Contract Compliance Auditor",
    page_icon="🔍",
    layout="wide",
)

# --- Session State ---
if "agent" not in st.session_state:
    st.session_state.agent = ContractComplianceAgent()
if "audit_report" not in st.session_state:
    st.session_state.audit_report = None
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []


# --- Sidebar ---
with st.sidebar:
    st.title("🔍 Contract Compliance Auditor")
    st.markdown("**AI-Powered POC**")
    st.markdown("---")
    st.markdown(
        "This agent analyzes royalty contracts against accounting records "
        "to identify discrepancies and compliance risks."
    )
    st.markdown("---")
    st.markdown("**Data Summary**")

    contracts_df = get_contracts_dataframe()
    ledger_df = get_ledger_dataframe()

    col1, col2 = st.columns(2)
    col1.metric("Contracts", len(contracts_df))
    col2.metric("Ledger Entries", len(ledger_df))

    active = len(contracts_df[contracts_df["status"] == "active"])
    expired = len(contracts_df[contracts_df["status"] == "expired"])
    col1.metric("Active", active)
    col2.metric("Expired", expired)

    st.markdown("---")
    if st.button("🔄 Reset Agent"):
        st.session_state.agent.reset()
        st.session_state.audit_report = None
        st.session_state.chat_history = []
        st.rerun()


# --- Main Content ---
tab1, tab2, tab3 = st.tabs(["📊 Portfolio Overview", "🔎 Audit Report", "💬 Ask the Agent"])

# --- Tab 1: Portfolio Overview ---
with tab1:
    st.header("Contract Portfolio")

    st.dataframe(
        contracts_df[["contract_id", "vendor", "type", "payment_structure",
                      "start_date", "end_date", "status"]],
        use_container_width=True,
        hide_index=True,
    )

    st.header("Recent Ledger Activity")
    ledger_display = ledger_df.sort_values("entry_date", ascending=False).head(20)
    st.dataframe(
        ledger_display[["entry_date", "vendor", "type", "amount", "description"]],
        use_container_width=True,
        hide_index=True,
    )

    # Quick stats
    st.header("Quick Risk Indicators")
    col1, col2, col3 = st.columns(3)

    # Expired contracts with recent accruals
    expired_ids = contracts_df[contracts_df["status"] == "expired"]["contract_id"].tolist()
    recent_cutoff = pd.Timestamp("2024-09-01")
    post_expiry_accruals = ledger_df[
        (ledger_df["contract_id"].isin(expired_ids))
        & (ledger_df["entry_date"] > recent_cutoff)
        & (ledger_df["type"] == "accrual")
    ]
    col1.metric(
        "⚠️ Post-Expiry Accruals (since Sep 2024)",
        f"${post_expiry_accruals['amount'].sum():,.0f}",
    )

    # Contracts with no payments
    contracts_with_payments = ledger_df[ledger_df["type"] == "payment"]["contract_id"].unique()
    no_payment_contracts = contracts_df[
        ~contracts_df["contract_id"].isin(contracts_with_payments)
    ]
    col2.metric("Contracts with No Payments", len(no_payment_contracts))

    # Total accrual balance
    total_accruals = ledger_df[ledger_df["type"] == "accrual"]["amount"].sum()
    total_payments = abs(ledger_df[ledger_df["type"] == "payment"]["amount"].sum())
    col3.metric("Net Accrual Balance", f"${total_accruals - total_payments:,.0f}")


# --- Tab 2: Audit Report ---
with tab2:
    st.header("AI Compliance Audit")

    if st.session_state.audit_report is None:
        st.info(
            "Click the button below to run a comprehensive AI audit of all contracts "
            "and accounting entries."
        )
        col1, col2 = st.columns([1, 4])
        with col1:
            if st.button("🚀 Run Audit", type="primary"):
                with st.spinner("Agent is analyzing contracts and ledger entries..."):
                    try:
                        report = st.session_state.agent.run_full_audit()
                        st.session_state.audit_report = report
                        st.rerun()
                    except Exception as e:
                        st.error(f"Error running audit: {e}")
        with col2:
            if st.button("📋 Generate Checklist"):
                with st.spinner("Generating quarterly audit checklist..."):
                    try:
                        checklist = st.session_state.agent.generate_checklist()
                        st.session_state.audit_report = checklist
                        st.rerun()
                    except Exception as e:
                        st.error(f"Error generating checklist: {e}")
    else:
        st.markdown(st.session_state.audit_report)
        st.markdown("---")
        if st.button("🔄 Run New Audit"):
            st.session_state.agent.reset()
            st.session_state.audit_report = None
            st.rerun()


# --- Tab 3: Chat ---
with tab3:
    st.header("Ask the Agent")

    if not st.session_state.agent.conversation_history:
        st.info(
            "Run an audit first (Tab 2), then come here to ask follow-up questions. "
            "Or just ask a question and the agent will run the audit automatically."
        )

    # Display chat history
    for msg in st.session_state.chat_history:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    # Chat input
    if prompt := st.chat_input("Ask about the contracts or audit findings..."):
        # Display user message
        st.session_state.chat_history.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        # Get agent response
        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                try:
                    if prompt.lower().strip() == "checklist":
                        response = st.session_state.agent.generate_checklist()
                    else:
                        response = st.session_state.agent.ask_followup(prompt)
                    st.markdown(response)
                    st.session_state.chat_history.append(
                        {"role": "assistant", "content": response}
                    )
                except Exception as e:
                    st.error(f"Error: {e}")
