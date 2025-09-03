from interfaces import TradePlanV1
from graph.graph import State
from datetime import datetime
from pydantic_ai import Agent

def trade_formulation_node(state: State):
    trade_plan = TradePlanV1(
        plan_id="plan_id",
        timestamp=datetime.now(),
        universe=["universe"],
        rationale="rationale string",
        orders=[],
        horizon='hours',
        confidence=0.9,
        review_required=True
    )
    return {"plan": trade_plan}