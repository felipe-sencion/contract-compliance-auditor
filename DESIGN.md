# Contract Compliance Auditor — Production System Design

## 1. System Overview

> **Contract Compliance Auditor** — An AI-powered system that continuously monitors royalty contracts against accounting records to detect anomalies, prevent phantom accruals, and ensure financial compliance across the contract lifecycle.

## 2. Architecture Diagram

```mermaid
graph TB
    subgraph Triggers["SCHEDULED TRIGGERS"]
        EB[EventBridge<br/>daily / weekly / EOM]
    end

    subgraph Sources["DATA SOURCES"]
        SF[Salesforce<br/>Contracts]
        PR[Prophecy<br/>Royalty Engine]
        GL[GL / Ledger<br/>Accounting System]
        CC[Contract Central<br/>Documents]
    end

    subgraph Orchestration["ORCHESTRATION LAYER"]
        SFN[Step Functions<br/>Workflow Engine]
        subgraph Lambdas["ANALYSIS LAMBDAS"]
            ING[Data Ingestion<br/>& Normalization]
            AI[AI Audit Agent<br/>Bedrock / Claude]
            FS[Finding Store<br/>& Deduplication]
        end
    end

    subgraph Persistence["PERSISTENCE LAYER"]
        DDB[DynamoDB<br/>Findings & History]
        S3[S3<br/>Reports & Raw Data]
    end

    subgraph Notifications["NOTIFICATION & ACTION"]
        SNS[SNS Topics<br/>by severity]
        EMAIL[Email / Slack Alerts]
        TICKET[Ticket Creation<br/>JIRA / SIM]
        DASH[Dashboard Update]
    end

    subgraph UI["USER INTERFACE"]
        WEB[Web Console<br/>React]
        CHAT[Chat / Q&A Interface]
        API[Ad-hoc Audit API]
    end

    EB --> SFN
    SF --> ING
    PR --> ING
    GL --> ING
    CC --> ING
    SFN --> ING
    ING --> AI
    AI --> FS
    FS --> DDB
    FS --> S3
    FS --> SNS
    SNS --> EMAIL
    SNS --> TICKET
    SNS --> DASH
    DDB --> WEB
    DDB --> CHAT
    API --> AI
```

## 3. Core Components

### 3.1 Data Ingestion Layer

**Purpose:** Pull contract and accounting data from source systems, normalize it into a common schema.

| Source | Data | Frequency | Method |
|--------|------|-----------|--------|
| Salesforce | Contract terms, dates, amounts, vendors | Daily | API (REST/Bulk) |
| Prophecy (Royalty Engine) | Accrual calculations, rates, schedules | Daily | Data export/API |
| GL/Accounting System | Journal entries, payments, balances | Daily (EOM full) | Data feed/API |
| Contract Central | Contract documents, amendments | On-change | Event-driven |

**Normalized Schema:**
```
Contract {
  contract_id, vendor, type, payment_structure,
  start_date, end_date, auto_renew,
  amounts (annual/monthly/quarterly/per_unit),
  status, business_unit, source_system
}

LedgerEntry {
  entry_id, contract_id, vendor,
  entry_date, type (accrual/payment/reversal),
  amount, period, description, source_system
}
```

### 3.2 AI Audit Agent (Bedrock/Claude)

**Purpose:** Reason over contract + accounting data to identify anomalies without hardcoded rules.

**Invocation Modes:**
- **Scheduled Full Scan** — monthly, all contracts
- **Triggered Scan** — on contract expiration, amendment, or new data load
- **Ad-hoc Query** — user asks a question via chat interface
- **Focused Scan** — specific contract or vendor on demand

**Agent Capabilities:**
1. Temporal validation (accruals within contract period)
2. Amount verification (entries match contractual terms)
3. Payment activity analysis (balance growth without payments)
4. Pattern detection (cross-contract anomaly identification)
5. Expiration enforcement (lump-sum contracts, non-renewal detection)
6. Explanatory reporting (human-readable findings with evidence)

