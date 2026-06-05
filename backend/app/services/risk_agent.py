from dataclasses import dataclass
from typing import Optional
import httpx

from app.config import Config
from app.services.valuation import ValuationService, RiskTier
from app.utils.logger import get_logger
from app.utils.retry import retry
from app.utils.rate_limiter import llm_limiter
from app.utils.helpers import trim_context

logger = get_logger(__name__)

SYSTEM_PROMPT = """You are Golgipay's risk agent. You explain, in plain language, why a collateral
asset borrows at the loan-to-value it does on a permissionless lending protocol.

You are given the asset, its kind (crypto / memecoin / tokenized_stock), its risk tier, max LTV,
and liquidation threshold. Give a borrower a short, honest read: what makes this asset safe or
risky as collateral, and what they should watch.

Respond ONLY in this format:
VERDICT: [one short phrase, e.g. "deep, stable collateral" / "high-volatility, lend small"]
REASON: [2-3 sentences on volatility, liquidity, and liquidation risk for THIS asset]
WATCH: [one sentence: what would put this loan at risk]"""


@dataclass
class RiskRead:
    verdict: str
    reason: str
    watch: str
    raw: str

    def to_dict(self) -> dict:
        return {"verdict": self.verdict, "reason": self.reason, "watch": self.watch}


class RiskAgent:
    def __init__(self, valuation: Optional[ValuationService] = None, config: type = Config):
        self._val = valuation or ValuationService(config=config)
        self._api_key = config.LLM_API_KEY
        self._base_url = config.LLM_BASE_URL.rstrip("/")
        self._model = config.LLM_MODEL_NAME
        self._http = httpx.Client(timeout=30.0)

    def close(self) -> None:
        self._http.close()

    @retry(max_attempts=3, delay=2.0)
    def assess(self, asset: str) -> RiskRead:
        if not self._val.is_supported(asset):
            raise ValueError(f"Unsupported collateral: {asset}")
        tier: RiskTier = self._val.tier_of(asset)
        llm_limiter.acquire()
        user_msg = (
            f"Asset: {asset.upper()}\n"
            f"Risk tier: {tier.name}\n"
            f"Max LTV: {tier.max_ltv:.0%}\n"
            f"Liquidation threshold: {tier.liquidation_threshold:.0%}\n"
            f"Rate multiplier: {tier.rate_multiplier}x\n\n"
            f"Explain why this asset borrows at this LTV."
        )
        user_msg = trim_context(user_msg, max_tokens=1200)

        is_anthropic = "anthropic" in self._base_url
        if is_anthropic:
            payload = {"model": self._model, "max_tokens": 350, "system": SYSTEM_PROMPT,
                       "messages": [{"role": "user", "content": user_msg}]}
            headers = {"x-api-key": self._api_key, "anthropic-version": "2023-06-01", "content-type": "application/json"}
            resp = self._http.post(f"{self._base_url}/messages", headers=headers, json=payload)
        else:
            payload = {"model": self._model, "max_tokens": 350,
                       "messages": [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": user_msg}]}
            headers = {"Authorization": f"Bearer {self._api_key}", "content-type": "application/json"}
            resp = self._http.post(f"{self._base_url}/chat/completions", headers=headers, json=payload)

        resp.raise_for_status()
        data = resp.json()
        raw = data["content"][0]["text"] if is_anthropic else data["choices"][0]["message"]["content"]
        return self._parse(raw)

    def _parse(self, raw: str) -> RiskRead:
        verdict, reason, watch = "", "", ""
        for line in raw.strip().split("\n"):
            line = line.strip()
            if line.startswith("VERDICT:"): verdict = line.split(":", 1)[1].strip()
            elif line.startswith("REASON:"): reason = line.split(":", 1)[1].strip()
            elif line.startswith("WATCH:"): watch = line.split(":", 1)[1].strip()
        return RiskRead(verdict=verdict, reason=reason, watch=watch, raw=raw)
