# Golgipay

## Overview
A permissionless lending protocol on Solana, **Telegram-first**. Pledge a supported token
(memecoin or tokenized stock) as collateral, borrow SOL in seconds against a per-asset LTV, repay
to unlock the collateral — and every clean repayment builds an on-chain **Golgi Score** that
improves your terms.

## Stack
- **Backend**: Python 3.11, Flask 3.0, httpx
- **Bot**: python-telegram-bot (the primary client; logic is framework-agnostic in `bot/handlers.py`)
- **Frontend**: Vue 3 + Vite (optional dashboard)
- **AI**: Anthropic Claude (risk agent)

## Structure
```
backend/app/services/
  solana_client.py   — USD prices + token→SOL conversion (CoinGecko)
  valuation.py       — risk tiers (blue/stable/mid/degen) → max LTV + liq threshold per asset [core]
  credit_score.py    — Golgi Score 300–900 from repayment history → LTV bonus + rate discount [core]
  loan_engine.py     — quote / open / accrue / repay / liquidate; LTV = tier + credit bonus [core]
  risk_agent.py      — LLM explains why an asset borrows at its LTV
  registry.py        — shared singletons (one protocol state for API + bot)
backend/bot/
  handlers.py        — pure command logic (/borrow /loans /repay /score), unit-tested, no telegram dep
  run_bot.py         — python-telegram-bot wiring (imported lazily)
```

## Loan math
- collateral value (SOL) = amount × asset_usd / sol_usd
- effective LTV = tier.max_ltv + credit.ltv_bonus  (clamped)
- APR = BASE_APR × tier.rate_multiplier × (1 + credit.rate_adjustment)
- interest accrues continuously; debt = principal + principal×apr×elapsed/year
- liquidation when debt / collateral_value ≥ tier.liquidation_threshold

## Credit score
START 600. score = f(repayment_ratio, volume_repaid, streak, liquidations). Bands prime/strong/
fair/building/subprime map to LTV bonus + rate adjustment. Repay → up; liquidation → down + streak reset.

## API
- `POST /api/loan/quote` · `POST /api/loan/open` · `POST /api/loan/<id>/repay`
- `GET  /api/loan/<id>` · `GET /api/loans?wallet=`
- `GET  /api/score/<wallet>`
- `GET  /api/assets/` · `POST /api/assets/assess`

## Dev
```bash
npm run dev      # api + dashboard
npm run bot      # telegram bot (needs TELEGRAM_BOT_TOKEN + python-telegram-bot)
pytest tests/ -v # no API keys, no telegram dep needed
python backend/scripts/simulate.py  # borrow → repay → score, and a liquidation
```
Tests cover valuation/tiers, the credit score, the loan engine (LTV, interest, liquidation,
credit-driven terms), and the bot handlers.

## Note on git
Commits authored anonymously as the project (no personal contributor).
