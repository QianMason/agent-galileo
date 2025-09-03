[research_hub]──┐
                ├──> [trade_formulation]──> [risk_check]──┬─> [approval]─(yes)─> [execution]─> [reconcile]─> [log_outcomes]
[personal_info]─┘                                         │                 └─(no)──> [log_outcomes]
                                                          └─(violations)──> [log_outcomes]


Quick stack (self-contained)

LangGraph app (single service) with nodes:

research_hub (fan-out to sub-agents/tools: prices, indicators, news, calendar)

personal_info (pull goals, risk prefs, portfolio snapshot from DB)

trade_formulation (LLM → TradePlan Pydantic model)

risk_check (code + tiny LLM if needed)

approval (human gate: Slack/console)

execution (adapter: paper by default; Alpaca/Robinhood-crypto opt-in)

reconcile (pull fills; update positions)

log_outcomes (write DB rows; push outcome labels back to Galileo trace)

Storage

Checkpointer: SQLite (dev) → Postgres (prod) for LangGraph state.

Trades DB (Postgres): plans, orders, fills, positions, pnl_ledger.

Scheduling: simple cron (systemd/CloudWatch/EventBridge) to trigger graph runs at your cadence.

Observability

Galileo: node wrappers create a trace, one span per node; attach inputs/outputs (redacted), timings, tool failures, schema errors, approval decisions, broker responses.

