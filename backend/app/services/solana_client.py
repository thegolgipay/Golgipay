from typing import Optional
import httpx

from app.config import Config
from app.utils.logger import get_logger
from app.utils.retry import retry
from app.utils.cache import price_cache
from app.utils.rate_limiter import coingecko_limiter

logger = get_logger(__name__)

# token symbol -> coingecko id (USD price source for collateral valuation)
COINGECKO_IDS = {
    "SOL": "solana", "WIF": "dogwifcoin", "BONK": "bonk",
    "JUP": "jupiter-exchange-solana", "JTO": "jito-governance-token",
    "POPCAT": "popcat", "PYTH": "pyth-network",
    # tokenized stocks (xStocks-style) priced off the underlying
    "AAPLX": "apple", "TSLAX": "tesla", "NVDAX": "nvidia",
}


class SolanaClient:
    def __init__(self, config: type = Config):
        self._cg_base = config.COINGECKO_BASE_URL
        self._cg_key = config.COINGECKO_API_KEY
        self._http = httpx.Client(timeout=15.0)

    def close(self) -> None:
        self._http.close()

    @retry(max_attempts=3, delay=1.0)
    def get_price_usd(self, symbol: str) -> Optional[float]:
        cached = price_cache.get(f"usd:{symbol}")
        if cached is not None:
            return cached
        cg_id = COINGECKO_IDS.get(symbol.upper())
        if not cg_id:
            return None
        coingecko_limiter.wait_and_acquire()
        headers = {"x-cg-demo-api-key": self._cg_key} if self._cg_key else {}
        resp = self._http.get(f"{self._cg_base}/simple/price",
                              params={"ids": cg_id, "vs_currencies": "usd"}, headers=headers)
        resp.raise_for_status()
        price = resp.json().get(cg_id, {}).get("usd")
        if price is not None:
            price_cache.set(f"usd:{symbol}", float(price))
        return float(price) if price is not None else None

    def sol_price_usd(self) -> float:
        return self.get_price_usd("SOL") or 0.0

    def to_sol(self, symbol: str, amount: float) -> float:
        """Convert an amount of `symbol` into SOL terms at current prices."""
        asset_usd = self.get_price_usd(symbol) or 0.0
        sol_usd = self.sol_price_usd()
        if sol_usd == 0:
            return 0.0
        return amount * asset_usd / sol_usd
