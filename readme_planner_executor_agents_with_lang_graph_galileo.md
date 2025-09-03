# Agentic Trading Assistant (Planner/Executor) — LangGraph + Galileo

> Single‑file README capturing the role context, architecture, infra plan, contracts, and observability strategy you can paste into a fresh repo.

## 0) Context & Goals
- **Role**: Forward‑Deployed Engineer (FDE) at **Galileo AI**. Initial weeks emphasize demos, custom integrations, and reliability/evals for agentic apps.
- **Ramp project**: Build a **low‑frequency trading assistant** (minutes → weeks, not HFT) to practice **agent orchestration** (LangGraph) + **observability/evaluation** (Galileo v2), while using **paper trading** by default and strict guardrails.
- **Outcome**: A demoable, reliable agent flow that showcases end‑to‑end visibility: *inputs → reasoning → risk checks → approvals → execution → outcomes*, with metrics in both Galileo and a local DB.

> ⚠️ **Disclaimer**: This project is for research/education. It is **not financial advice**. Keep paper trading as the default. For any live execution, use sanctioned broker APIs, strict caps, and a manual approval gate.

---

## 1) What an FDE does (first 60–90 days)
- **Customer‑facing prototyping**: Stand up small, domain‑specific agent/RAG demos; package them as repeatable templates.
- **Observability‑by‑default**: Instrument with **Galileo v2** (traces, spans, evals, guardrails) from day one.
- **Pre‑sales ↔ post‑sales bridge**: Unblock pilots (SDK integration, eval design, data pipelines) and convert wins into case studies/recipes.
- **Tight feedback loop**: File SDK/docs/product gaps; propose fixes.

---

## 2) Design Philosophy
**LLM ≠ agent.** The LLM knows generic trading concepts but not **today’s data** or **your constraints**. The **agent** provides tools for fresh data, personalization (risk/horizon), state/memory, decomposition, guardrails, and observability.

**Two‑agent split** keeps responsibilities crisp:
- **Planner** (Trade Formulation): reason on current data + personal profile → propose a **TradePlan** (structured JSON).
- **Executor** (Policy & Broker): validate policy, require manual approval, route to paper/live broker, reconcile fills, log outcomes.

Cadence is **low‑frequency** (e.g., daily + optional intraday checks). No millisecond/HFT logic.

---

## 3) Framework Choice
- **Orchestration**: **LangGraph** for stateful, multi‑step flows (nodes, edges, branching, retries, human‑in‑the‑loop, checkpointing/persistence).
- **Typing/validation**: **Pydantic** models to strictly type node I/O (PydanticAI optional inside nodes for structured LLM outputs).
- **Observability/Evals/Guardrails**: **Galileo v2** SDK for traces, metrics, eval runs, dashboards, and failure taxonomies.
- **Relationship**: **LangGraph executes** the agent; **Galileo observes/evaluates/guardrails** it. They are complementary, not substitutes.

---

## 4) Graph Layout (LangGraph)
```
[research_hub]──┐
                ├──> [trade_formulation] → [risk_check] ──┬─> [approval] ─(yes)→ [execution] → [reconcile] → [log_outcomes]
[personal_info]─┘                                         │                   └─(no) → [log_outcomes]
                                                          └─(violations) → [log_outcomes]
```
**Node roles**
- `research_hub`: Fetch prices/technicals/news/earnings → JSON bundles w/ timestamps.
- `personal_info`: Load risk profile, goals, blacklists, portfolio snapshot.
- `trade_formulation`: LLM → **TradePlanV1** (strict schema). Never guess prices—use tool payloads only.
- `risk_check`: Code rules (+ optional tiny LLM) → approve/violations; normalize sizes & stops.
- `approval`: Slack/web console gate. Pauses graph; resumes on interaction.
- `execution`: Paper broker adapter by default; optionally sanctioned live adapter. Idempotent order keys.
- `reconcile`: Pull fills; update positions.
- `log_outcomes`: Persist plans/orders/fills/positions; emit outcome labels back to the original Galileo trace.

---

## 5) JSON Contracts (Pydantic)
**Planner → Executor: `TradePlanV1`**
```json
{
  "plan_id": "2025-08-25-0900-NVDA-001",
  "timestamp": "2025-08-25T19:00:00Z",
  "universe": ["NVDA","QQQ","SPY"],
  "rationale": "Earnings follow-through; trend intact; RSI ~55",
  "constraints_considered": ["max_daily_risk_1pct","earnings_blackout"],
  "orders": [
    {"symbol":"NVDA","side":"BUY","type":"LIMIT","limit":114.30,
     "size_pct_equity":0.45,"stop":108.50,"target":124.00,"time_in_force":"DAY"}
  ],
  "horizon": "days",
  "confidence": 0.62,
  "review_required": true
}
```
**Executor → Logs: `ExecutionReportV1`**
```json
{
  "plan_id": "2025-08-25-0900-NVDA-001",
  "status": "PARTIALLY_FILLED",
  "fills": [{"symbol":"NVDA","qty":10,"price":114.25,"ts":"..."}],
  "rejections": [],
  "alerts": ["slippage_gt_threshold"],
  "next_check_at": "2025-08-26T19:00:00Z"
}
```

