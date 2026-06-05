"""
The Golgi Score — an on-chain credit score (300–900) per wallet.

Starts at 600 (fair). Computed from repayment history: repayment ratio, total volume repaid,
current clean-repay streak, and liquidation count. A higher score grants a max-LTV bonus and a
rate discount; a lower score does the opposite.
"""
from dataclasses import dataclass, field
from typing import Optional

from app.utils.logger import get_logger
from app.utils.helpers import utcnow_iso, clamp, safe_div

logger = get_logger(__name__)

_profiles: dict[str, "CreditProfile"] = {}

START_SCORE = 600
MIN_SCORE = 300
MAX_SCORE = 900


@dataclass
class CreditProfile:
    wallet: str
    loans_taken: int = 0
    loans_repaid: int = 0
    liquidations: int = 0
    volume_repaid_sol: float = 0.0
    streak: int = 0
    created_at: str = field(default_factory=utcnow_iso)
    updated_at: str = field(default_factory=utcnow_iso)

    @property
    def repayment_ratio(self) -> float:
        closed = self.loans_repaid + self.liquidations
        return safe_div(self.loans_repaid, closed, 1.0)

    def score(self) -> int:
        # base from repayment ratio (the dominant factor)
        base = MIN_SCORE + self.repayment_ratio * 400          # 300..700
        # volume builds trust (diminishing)
        volume_bonus = clamp(self.volume_repaid_sol / 50.0, 0.0, 1.0) * 120  # up to +120
        # clean-repay streak
        streak_bonus = clamp(self.streak * 12, 0, 100)         # up to +100
        # liquidations bite hard
        liq_penalty = self.liquidations * 60
        raw = base + volume_bonus + streak_bonus - liq_penalty
        # brand-new wallets sit at START_SCORE until they have history
        if self.loans_taken == 0:
            return START_SCORE
        return int(clamp(raw, MIN_SCORE, MAX_SCORE))

    def band(self) -> str:
        s = self.score()
        if s >= 800: return "prime"
        if s >= 700: return "strong"
        if s >= 600: return "fair"
        if s >= 400: return "building"
        return "subprime"

    def terms(self) -> dict:
        """LTV bonus and rate discount granted by the current band."""
        band = self.band()
        table = {
            "prime":    (0.10, -0.30),
            "strong":   (0.05, -0.15),
            "fair":     (0.0, 0.0),
            "building": (-0.05, 0.10),
            "subprime": (-0.10, 0.25),
        }
        ltv_bonus, rate_adj = table[band]
        return {"ltv_bonus": ltv_bonus, "rate_adjustment": rate_adj}

    def to_dict(self) -> dict:
        return {
            "wallet": self.wallet,
            "score": self.score(),
            "band": self.band(),
            "loans_taken": self.loans_taken,
            "loans_repaid": self.loans_repaid,
            "liquidations": self.liquidations,
            "volume_repaid_sol": round(self.volume_repaid_sol, 4),
            "streak": self.streak,
            "repayment_ratio": round(self.repayment_ratio, 4),
            "terms": self.terms(),
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }


class CreditScoreService:
    def get(self, wallet: str) -> CreditProfile:
        return _profiles.setdefault(wallet, CreditProfile(wallet=wallet))

    def on_loan_opened(self, wallet: str) -> CreditProfile:
        p = self.get(wallet)
        p.loans_taken += 1
        p.updated_at = utcnow_iso()
        return p

    def on_repaid(self, wallet: str, amount_sol: float) -> CreditProfile:
        p = self.get(wallet)
        p.loans_repaid += 1
        p.streak += 1
        p.volume_repaid_sol += amount_sol
        p.updated_at = utcnow_iso()
        logger.info(f"Credit up: {wallet[:8]} → {p.score()} ({p.band()})")
        return p

    def on_liquidated(self, wallet: str) -> CreditProfile:
        p = self.get(wallet)
        p.liquidations += 1
        p.streak = 0
        p.updated_at = utcnow_iso()
        logger.info(f"Credit down: {wallet[:8]} → {p.score()} ({p.band()})")
        return p
