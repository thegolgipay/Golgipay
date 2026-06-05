"""
The loan engine — open / accrue / repay / liquidate SOL loans against collateral.

LTV is the asset's base max-LTV adjusted by the borrower's credit-score bonus. Interest accrues
continuously at base APR × tier multiplier × credit-rate adjustment. A loan liquidates when the
collateral value falls so the debt ratio crosses the tier's liquidation threshold.
"""
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

from app.config import Config
from app.services.solana_client import SolanaClient
from app.services.valuation import ValuationService
from app.services.credit_score import CreditScoreService
from app.utils.logger import get_logger
from app.utils.helpers import new_id, utcnow_iso, clamp, safe_div, short_id
from app.utils.rate_limiter import loan_limiter

logger = get_logger(__name__)

_loans: dict[str, "Loan"] = {}
SECONDS_PER_YEAR = 365 * 24 * 3600


class LoanStatus(str, Enum):
    OPEN = "open"
    REPAID = "repaid"
    LIQUIDATED = "liquidated"


@dataclass
class Loan:
    id: str
    wallet: str
    asset: str
    collateral_amount: float
    principal_sol: float
    apr: float
    ltv: float
    liquidation_threshold: float
    opened_at: str = field(default_factory=utcnow_iso)
    opened_ts: float = field(default_factory=time.time)
    status: LoanStatus = LoanStatus.OPEN
    closed_at: Optional[str] = None
    repaid_sol: float = 0.0

    def accrued_interest(self, now_ts: Optional[float] = None) -> float:
        if self.status != LoanStatus.OPEN:
            return 0.0
        now_ts = now_ts or time.time()
        elapsed = max(0.0, now_ts - self.opened_ts)
        return self.principal_sol * self.apr * (elapsed / SECONDS_PER_YEAR)

    def debt_sol(self, now_ts: Optional[float] = None) -> float:
        return self.principal_sol + self.accrued_interest(now_ts)

    def health(self, collateral_value_sol: float, now_ts: Optional[float] = None) -> float:
        """debt / collateral_value — liquidates when it exceeds liquidation_threshold."""
        return safe_div(self.debt_sol(now_ts), collateral_value_sol, 1.0)

    def to_dict(self, collateral_value_sol: Optional[float] = None) -> dict:
        d = {
            "id": self.id,
            "wallet": self.wallet,
            "asset": self.asset,
            "collateral_amount": self.collateral_amount,
            "principal_sol": round(self.principal_sol, 6),
            "apr": round(self.apr, 4),
            "ltv": round(self.ltv, 4),
            "liquidation_threshold": self.liquidation_threshold,
            "status": self.status.value,
            "accrued_interest_sol": round(self.accrued_interest(), 6),
            "debt_sol": round(self.debt_sol(), 6),
            "opened_at": self.opened_at,
            "closed_at": self.closed_at,
            "repaid_sol": round(self.repaid_sol, 6),
        }
        if collateral_value_sol is not None:
            d["collateral_value_sol"] = round(collateral_value_sol, 6)
            d["health"] = round(self.health(collateral_value_sol), 4)
        return d


@dataclass
class LoanQuote:
    asset: str
    collateral_amount: float
    collateral_value_sol: float
    effective_ltv: float
    sol_out: float
    apr: float
    liquidation_price_usd: float
    tier: str

    def to_dict(self) -> dict:
        return {
            "asset": self.asset,
            "collateral_amount": self.collateral_amount,
            "collateral_value_sol": round(self.collateral_value_sol, 6),
            "effective_ltv": round(self.effective_ltv, 4),
            "sol_out": round(self.sol_out, 6),
            "apr": round(self.apr, 4),
            "liquidation_price_usd": round(self.liquidation_price_usd, 6),
            "tier": self.tier,
        }


