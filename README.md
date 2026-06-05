<div align="center">

<img width="1403" height="789" alt="image" src="https://github.com/user-attachments/assets/499858b0-4b1d-4f81-b7c8-c431d67ea157" />


**A permissionless lending protocol on Solana — borrow SOL against your memecoins and tokenized stocks, entirely inside a Telegram chat.**

*Pledge it. Borrow in seconds. Repay and build credit. No forms, no bank, no permission.*

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![Node 18+](https://img.shields.io/badge/node-18+-green.svg)](https://nodejs.org/)
[![Docker](https://img.shields.io/badge/docker-ready-blue.svg)](https://www.docker.com/)
[![CI](https://github.com/Golgipay/Golgipay/actions/workflows/ci.yml/badge.svg)](https://github.com/Golgipay/Golgipay/actions)
[![Solana](https://img.shields.io/badge/Solana-mainnet-9945FF.svg)](https://solana.com/)

[Quickstart](#quickstart) · [How it works](#how-it-works) · [Credit score](#the-credit-score) · [Telegram](#the-telegram-bot) · [API](#api-reference)

</div>

---

## What Golgipay is

You're holding a bag of some memecoin, or a tokenized share of a stock, and you need SOL — for a
fee, a fill, an opportunity that closes in minutes. Selling means taxes, slippage, and giving up
the upside. Every "normal" loan means a form, a credit pull, and a wait.

Golgipay deletes all of that.

You pledge a supported token as collateral, the protocol values it, and you get SOL in your wallet
in seconds — at a loan-to-value the protocol decides per asset based on how risky that asset
actually is. You repay whenever you want. The collateral comes back. And every clean repayment
**builds an on-chain credit score** tied to your wallet that, over time, unlocks higher LTV and
lower rates — reputation you actually own, not a number a bureau keeps on you.

The whole thing lives in a **Telegram chat.** `/borrow`, `/repay`, `/score`. No app to install, no
dashboard to learn. The dashboard exists if you want it; most people will never need it.

---

## How it works

```
        you (in Telegram)
              │  /borrow  (pledge token X)
              ▼
   ┌────────────────────────┐
   │  Collateral Valuation   │  price × risk tier → max LTV, liquidation threshold
   └───────────┬────────────┘
               │
   ┌───────────▼────────────┐
   │      Loan Engine        │  lock collateral, send SOL, accrue interest
   └───────────┬────────────┘
               │  SOL in your wallet, seconds later
        ┌──────┴───────┐
        │  /repay      │──▶ collateral released, loan closed
        │  (or default)│──▶ collateral liquidated if it crosses the threshold
        └──────┬───────┘
               ▼
   ┌────────────────────────┐
   │     Credit Score        │  clean repay → score up → better terms next time
   └────────────────────────┘
```

### Collateral valuation & the risk agent

Not all collateral is equal. A blue-chip is not a three-day-old memecoin. Golgipay's **risk agent**
assigns every supported asset a **risk tier** that sets its max loan-to-value and liquidation
threshold — driven by volatility, liquidity depth, and age. A stable, deep-liquidity asset might
borrow at 70% LTV; a volatile memecoin at 25%. An LLM layer turns the tier into a plain-English
reason so you know *why* your bag borrows what it borrows.

### The loan engine

Open a loan and collateral is locked; SOL is released against it at the approved LTV. Interest
accrues continuously at a rate that depends on the asset's tier **and your credit score**. Repay
principal + interest any time to unlock the collateral. If the collateral's value falls until the
loan crosses the liquidation threshold, the position is liquidated to make lenders whole — the same
mechanic every lending market uses, applied to a long tail of assets nobody else will lend against.

---

## The credit score

This is what makes Golgipay more than a pawn shop.

Every wallet has a **Golgi Score** (300–900, familiar on purpose). It starts in the middle. Each
loan that's repaid cleanly moves it up; each liquidation moves it down. The score is computed from
your actual history: repayment ratio, total volume repaid, current streak, and time in good
standing.

A higher score isn't cosmetic — it directly changes your terms:

| Score band | Max-LTV bonus | Rate discount |
|------------|---------------|---------------|
| 800–900 (prime) | +10% | −30% |
| 700–799 (strong) | +5% | −15% |
| 600–699 (fair) | — | — |
| 400–599 (building) | −5% | +10% |
| 300–399 (subprime) | −10% | +25% |

It's reputation you carry across the protocol, earned by paying people back. The thing credit was
supposed to be before it became a surveillance product.

---

## The Telegram bot

Golgipay is Telegram-first. The bot (`backend/bot/`) speaks the whole protocol:

```
/borrow WIF 1000        → quote: pledge 1000 WIF, borrow ~2.1 SOL at 25% LTV
/confirm                → collateral locked, SOL sent
/loans                  → your open loans, health, accrued interest
/repay <loan_id>        → repay and unlock collateral
/score                  → your Golgi Score + what moves it
```

Same protocol, same REST API underneath — the bot is just the friendliest client.

---

## Quickstart

### Docker

```bash
git clone https://github.com/Golgipay/Golgipay.git
cd Golgipay
cp .env.example .env
docker compose up
```

Dashboard: http://localhost:3000 · API: http://localhost:5001
Run the bot: `python backend/bot/run_bot.py` (set `TELEGRAM_BOT_TOKEN` first)

### Manual

```bash
cd backend && pip install -e . && python run.py
cd frontend && npm install && npm run dev
```

---

## Configuration

```env
LLM_API_KEY=your_key
LLM_MODEL_NAME=claude-sonnet-4-6
SOLANA_RPC_URL=https://api.mainnet-beta.solana.com
TELEGRAM_BOT_TOKEN=your_bot_token

BASE_INTEREST_APR=0.18
LIQUIDATION_BUFFER_PCT=5.0
PROTOCOL_FEE_BPS=50
```

---

## API reference

| Method | Endpoint | Body / Params | Returns |
|--------|----------|---------------|---------|
| `POST` | `/api/loan/quote` | `{wallet, asset, collateral_amount}` | LTV, SOL out, rate, liq price |
| `POST` | `/api/loan/open` | `{wallet, asset, collateral_amount}` | the opened loan |
| `POST` | `/api/loan/<id>/repay` | `{amount?}` | repayment + released collateral |
| `GET`  | `/api/loan/<id>` | — | loan health, accrued interest, liq distance |
| `GET`  | `/api/loans?wallet=` | — | a wallet's loans |
| `GET`  | `/api/score/<wallet>` | — | Golgi Score + factors + terms |
| `GET`  | `/api/assets` | — | supported collateral + risk tiers |

---

## Project structure

```
golgipay/
├── backend/
│   ├── app/
│   │   ├── api/        # loan, score, asset endpoints
│   │   ├── models/     # Loan, CreditProfile, CollateralAsset
│   │   ├── services/   # valuation, loan engine, credit score, risk agent, solana client
│   │   └── utils/      # logger, cache, rate limiter, retry, helpers
│   ├── bot/            # Telegram bot — the primary client
│   └── scripts/        # simulate a borrow → repay → score cycle
├── frontend/           # Vue dashboard: borrow, loans, score, assets
└── tests/
```

---

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

MIT — see [LICENSE](LICENSE).

---

<div align="center">
<sub>Built on Solana. Borrow against anything. Pay people back. Own your credit.</sub>
</div>
