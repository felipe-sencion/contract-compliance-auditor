# Contract Compliance Auditor

**An AI agent that audits financial contracts against accounting ledgers and explains what it finds — with a closed-loop evaluation harness that verifies its own detections against known ground truth.**

![Python](https://img.shields.io/badge/Python-3.11-blue)
![AWS Bedrock](https://img.shields.io/badge/AWS-Bedrock%20(Claude)-orange)
![Flask](https://img.shields.io/badge/Flask-web%20UI-black)
![Docker](https://img.shields.io/badge/Docker-containerized-2496ED)
![Kubernetes](https://img.shields.io/badge/Kubernetes-manifests-326CE5)
![Demo mode](https://img.shields.io/badge/Demo-runs%20without%20credentials-brightgreen)

> **Live demo:** https://contract-compliance-auditor.onrender.com/ · The demo runs in **credential-free mode** (no AWS account needed) — see [Demo mode](#demo-mode).

---

## Why this project

Reconciling accounting entries against the contracts that authorize them is slow, manual, and error-prone — and the failures are expensive. A single expired royalty contract that keeps accruing can hide millions in phantom liability on the balance sheet.

This project treats that as an **AI agent problem with a verification harness**, not a prompt trick:

- An **agent** ingests contracts + ledger entries, reasons about temporal and financial consistency, and produces an evidence-backed audit report — findings, severities, dollar impact, and recommended actions.
- A **ground-truth evaluation harness** underpins it: the dataset contains *planted* anomalies (expired contracts that keep accruing, missing payments, amount mismatches) with known expected outcomes, so every detection can be checked for precision and recall rather than taken on faith.
- The design is **human-in-the-loop and evidence-first** — the model's judgment is always traceable to specific dates and amounts, never authoritative on its own.

This is the "closed-loop, verify-your-own-output" pattern applied to a real financial-systems problem.

> **Run the scoring yourself:** `python -m src.cli --demo --evaluate` scores the audit's flagged contracts against the hand-labeled ground truth and prints **precision, recall, F1, and accuracy** with the exact true/false positives and negatives — see [`src/evaluation.py`](src/evaluation.py) and [`tests/test_evaluation.py`](tests/test_evaluation.py). The label set is checked against the deterministic oracle at runtime, so it can't silently drift from the data.

---

## What it detects

Without hardcoded rules, the agent identifies:

- **Phantom accruals** — accruals continuing past a contract's end date
- Growing balances with no corresponding payment activity
- Amount mismatches between contract terms and actual entries
- Lump-sum / prepaid contracts that should have stopped accruing
- Missing accruals for active contracts
- Patterns suggesting systemic process failures

On the bundled sample portfolio it correctly flags **4 of 7 contracts** for post-expiry accruals totalling **$12.8M** in exposure (Broadcom being the largest, at $6.75M), and clears the 3 genuinely clean contracts — matching the planted ground truth.

---

## Architecture

```
                 ┌──────────────────────────────────────────────┐
                 │                Web UI (Flask)                 │
                 │   Portfolio · Audit · Ask-the-Agent (chat)    │
                 └───────────────┬──────────────────────────────┘
                                 │  /api/audit  /api/chat  /api/checklist
                 ┌───────────────▼──────────────────────────────┐
                 │          ContractComplianceAgent              │
                 │                                               │
                 │   ┌─────────────┐        ┌─────────────────┐  │
   contracts.json│   │  LIVE mode  │   or   │   DEMO mode     │  │
   ledger.json   │──▶│  Bedrock /  │        │ deterministic   │  │
   (ground truth)│   │  Claude LLM │        │ rules engine    │  │
                 │   └─────────────┘        └─────────────────┘  │
                 │        prompts.py             demo_audit.py    │
                 └───────────────────────────────────────────────┘
```

- **`src/agent.py`** — orchestrates the audit; selects live (Bedrock/Claude) or demo mode; falls back automatically if Bedrock is unavailable.
- **`src/prompts.py`** — the system prompt and task prompts that encode the auditor's reasoning approach (low temperature for analytical determinism, explicit severity rubric, evidence requirements).
- **`src/demo_audit.py`** — a deterministic rules engine that computes the same findings directly from the data, enabling credential-free demos and doubling as the ground-truth oracle.
- **`src/data_loader.py`** — loads contracts + ledger entries (stdlib-only for the demo path; pandas used only by the richer views).
- **`web/`** — Flask app + a lightweight single-page UI.

---

## Demo mode

The app is fully clickable **without any AWS credentials**. When Bedrock is unavailable (no credentials / no `boto3`) or when `DEMO_MODE=1` is set, the agent uses `src/demo_audit.py` — a deterministic path that computes findings directly from the dataset and clearly labels every response as demo output.

This means:

- The **live demo link deploys anywhere** (a free container host, Kubernetes, etc.) at zero cost.
- The demo still exercises the project's core idea — detecting the **planted ground-truth anomalies** — so reviewers see real, correct results.
- With AWS credentials configured (`DEMO_MODE=0` + Bedrock access), the identical requests are answered by **Claude on Amazon Bedrock**, including open-ended follow-up questions.

---

## Run it

### Locally (demo mode — no credentials)

```bash
python3 -m venv .venv
source .venv/bin/activate           # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# Web UI
DEMO_MODE=1 python -m web.server    # http://localhost:5000

# CLI
python -m src.cli --demo --audit
python -m src.cli --demo --question "Which contracts match the Broadcom pattern?"
python -m src.cli --demo --checklist
```

### With Docker

```bash
docker build -t contract-compliance-auditor .
docker run -p 5000:5000 contract-compliance-auditor   # demo mode by default
```

Then open http://localhost:5000.

### On Kubernetes

```bash
# build & push the image to your registry, update image: in k8s/deployment.yaml, then:
kubectl apply -f k8s/deployment.yaml
kubectl get svc contract-compliance-auditor      # find the external IP
```

The manifest runs 2 replicas in demo mode with resource limits and readiness/liveness probes, fronted by a `LoadBalancer` Service.

### Against live Amazon Bedrock

```bash
export DEMO_MODE=0
export AWS_REGION=us-east-1
export BEDROCK_MODEL_ID=us.anthropic.claude-sonnet-4-20250514-v1:0
# provide AWS credentials with Bedrock access, then run as above
```

---

## Project structure

```
contract-compliance-auditor/
├── Dockerfile               # containerized Flask app (gunicorn)
├── .dockerignore
├── k8s/
│   └── deployment.yaml      # Deployment + Service
├── requirements.txt
├── data/
│   ├── contracts.json       # synthetic contracts (with planted anomalies)
│   └── ledger_entries.json  # synthetic accounting entries
├── src/
│   ├── agent.py             # agent orchestration + Bedrock/demo routing
│   ├── demo_audit.py        # deterministic, credential-free audit + oracle
│   ├── prompts.py           # LLM system & task prompts
│   ├── data_loader.py       # data loading / context preparation
│   ├── config.py            # region, model, paths, temperature
│   └── cli.py               # command-line interface
├── web/
│   ├── server.py            # Flask server (app object: web.server:app)
│   ├── templates/index.html
│   └── static/
└── app.py                   # alternate Streamlit UI
```

---

## Tech

Python · AWS Bedrock (Claude) · agentic AI patterns · prompt engineering · ground-truth evaluation harness · Flask · Docker · Kubernetes · gunicorn

## Notes

This is a portfolio **proof-of-concept**. All contract and ledger data is **synthetic** and generated for demonstration; it does not represent any real company's data. The vendor names are used only to make the sample portfolio realistic.

## License

See [LICENSE](LICENSE).
