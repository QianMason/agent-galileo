from __future__ import annotations
from graph.graph import State
from interfaces import (
    UserProfile, 
    RiskPolicy, 
    RiskTolerance, 
    PortfolioSnapshot, 
    StockPosition,
    Brokerage,
    AccountType,
    StrategyConfig,
    OptionsCapabilities
)
from adapters.snaptrade import get_snaptrade_client
from snaptrade_client import SnapTrade

def user_profile_node(state: State):
    """
    profile builder and set in graph state
    """
    profile = UserProfile(
        investment_goal="make me money",
        risk=get_risk_policy(),
        blacklist=[],
        portfolio=get_user_portfolio(),
        preferences=None
    )
    return {"profile": profile}

def get_risk_policy():
    risk_policy = RiskPolicy(
        tolerance=RiskTolerance.HI,
        description="MAKE ME MONEHHH",
        params={}
    )
    return risk_policy

def get_user_portfolio(cash: float=1000.0) -> list[PortfolioSnapshot]:
    #hard code logic to get from my personal robinhood, eventually make everything configurable
    portfolio_snapshots = []
    #import snaptrade client
    user_id = "thunderpurtz"
    user_secret = "bf7b3d3d-f581-40da-aa24-0a3c9867ceec"
    snaptrade_client = get_snaptrade_client(user_id, user_secret)

    portfolio_snapshots = _process_snaptrade_account_positions(snaptrade_client)
        
    return portfolio_snapshots

def _process_snaptrade_account_positions(client: SnapTrade, brokerage: Brokerage = Brokerage.ROBINHOOD) -> list[PortfolioSnapshot]:
        portfolio_snapshots = []
        accounts = client.get_accounts()
        account_ids = []
        for account in accounts:
            account_ids.append(
                {
                    "id": account["id"],
                    "brokerage": account["institution_name"],
                    "margin": True if account["meta"]["type"].lower() == "margin" else False,
                    "name": account["name"],
                    "total": account["balance"]["total"]["amount"]
                }
            )
        
        #get account holdings/positions with account ids

        #loop over account ids and top level info to set the config for each account
        for account_id in account_ids:
            # cash = account_id.get("total", None)
            account_type = AccountType.TAXABLE
            margin_enabled = account_id.get("margin")
            paper_trading = False
            broker_level_label = None
            options = OptionsCapabilities(
                covered_calls=True,
                covered_puts=True,
                long_calls_puts=True,
                cash_secured_puts=True
            )
            total = account_id.get("total", None)
            strategy_config = StrategyConfig(
                account_type=AccountType.TAXABLE,
                margin_enabled=margin_enabled,
                paper_trading=False,
                broker_level_label=None,
                options=options
            )
            account_positions = client.get_account_positions(account_id["id"])

            parsed_positions = parse_stock_positions(account_positions)

            portfolio_snapshot = PortfolioSnapshot(
                brokerage=Brokerage.ROBINHOOD,
                positions=parsed_positions,
                strategy_config=strategy_config,
                total=total
            )
            portfolio_snapshots.append(portfolio_snapshot)
        return portfolio_snapshots

def parse_stock_positions(account_positions) -> list[StockPosition]:

    positions = []
    tickers = []
    ticker_names = []
    shares = []
    cost_basis = []

    for account_position in account_positions:
        ticker = account_position["symbol"]["symbol"]["symbol"]
        name = account_position["symbol"]["symbol"]["description"]
        num_shares = account_position["units"]
        avg_price = account_position["average_purchase_price"]

        tickers.append(ticker)
        ticker_names.append(name)
        shares.append(num_shares)
        cost_basis.append(avg_price)

    for ticker, name, shares, basis in zip(tickers, ticker_names, shares, cost_basis):
        position = StockPosition(
            ticker=ticker,
            full_name=name,
            shares=shares,
            average_cost=basis
        )
        positions.append(position)
    return positions