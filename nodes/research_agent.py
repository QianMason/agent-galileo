from graph.graph import State
from interfaces import ResearchBundleV1
from datetime import datetime

def research_agent_node(state: State):
    
    research_bundle = ResearchBundleV1(
        asof=datetime.now(),
        prices={},
        indicators={},
        news={"news": "news"},
        events={}
    )
    return {"research": research_bundle}