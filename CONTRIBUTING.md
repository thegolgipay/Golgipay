# Contributing to Golgipay

PRs welcome.

## Setup
```bash
git clone https://github.com/Golgipay/Golgipay.git
cd Golgipay && cp .env.example .env
npm run setup
```

## Tests
```bash
pytest tests/ -v
```
Fully unit-tested with mocked prices and no LLM/telegram/GPU deps required. Valuation, credit
score, loan engine, and bot handlers are covered.

## Run the bot
```bash
pip install python-telegram-bot
# set TELEGRAM_BOT_TOKEN in .env
python backend/bot/run_bot.py
```

## Branches
`feature/`, `hotfix/`, `chore/`

## Commits
Conventional: `feat:`, `fix:`, `chore:`, `docs:`

## Roadmap
- On-chain settlement (escrow program for collateral + SOL disbursement)
- Real liquidation keeper bot
- More collateral: LP positions, more tokenized stocks
- Lender side: deposit SOL, earn yield from the loan book
- Score portability / attestations other protocols can read
- Variable-rate pools instead of fixed per-tier APR