---

## 6) Observability with Galileo (v2)
**Trace model**
- **Trace** = one graph run (e.g., daily 09:00 check).
- **Span per node** with: node name, start/end timestamps, model + prompt hash (for LLM nodes), input/output sizes (redacted), schema pass/fail, retry counts, tool latencies/error codes, approval decision/actor, broker latencies/rejections, circuit‑breaker state.

**Labels to log**
- **Reliability**: tool‑call success %, timeouts, JSON‑parse failure rate, “hallucination proxy” (referencing data not fetched), retries.
- **Quality (ex‑ante)**: approval rate, policy‑violation rate, average stop distance, exposure %.
- **Outcomes (ex‑post)**: realized P&L, win/loss, duration, max drawdown, stop/target hits.

**Close the loop**
- When a trade closes, update the originating trace with outcome labels (`realized_pnl`, `duration_seconds`, `hit_stop/target`) to correlate **prompt/model/config → business results** in Galileo dashboards/evals.

---

## 7) Tools & External Services
- **Market data**: Polygon/Finnhub/Alpha Vantage (OHLCV; earnings calendar; news). Keep intervals suitable for low‑frequency decisions.
- **Brokers**:
  - **Equities (paper/live)**: prefer sanctioned APIs (e.g., Alpaca for demos/paper).
  - **Robinhood**: public API coverage is **crypto** focused; equities API is not publicly supported. For any live demo, use tiny‑notional crypto w/ explicit approvals—or stick to paper for equities.
- **Approvals/UI**: Slack bot first (buttons or slash commands); small web console later.

---

## 8) Infra Options
### A) Single‑box MVP (one EC2)
- **Instance**: t3.small/t4g.small; **Docker Compose** services:
  - `app`: FastAPI + LangGraph (all nodes; Slack webhook; Galileo SDK)
  - `db`: Postgres (trades + positions + LangGraph checkpointer)
  - `redis` (optional): rate limiting/transient state
  - `nginx` + Let’s Encrypt companion (TLS)
  - `backup`: nightly `pg_dump` → S3 (instance profile)
- **Scheduling**: host cron hitting `POST /runs/daily` and any intraday cadence.
- **Logging/metrics**: CloudWatch agent for container logs + CPU/mem/disk.
- **Backups**: nightly dumps + EBS snapshots.
- **Security**: SG allow :443; :22 from your IP; secrets via SSM/Secrets Manager or docker secrets; never log secrets.

### B) Lean cloud‑native
- **Compute**: AWS ECS Fargate (single service for the graph app).
- **Scheduler**: EventBridge rules.
- **DB**: RDS Postgres; **Secrets Manager** for keys.
- **(Optional)**: SQS between Planner→Executor if you want hard decoupling.

> Costs: EC2 MVP typically ~$25–$50/mo infra (ex‑data providers). Cloud‑native adds modestly (RDS, Fargate).

---

## 9) Data Model (Postgres)
Minimal tables (extend as needed):
- `trade_plans(plan_id PK, run_id, created_at, prompt_hash, model, universe jsonb, rationale text, plan jsonb, status text)`
- `orders(order_id PK, plan_id FK, symbol, side, type, limit_price, stop_price, target_price, size_pct_equity, tif, status)`
- `fills(fill_id PK, order_id FK, qty, price, ts)`
- `positions(symbol PK, qty, avg_cost, last_update)`
- `pnl_ledger(entry_id PK, symbol, realized, unrealized, ts)`
- `eval_labels(trace_id, plan_id, realized_pnl, hit_target boolean, hit_stop boolean, duration_seconds, notes)`

> Keep **LangGraph checkpointer** in this DB (separate schema) or a separate SQLite/RDS instance.

---

## 10) Metrics & Dashboards
**Galileo (LLM/reliability)**
- Tool success %, timeout rate, JSON schema failures.
- Latency p95 per node; retries; hallucination proxy rate.
- Approval rate, rule‑violation rate.

**Trades DB (business/performance)**
- Win rate, P&L per trade/symbol/strategy, time‑in‑trade vs horizon, max drawdown.
- Exposure over time; stop/target hit rates.

**Bridge** by pushing outcome labels back into the originating trace. This lets you analyze **prompt/model version → reliability → profitability**.