**Prompt Strategy:**
- System prompt encodes accounting expertise and audit methodology
- Data context is structured text (not raw JSON) for better reasoning
- Conversation history maintained per audit session for follow-ups
- Temperature kept low (0.1) for analytical precision

### 3.3 Orchestration (Step Functions)

**Purpose:** Coordinate the end-to-end audit workflow with retry logic, parallelism, and error handling.

```mermaid
graph LR
    S1[Ingest latest data<br/>from all sources] --> S2[Normalize and<br/>validate data quality]
    S2 --> S3[Partition contracts<br/>into batches]
    S3 --> S4[Invoke AI Agent<br/>per batch ∥ parallel]
    S4 --> S5[Deduplicate findings<br/>against known issues]
    S5 --> S6[Score and<br/>prioritize findings]
    S6 --> S7[Store results +<br/>generate report]
    S7 --> S8[Route notifications<br/>by severity]
```

### 3.4 Findings Store (DynamoDB)

**Purpose:** Track all findings, their lifecycle, and resolution status.

```
Finding {
  finding_id (PK)
  contract_id (GSI)
  vendor
  severity: CRITICAL | HIGH | MEDIUM | LOW
  category: phantom_accrual | amount_mismatch | missing_payment | ...
  status: open | acknowledged | investigating | resolved | false_positive
  financial_impact_estimate
  evidence (structured)
  first_detected_date
  last_seen_date
  assigned_to
  resolution_notes
  audit_run_id
}
```

**Deduplication Logic:** Same contract + same category + overlapping evidence = same finding (update `last_seen_date`). Prevents alert fatigue from repeated scans.

### 3.5 Notification & Action Layer

**Routing by Severity:**
| Severity | Action | SLA |
|----------|--------|-----|
| CRITICAL (>$1M impact) | Page on-call + email VP Finance + auto-create P1 ticket | Immediate |
| HIGH ($100K-$1M) | Email Finance team + create ticket | 24 hours |
| MEDIUM ($10K-$100K) | Weekly digest + dashboard flag | 1 week |
| LOW (<$10K) | Dashboard only | Next quarterly review |

### 3.6 User Interface

**Web Console (React):**
- Portfolio dashboard with risk heatmap
- Finding list with filters (severity, status, vendor, date)
- Contract detail view with timeline of entries + findings
- Audit history and trend charts

**Chat Interface:**
- Natural language Q&A against the contract portfolio
- "Show me all contracts expiring in Q4"
- "Why is the Broadcom balance growing?"
- "Generate a checklist for month-end close"

**Ad-hoc Audit API:**
- REST endpoint to trigger focused audits
- Webhook integration for downstream systems

## 4. Data Flow

```mermaid
graph LR
    A[Source Systems] --> B[Ingest<br/>Lambda]
    B --> C[Normalize<br/>& Validate]
    C --> D[AI Agent<br/>Bedrock]
    D --> E[Findings Store]
    E --> F[Route & Notify]
```

## 5. Security & Compliance

| Concern | Approach |
|---------|----------|
| Data at rest | S3 SSE-KMS, DynamoDB encryption |
| Data in transit | TLS 1.3 everywhere |
| Access control | IAM roles per component, least privilege |
| Audit trail | CloudTrail + all findings versioned |
| PII/sensitive data | Contract amounts are sensitive — restrict access to Finance roles |
| LLM data handling | Bedrock keeps data within AWS boundary, no model training on inputs |
| SOX compliance | All findings immutable once created, resolution requires approval |

## 6. Scalability Considerations

| Dimension | Current (POC) | Production Target |
|-----------|---------------|-------------------|
| Contracts | 7 | 500-2,000 |
| Ledger entries | 33 | 100K-1M per month |
| Scan frequency | Manual | Daily incremental, monthly full |
| Concurrent users | 1 | 20-50 (Finance, Legal, Accounting) |
| Response time (ad-hoc) | ~30s | <60s |
| Full scan time | ~30s | <30 min (parallelized) |

