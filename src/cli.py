"""Command-line interface for the Contract Compliance Auditor.

Use this for quick testing without the Streamlit UI.
"""

import argparse
import os
import sys

from .agent import ContractComplianceAgent


def main():
    parser = argparse.ArgumentParser(
        description="Contract Compliance Auditor - AI-powered contract/accounting reconciliation"
    )
    parser.add_argument(
        "--audit",
        action="store_true",
        help="Run a full compliance audit",
    )
    parser.add_argument(
        "--question",
        type=str,
        help="Ask a follow-up question (runs audit first if needed)",
    )
    parser.add_argument(
        "--checklist",
        action="store_true",
        help="Generate a quarterly audit checklist",
    )
    parser.add_argument(
        "--interactive",
        action="store_true",
        help="Enter interactive Q&A mode after audit",
    )
    parser.add_argument(
        "--region",
        type=str,
        default="us-east-1",
        help="AWS region for Bedrock (default: us-east-1)",
    )
    parser.add_argument(
        "--model",
        type=str,
        default=None,
        help="Bedrock model ID (default: from config)",
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Force demo mode (deterministic audit, no AWS credentials required)",
    )

    args = parser.parse_args()

    if args.demo:
        os.environ["DEMO_MODE"] = "1"

    if not any([args.audit, args.question, args.checklist, args.interactive]):
        parser.print_help()
        sys.exit(1)

    # Initialize agent
    kwargs = {"region": args.region}
    if args.model:
        kwargs["model_id"] = args.model
    agent = ContractComplianceAgent(**kwargs)

    if args.audit or args.interactive:
        print("\n" + "=" * 60)
        print("CONTRACT COMPLIANCE AUDIT REPORT")
        print("=" * 60 + "\n")
        report = agent.run_full_audit()
        print(report)

    if args.question:
        print("\n" + "-" * 60)
        print(f"Question: {args.question}")
        print("-" * 60 + "\n")
        answer = agent.ask_followup(args.question)
        print(answer)

    if args.checklist:
        print("\n" + "=" * 60)
        print("QUARTERLY AUDIT CHECKLIST")
        print("=" * 60 + "\n")
        checklist = agent.generate_checklist()
        print(checklist)

    if args.interactive:
        print("\n" + "=" * 60)
        print("INTERACTIVE MODE — Ask follow-up questions (type 'quit' to exit)")
        print("=" * 60)
        while True:
            try:
                question = input("\n> ").strip()
                if question.lower() in ("quit", "exit", "q"):
                    break
                if not question:
                    continue
                if question.lower() == "checklist":
                    answer = agent.generate_checklist()
                else:
                    answer = agent.ask_followup(question)
                print(f"\n{answer}")
            except (KeyboardInterrupt, EOFError):
                break

        print("\nGoodbye.")


if __name__ == "__main__":
    main()