class LoanEngine:
    def __init__(self, solana: Optional[SolanaClient] = None,
                 valuation: Optional[ValuationService] = None,
                 credit: Optional[CreditScoreService] = None,
                 config: type = Config):
        self._config = config
        self._sol = solana or SolanaClient(config)
        self._val = valuation or ValuationService(self._sol, config)
        self._credit = credit or CreditScoreService()

    def quote(self, wallet: str, asset: str, collateral_amount: float) -> LoanQuote:
        v = self._val.value(asset, collateral_amount)
        profile = self._credit.get(wallet)
        terms = profile.terms()

        effective_ltv = clamp(v.tier.max_ltv + terms["ltv_bonus"], 0.05, 0.9)
        sol_out = v.collateral_value_sol * effective_ltv
        apr = self._config.BASE_INTEREST_APR * v.tier.rate_multiplier * (1 + terms["rate_adjustment"])

        # liquidation price (USD): price at which debt/collateral_value == liquidation_threshold
        # collateral_value_sol scales linearly with price; at open debt≈sol_out
        liq_ratio = safe_div(effective_ltv, v.tier.liquidation_threshold)
        liq_price_usd = v.price_usd * liq_ratio

        return LoanQuote(
            asset=v.asset, collateral_amount=collateral_amount,
            collateral_value_sol=v.collateral_value_sol, effective_ltv=effective_ltv,
            sol_out=sol_out, apr=apr, liquidation_price_usd=liq_price_usd, tier=v.tier.name,
        )

    def open(self, wallet: str, asset: str, collateral_amount: float) -> Loan:
        loan_limiter.acquire()
        q = self.quote(wallet, asset, collateral_amount)
        if q.sol_out < self._config.MIN_LOAN_SOL:
            raise ValueError(f"Loan below minimum ({self._config.MIN_LOAN_SOL} SOL)")
        if q.sol_out > self._config.MAX_LOAN_SOL:
            raise ValueError(f"Loan exceeds maximum ({self._config.MAX_LOAN_SOL} SOL)")

        loan = Loan(
            id=new_id(), wallet=wallet, asset=q.asset, collateral_amount=collateral_amount,
            principal_sol=q.sol_out, apr=q.apr, ltv=q.effective_ltv,
            liquidation_threshold=self._val.tier_of(asset).liquidation_threshold,
        )
        _loans[loan.id] = loan
        self._credit.on_loan_opened(wallet)
        logger.info(f"Loan opened: {short_id(loan.id)} {wallet[:8]} {collateral_amount} {asset} "
                    f"→ {q.sol_out:.4f} SOL @ {q.apr*100:.1f}% APR")
        return loan

    def repay(self, loan_id: str, amount: Optional[float] = None) -> Loan:
        loan = _loans.get(loan_id)
        if not loan:
            raise ValueError("Loan not found")
        if loan.status != LoanStatus.OPEN:
            raise ValueError(f"Loan is {loan.status.value}")
        debt = loan.debt_sol()
        pay = amount if amount is not None else debt
        if pay < debt - 1e-9:
            raise ValueError(f"Partial repayment not supported; full debt is {debt:.6f} SOL")
        loan.repaid_sol = debt
        loan.status = LoanStatus.REPAID
        loan.closed_at = utcnow_iso()
        self._credit.on_repaid(loan.wallet, debt)
        logger.info(f"Loan repaid: {short_id(loan.id)} {debt:.4f} SOL, collateral released")
        return loan

    def liquidate(self, loan_id: str) -> Loan:
        loan = _loans.get(loan_id)
        if not loan or loan.status != LoanStatus.OPEN:
            return loan
        loan.status = LoanStatus.LIQUIDATED
        loan.closed_at = utcnow_iso()
        self._credit.on_liquidated(loan.wallet)
        logger.info(f"Loan liquidated: {short_id(loan.id)} {loan.wallet[:8]}")
        return loan

    def check_liquidation(self, loan_id: str) -> dict:
        """Re-value collateral and liquidate if the loan crossed the threshold."""
        loan = _loans.get(loan_id)
        if not loan or loan.status != LoanStatus.OPEN:
            return {"loan_id": loan_id, "status": loan.status.value if loan else "not_found"}
        value_sol = self._sol.to_sol(loan.asset, loan.collateral_amount)
        health = loan.health(value_sol)
        if health >= loan.liquidation_threshold:
            self.liquidate(loan_id)
            return {"loan_id": loan_id, "liquidated": True, "health": round(health, 4)}
        return {"loan_id": loan_id, "liquidated": False, "health": round(health, 4)}

    def get(self, loan_id: str) -> Optional[Loan]:
        return _loans.get(loan_id)

    def get_with_health(self, loan_id: str) -> Optional[dict]:
        loan = _loans.get(loan_id)
        if not loan:
            return None
        value_sol = self._sol.to_sol(loan.asset, loan.collateral_amount)
        return loan.to_dict(collateral_value_sol=value_sol)

    def list_for_wallet(self, wallet: str) -> list[Loan]:
        return [l for l in _loans.values() if l.wallet == wallet]