**Scaling Strategy:**
- Partition contracts into batches of 20-50 for parallel AI processing
- Use incremental scans (only new/changed data) for daily runs
- Cache findings to avoid re-analyzing unchanged contracts
- Use Bedrock provisioned throughput if latency becomes an issue

## 7. Cost Estimate (Monthly)

| Component | Estimate |
|-----------|----------|
| Bedrock (Claude Sonnet 4, ~500 contracts/month) | $200-500 |
| Lambda (ingestion + orchestration) | $50-100 |
| Step Functions | $25 |
| DynamoDB | $25-50 |
| S3 | $10 |
| EventBridge | $5 |
| **Total** | **~$300-700/month** |

*Note: This is negligible compared to the $22M+ in prevented misstatements.*

## 8. Phased Rollout

### Phase 1: POC (Current — Weeks 1-3)
- CLI-based agent with mock data
- Demonstrates core AI reasoning capability
- Validates approach with stakeholders

### Phase 2: Connected Prototype (Weeks 4-8)
- Connect to one real data source (likely Prophecy exports)
- Add DynamoDB findings store
- Basic scheduled scanning (weekly)
- Email notifications for CRITICAL findings

### Phase 3: Production MVP (Weeks 9-16)
- All data sources connected
- Step Functions orchestration
- Web dashboard
- Full notification routing
- SOX-compliant audit trail

### Phase 4: Enhancement (Ongoing)
- Chat interface for ad-hoc queries
- Self-learning: agent improves prompts based on false positive feedback
- Contract document parsing (PDF ingestion)
- Cross-business-unit expansion
- Integration with Bhavana's Salesforce AI tool

## 9. Key Design Decisions

| Decision | Choice | Rationale |
|----------|--------|-----------|
| AI vs Rules Engine | AI (LLM) | Catches unanticipated issues, not just predefined patterns. Aligns with Rodrigo's "independent reasoning" vision. |
| Bedrock vs External API | Bedrock | Data stays in AWS, no compliance concerns, managed infrastructure |
| Model choice | Claude Sonnet 4 | Best balance of reasoning quality and cost for financial analysis |
| Batch vs Real-time | Batch (scheduled) | Financial data is inherently periodic (monthly close). Real-time adds complexity without proportional value. |
| Findings deduplication | Yes | Prevents alert fatigue from repeated scans finding same issues |
| Human-in-the-loop | Yes (for actions) | Agent flags issues, humans approve corrections. Critical for SOX compliance. |

## 10. Risks & Mitigations

| Risk | Impact | Mitigation |
|------|--------|-----------|
| LLM hallucination (false findings) | Alert fatigue, lost trust | Low temperature, structured data, confidence scoring, human review |
| Data source access delays | Can't connect to Salesforce/Prophecy | Start with data exports (CSV/JSON), formalize API access in parallel |
| Cost growth with scale | Budget concerns | Incremental scanning, caching, batch optimization |
| Stakeholder expects perfection | Disappointment if agent misses something | Frame as "augmentation" not "replacement" — catches 80%+ automatically |
| SOX audit concerns | Regulatory risk | Immutable findings, approval workflows, full audit trail |

## 11. Success Metrics (Production)

| Metric | Target | Measurement |
|--------|--------|-------------|
| Phantom accruals detected | 100% of cases like Broadcom | Quarterly review against manual findings |
| False positive rate | <10% | Findings marked as false_positive / total findings |
| Time to detection | <30 days from anomaly start | Compare first_detected_date to anomaly start |
| Financial impact prevented | >$5M/year | Sum of financial_impact for resolved findings |
| Manual effort reduction | 50%+ | Hours spent on reconciliation before vs after |
| Contract coverage | 100% | Contracts scanned / total active contracts |
