"""
Collateral valuation + risk tiers.

Each supported asset sits in a risk tier that sets its base max-LTV and liquidation threshold.
Tiers are driven by volatility, liquidity depth, and age — a stable deep-liquidity asset borrows
far more against than a fresh volatile memecoin.
"""
from dataclasses import dataclass
from typing import Optional

from app.config import Config
from app.services.solana_client import SolanaClient
from app.utils.logger import get_logger


@dataclass
class RiskTier:
    name: str
    max_ltv: float            # base loan-to-value (before credit-score bonus)
    liquidation_threshold: float  # collateral value ratio at which the loan liquidates
    rate_multiplier: float    # multiplies base APR


TIERS = {
    "blue":   RiskTier("blue",   max_ltv=0.70, liquidation_threshold=0.82, rate_multiplier=0.8),
    "stable": RiskTier("stable", max_ltv=0.55, liquidation_threshold=0.70, rate_multiplier=1.0),
    "mid":    RiskTier("mid",    max_ltv=0.40, liquidation_threshold=0.58, rate_multiplier=1.4),
    "degen":  RiskTier("degen",  max_ltv=0.25, liquidation_threshold=0.42, rate_multiplier=2.2),
}

# supported collateral → (tier, kind)
ASSET_TIERS = {
    "SOL":    ("blue", "crypto"),
    "JUP":    ("stable", "crypto"),
    "JTO":    ("stable", "crypto"),
    "PYTH":   ("mid", "crypto"),
    "WIF":    ("mid", "memecoin"),
    "POPCAT": ("degen", "memecoin"),
    "BONK":   ("degen", "memecoin"),
    "AAPLX":  ("blue", "tokenized_stock"),
    "TSLAX":  ("stable", "tokenized_stock"),
    "NVDAX":  ("stable", "tokenized_stock"),
}


@dataclass
class CollateralValuation:
    asset: str
    kind: str
    tier: RiskTier
    price_usd: float
    collateral_amount: float
    collateral_value_sol: float

    def to_dict(self) -> dict:
        return {
            "asset": self.asset,
            "kind": self.kind,
            "tier": self.tier.name,
            "max_ltv": self.tier.max_ltv,
            "liquidation_threshold": self.tier.liquidation_threshold,
            "price_usd": self.price_usd,
            "collateral_amount": self.collateral_amount,
            "collateral_value_sol": round(self.collateral_value_sol, 6),
        }


class ValuationService:
    def __init__(self, solana: Optional[SolanaClient] = None, config: type = Config):
        self._sol = solana or SolanaClient(config)

    def is_supported(self, asset: str) -> bool:
        return asset.upper() in ASSET_TIERS

    def tier_of(self, asset: str) -> RiskTier:
        tier_name, _ = ASSET_TIERS[asset.upper()]
        return TIERS[tier_name]

    def value(self, asset: str, collateral_amount: float) -> CollateralValuation:
        asset = asset.upper()
        if asset not in ASSET_TIERS:
            raise ValueError(f"Unsupported collateral: {asset}")
        tier_name, kind = ASSET_TIERS[asset]
        tier = TIERS[tier_name]
        price_usd = self._sol.get_price_usd(asset) or 0.0
        value_sol = self._sol.to_sol(asset, collateral_amount)
        return CollateralValuation(
            asset=asset, kind=kind, tier=tier, price_usd=price_usd,
            collateral_amount=collateral_amount, collateral_value_sol=value_sol,
        )

    def list_assets(self) -> list[dict]:
        out = []
        for asset, (tier_name, kind) in ASSET_TIERS.items():
            t = TIERS[tier_name]
            out.append({
                "asset": asset, "kind": kind, "tier": t.name,
                "max_ltv": t.max_ltv, "liquidation_threshold": t.liquidation_threshold,
                "rate_multiplier": t.rate_multiplier,
            })
        return out
