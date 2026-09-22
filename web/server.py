"""Flask web server for the Contract Compliance Auditor UI."""

import json
import os
import sys

from flask import Flask, render_template, request, jsonify
import markdown

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.agent import ContractComplianceAgent
from src.data_loader import load_contracts, load_ledger_entries

app = Flask(
    __name__,
    template_folder=os.path.join(os.path.dirname(__file__), "templates"),
    static_folder=os.path.join(os.path.dirname(__file__), "static"),
)

# Global agent instance
agent = ContractComplianceAgent()


@app.route("/")
def index():
    """Main dashboard page."""
    contracts = load_contracts()
    ledger = load_ledger_entries()

    # Quick stats
    active = sum(1 for c in contracts if c["status"] == "active")
    expired = sum(1 for c in contracts if c["status"] == "expired")

    # Post-expiry accruals
    expired_ids = {c["contract_id"] for c in contracts if c["status"] == "expired"}
    post_expiry_total = sum(
        e["amount"]
        for e in ledger
        if e["contract_id"] in expired_ids
        and e["type"] == "accrual"
        and e["entry_date"] > "2024-09-01"
    )

    return render_template(
        "index.html",
        contracts=contracts,
        ledger=ledger,
        demo_mode=agent.demo_mode,
        stats={
            "total_contracts": len(contracts),
            "active": active,
            "expired": expired,
            "ledger_entries": len(ledger),
            "post_expiry_accruals": post_expiry_total,
        },
    )


@app.route("/api/audit", methods=["POST"])
def run_audit():
    """Run a full compliance audit."""
    global agent
    agent.reset()
    try:
        report = agent.run_full_audit()
        html_report = markdown.markdown(report, extensions=["tables", "fenced_code"])
        return jsonify({"status": "success", "report": html_report, "raw": report})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route("/api/chat", methods=["POST"])
def chat():
    """Ask a follow-up question."""
    global agent
    data = request.get_json()
    question = data.get("question", "").strip()

    if not question:
        return jsonify({"status": "error", "message": "No question provided"}), 400

    try:
        if question.lower() == "checklist":
            answer = agent.generate_checklist()
        else:
            answer = agent.ask_followup(question)
        html_answer = markdown.markdown(answer, extensions=["tables", "fenced_code"])
        return jsonify({"status": "success", "answer": html_answer, "raw": answer})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route("/api/checklist", methods=["POST"])
def generate_checklist():
    """Generate a quarterly audit checklist."""
    global agent
    try:
        checklist = agent.generate_checklist()
        html_checklist = markdown.markdown(checklist, extensions=["tables", "fenced_code"])
        return jsonify({"status": "success", "checklist": html_checklist, "raw": checklist})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route("/api/reset", methods=["POST"])
def reset_agent():
    """Reset the agent conversation."""
    global agent
    agent.reset()
    return jsonify({"status": "success", "message": "Agent reset"})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
