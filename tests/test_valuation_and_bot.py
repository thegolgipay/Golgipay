import sys, os
from unittest.mock import MagicMock
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

from app.services.solana_client import SolanaClient
from app.services.valuation import ValuationService, TIERS, ASSET_TIERS


def make_val(prices=None):
    prices = prices or {"WIF": 2.50, "SOL": 150.0, "AAPLX": 220.0}
    sol = MagicMock(spec=SolanaClient)
    sol.get_price_usd.side_effect = lambda s: prices.get(s.upper())
    sol.sol_price_usd.side_effect = lambda: prices["SOL"]
    sol.to_sol.side_effect = lambda s, amt: amt * prices[s.upper()] / prices["SOL"]
    return ValuationService(sol)


def test_supported_assets():
    val = make_val()
    assert val.is_supported("WIF")
    assert val.is_supported("aaplx")
    assert not val.is_supported("NOPE")


def test_tiers_have_sane_ordering():
    # blue should allow more LTV than degen
    assert TIERS["blue"].max_ltv > TIERS["degen"].max_ltv
    assert TIERS["blue"].liquidation_threshold > TIERS["degen"].liquidation_threshold


def test_value_in_sol():
    val = make_val()
    v = val.value("WIF", 1000)
    assert abs(v.collateral_value_sol - 16.6667) < 0.01
    assert v.tier.name == "mid"
    assert v.kind == "memecoin"


def test_tokenized_stock_supported():
    val = make_val()
    v = val.value("AAPLX", 10)
    assert v.kind == "tokenized_stock"


def test_list_assets_complete():
    val = make_val()
    assert len(val.list_assets()) == len(ASSET_TIERS)


# --- bot handlers (framework-agnostic, no telegram dep) ---

def test_bot_handlers_render():
    # registry singletons are import-safe; handlers should produce strings
    from bot import handlers
    assert "Golgipay" in handlers.cmd_start()
    assert "collateral" in handlers.cmd_assets().lower()
    s = handlers.cmd_score("DemoWallet11111111")
    assert "Golgi Score" in s
