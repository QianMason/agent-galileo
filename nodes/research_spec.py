from typing import Iterable
from interfaces import (
    ResearchSpecV1,
    UserProfile,
    InvestmentGuideV1,
    # Op types:
    PricesOp, IndicatorsOp, NewsOp, EventsOp, ResearchOp
)
from graph.graph import State

PROXIES = ["SPY", "QQQ"]
MAX_SYMBOLS = 25

def _uniq_upper(xs: Iterable[str]) -> list[str]:
    out, seen = [], set()
    for s in xs or []:
        u = s.upper()
        if u not in seen:
            seen.add(u); out.append(u)
    return out

def _portfolio_symbols(profile: UserProfile | None) -> list[str]:
    if not profile or not profile.portfolio:
        return []
    syms: list[str] = []
    for snap in profile.portfolio:
        for pos in (snap.positions or []):
            # include only positive positions; tweak as you like
            if getattr(pos, "shares", 0) and getattr(pos, "ticker", None):
                syms.append(pos.ticker)
    return syms

def _apply_blacklist_cap(symbols: list[str], blacklist: list[str] | None) -> list[str]:
    bl = set(_uniq_upper(blacklist or []))
    symbols = [s for s in _uniq_upper(symbols) if s not in bl]
    return symbols[:MAX_SYMBOLS]

def _ops_for_horizon(h: str | None, id: str) -> list[ResearchOp]:
    # Default to "days" if horizon absent in your InvestmentGuideV1 (your sample shows only summary/key_rules)
    horizon = (h or "days").lower()

    if horizon == "hours":
        return [
            PricesOp(request_id=id, cap="prices_ohlcv", scope="SYMBOL", window="14d", interval="1h"),
            IndicatorsOp(request_id=id, cap="indicators", scope="SYMBOL", indicators=["rsi","atr"]),
            NewsOp(request_id=id, cap="news", scope="SYMBOL", lookback="3d", limit=30),
            NewsOp(request_id=id, cap="news", scope="GLOBAL", topics=["rates","inflation"], lookback="7d", limit=80),
            EventsOp(request_id=id, cap="events", scope="SYMBOL", kinds=["earnings"], lookback="30d"),
        ]
    elif horizon == "weeks":
        return [
            PricesOp(request_id=id, cap="prices_ohlcv", scope="SYMBOL", window="2y", interval="1d"),
            IndicatorsOp(request_id=id, cap="indicators", scope="SYMBOL", indicators=["sma50","sma200","macd"]),
            NewsOp(request_id=id, cap="news", scope="SYMBOL", lookback="14d", limit=80),
            NewsOp(request_id=id, cap="news", scope="GLOBAL", topics=["fomc","yields"], lookback="30d", limit=120),
            EventsOp(request_id=id, cap="events", scope="SYMBOL", kinds=["earnings"], lookback="90d"),
        ]
    else:  # "days"
        return [
            PricesOp(request_id=id, cap="prices_ohlcv", scope="SYMBOL", window="90d", interval="1d"),
            IndicatorsOp(request_id=id, cap="indicators", scope="SYMBOL", indicators=["rsi","sma50","sma200","atr"]),
            NewsOp(request_id=id, cap="news", scope="SYMBOL", lookback="7d", limit=50),
            NewsOp(request_id=id, cap="news", scope="GLOBAL", topics=["rates","inflation"], lookback="14d", limit=100),
            EventsOp(request_id=id, cap="events", scope="SYMBOL", kinds=["earnings"], lookback="60d"),
        ]

def research_spec_builder_node(state: State):
    print("investment guide and user profile to build spec")

    profile: UserProfile | None = state.get("profile")
    guide: InvestmentGuideV1 | None = state.get("investment_guide")

    # 1) symbols = holdings ∪ proxies − blacklist, capped
    held = _portfolio_symbols(profile)
    syms_seed = PROXIES + held
    blacklist = getattr(profile, "blacklist", []) or getattr(guide, "blacklist", []) if guide else []
    symbols = _apply_blacklist_cap(syms_seed, blacklist)

    # 2) ops = small template by horizon (fallback to "days" if not present)
    horizon = getattr(guide, "horizon", None)  # add `horizon` to InvestmentGuideV1 later if missing
    ops = _ops_for_horizon(horizon, state["id"])

    spec = ResearchSpecV1(symbols=symbols, ops=ops)

    return {"spec": spec}