---

## 11) Milestones (2‑week ramp)
**Week 1**
1) Bring up EC2 Compose stack (app + Postgres).  
2) Implement `research_hub` + `personal_info` + `trade_formulation` → validated **TradePlanV1**.  
3) Wire **Galileo v2** tracing/spans; ship a first Reliability dashboard.  
4) Add paper‑executor stub + Slack approval gate.

**Week 2**
1) Implement policy rules (max exposure, earnings blackout, daily loss cap, blacklists).  
2) Execution + reconciliation → persist orders/fills/positions; emit labels to traces.  
3) Tiny backtest runner (historical slices) → compare prompt/model variants; record to Galileo eval runs.  
4) 1–2 page internal readout with screenshots of traces/evals + lessons learned.

---

## 12) Runbook (Ops quick start)
- **Secrets**: set in `.env` or SSM/Secrets Manager (Galileo API key, data provider keys, broker keys, Slack token, DB URL).
- **Scheduler**: cron or EventBridge hitting `POST /runs/daily`.
- **Approvals**: Slack bot posts plan summary (exposure, stops/targets); Approve/Reject resumes the paused run.
- **Idempotency**: `order_key = sha256(plan_id + order_fields)`; executor checks before placing.
- **Failover**: on broker errors, switch to paper adapter; open a circuit for N minutes; alert.
- **Backups**: nightly `pg_dump` to S3; weekly EBS snapshot (EC2) or automated RDS snapshots.

---

## 13) Safety & Compliance
- Keep **paper** as default; for live funds use tiny notionals + explicit approvals.
- Respect broker/data **ToS**; avoid unofficial endpoints for live equities. Prefer sanctioned APIs.
- **Caps**: per‑order size, per‑day loss cap, earnings blackout windows.
- **Secrets**: never log credentials; redact in spans; store in Secrets Manager/Parameter Store.
- **Auditability**: persist `plan_id`, approver identity, and full `ExecutionReport`.

---

## 14) Live Tweaking the Agent’s Knowledge
- **Versioned prompts**: keep your system prompt in a file; log a **prompt hash** each run.
- **Feature flags**: toggle tools (e.g., news sentiment on/off) and compare in evals.
- **State comparison**: feed prior thesis; ask “what changed materially?” to adjust exits.
- **Parameter sweeps**: prompt variants, temperatures, few‑shot tweaks; compare via Galileo eval runs.

---

## 15) FAQ
**Q: Is Galileo’s Agent Reliability Platform the same as LangGraph?**  
**A:** No. **LangGraph** executes your multi‑step agent (routing, state, approvals). **Galileo** measures/debugs/improves it (traces, evals, guardrails, dashboards). They’re complementary and designed to be used together.

**Q: Can this all run on one machine?**  
**A:** Yes. EC2 + Docker Compose for MVP (app, Postgres, optional Redis, nginx/TLS, backups). Upgrade to ECS/RDS later without changing the core app.

**Q: Where do “business” vs “LLM ops” metrics live?**  
**A:** Business (P&L, win rate) in your Postgres; LLM ops (reliability, latency, failures) in Galileo. Bridge them by writing outcome labels back to traces.

---

## 16) Repo Skeleton (suggested)
```
.
├── app/
│   ├── main.py                 # FastAPI endpoints: /runs/*, /webhooks/approval
│   ├── graph.py                # LangGraph construction (nodes + edges + checkpointer)
│   ├── nodes/
│   │   ├── research_hub.py
│   │   ├── personal_info.py
│   │   ├── trade_formulation.py
│   │   ├── risk_check.py
│   │   ├── approval.py
│   │   ├── execution.py
│   │   └── reconcile.py
│   ├── observability/
│   │   └── galileo.py          # Trace/span helpers; redaction; label helpers
│   ├── models/
│   │   ├── trade_plan.py       # Pydantic: TradePlanV1
│   │   └── execution_report.py # Pydantic: ExecutionReportV1
│   ├── tools/                  # market data, news, calendar, broker adapters
│   └── db/
│       ├── schema.sql          # tables from §9
│       └── repo.py             # CRUD for plans/orders/fills/positions
├── docker-compose.yml
├── .env.example
└── README.md                   # this document
```

---

## 17) Next Steps
1) Spin up EC2 + Compose; create DB from `schema.sql`.  
2) Implement `research_hub` and `trade_formulation` returning valid **TradePlanV1**.  
3) Add **Galileo** tracing/spans + a basic Reliability dashboard.  
4) Add Slack approval + paper execution; reconcile + persist.  
5) Run a small historical eval; attach outcome labels back to traces; write a 1–2 page readout.

---

**End of README**

