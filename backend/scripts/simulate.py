#!/usr/bin/env python3
"""Simulate a borrow → repay → score cycle, and a liquidation, with mocked prices."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from unittest.mock import MagicMock
from app.services.solana_client import SolanaClient
from app.services.valuation import ValuationService
from app.services.credit_score import CreditScoreService
from app.services.loan_engine import LoanEngine


def main():
    print("\nGolgipay Simulation\n" + "=" * 56)

    sol = MagicMock(spec=SolanaClient)
    # WIF $2.50, SOL $150  → 1000 WIF = $2500 = 16.67 SOL
    prices = {"WIF": 2.50, "SOL": 150.0}
    sol.get_price_usd.side_effect = lambda s: prices.get(s.upper())
    sol.sol_price_usd.side_effect = lambda: prices["SOL"]
    sol.to_sol.side_effect = lambda s, amt: amt * prices[s.upper()] / prices["SOL"]

    val = ValuationService(sol)
    credit = CreditScoreService()
    engine = LoanEngine(solana=sol, valuation=val, credit=credit)

    wallet = "Wa11etDemo1111111111111111111111111111111111"

    print("\n1. Quote: pledge 1000 WIF")
    q = engine.quote(wallet, "WIF", 1000)
    print(f"   collateral={q.collateral_value_sol:.2f} SOL | LTV={q.effective_ltv:.0%} | "
          f"borrow={q.sol_out:.4f} SOL | APR={q.apr*100:.1f}% | tier={q.tier}")

    print("\n2. Open loan")
    loan = engine.open(wallet, "WIF", 1000)
    print(f"   loan {loan.id[:8]} → {loan.principal_sol:.4f} SOL out")
    print(f"   score before repay: {credit.get(wallet).score()} ({credit.get(wallet).band()})")

    print("\n3. Repay")
    engine.repay(loan.id)
    p = credit.get(wallet)
    print(f"   score after repay: {p.score()} ({p.band()}) | streak={p.streak}")

    print("\n4. Three more clean repayments")
    for i in range(3):
        l = engine.open(wallet, "WIF", 1000)
        engine.repay(l.id)
    p = credit.get(wallet)
    print(f"   score now: {p.score()} ({p.band()}) | repaid {p.loans_repaid}/{p.loans_taken}")
    print(f"   terms: {p.terms()}")

    print("\n5. A liquidation (price of WIF crashes)")
    l = engine.open(wallet, "WIF", 1000)
    prices["WIF"] = 1.20  # crash → collateral value falls
    res = engine.check_liquidation(l.id)
    print(f"   check: liquidated={res['liquidated']} health={res['health']}")
    p = credit.get(wallet)
    print(f"   score after liquidation: {p.score()} ({p.band()}) | streak reset to {p.streak}")

    print("\n" + "=" * 56)
    print("Repayments build the score; a liquidation knocks it down.\n")


if __name__ == "__main__":
    main()
