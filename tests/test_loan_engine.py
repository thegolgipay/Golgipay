import sys, os
from unittest.mock import MagicMock
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

from app.services.solana_client import SolanaClient
from app.services.valuation import ValuationService
from app.services.credit_score import CreditScoreService, _profiles
from app.services.loan_engine import LoanEngine, LoanStatus, _loans


def setup_function():
    _loans.clear()
    _profiles.clear()


def make_engine(prices=None):
    prices = prices or {"WIF": 2.50, "SOL": 150.0}
    sol = MagicMock(spec=SolanaClient)
    sol.get_price_usd.side_effect = lambda s: prices.get(s.upper())
    sol.sol_price_usd.side_effect = lambda: prices["SOL"]
    sol.to_sol.side_effect = lambda s, amt: amt * prices[s.upper()] / prices["SOL"]
    val = ValuationService(sol)
    credit = CreditScoreService()
    return LoanEngine(solana=sol, valuation=val, credit=credit), prices, credit


def test_quote_ltv_and_sol_out():
    engine, _, _ = make_engine()
    q = engine.quote("w", "WIF", 1000)
    # 1000 WIF = $2500 = 16.667 SOL; WIF is 'mid' tier max LTV 0.40
    assert abs(q.collateral_value_sol - 16.6667) < 0.01
    assert abs(q.effective_ltv - 0.40) < 0.01
    assert q.sol_out > 0


def test_open_loan_records_and_credits():
    engine, _, credit = make_engine()
    loan = engine.open("w", "WIF", 1000)
    assert loan.status == LoanStatus.OPEN
    assert credit.get("w").loans_taken == 1


def test_unsupported_asset_rejected():
    engine, _, _ = make_engine()
    try:
        engine.quote("w", "FAKECOIN", 100)
        assert False
    except ValueError:
        pass


def test_repay_closes_and_credits():
    engine, _, credit = make_engine()
    loan = engine.open("w", "WIF", 1000)
    repaid = engine.repay(loan.id)
    assert repaid.status == LoanStatus.REPAID
    assert credit.get("w").loans_repaid == 1


def test_higher_credit_gives_higher_ltv():
    engine, _, credit = make_engine()
    w = "w"
    base = engine.quote(w, "WIF", 1000).effective_ltv
    for _ in range(8):
        l = engine.open(w, "WIF", 1000); engine.repay(l.id)
    improved = engine.quote(w, "WIF", 1000).effective_ltv
    assert improved > base


def test_liquidation_when_collateral_crashes():
    engine, prices, credit = make_engine()
    loan = engine.open("w", "WIF", 1000)
    prices["WIF"] = 1.0  # crash
    res = engine.check_liquidation(loan.id)
    assert res["liquidated"] is True
    assert engine.get(loan.id).status == LoanStatus.LIQUIDATED
    assert credit.get("w").liquidations == 1


def test_no_liquidation_when_healthy():
    engine, _, _ = make_engine()
    loan = engine.open("w", "WIF", 1000)
    res = engine.check_liquidation(loan.id)
    assert res["liquidated"] is False


def test_interest_accrues():
    engine, _, _ = make_engine()
    loan = engine.open("w", "WIF", 1000)
    import time
    future = time.time() + 365 * 24 * 3600  # 1 year
    debt = loan.debt_sol(future)
    assert debt > loan.principal_sol
