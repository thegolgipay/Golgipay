"""
Pure, framework-agnostic command logic for the Golgipay Telegram bot.

These functions take parsed arguments and the protocol services, and return the text the bot
should reply with. Keeping them free of python-telegram-bot makes them unit-testable and means
importing this module never requires the telegram dependency.
"""
from app.services.registry import loans, credit, valuation
from app.utils.helpers import short_wallet, format_sol


def cmd_start() -> str:
    return (
        "🧬 *Golgipay* — borrow SOL against your bags, right here.\n\n"
        "/borrow <ASSET> <AMOUNT> — get a loan quote\n"
        "/loans <WALLET> — your open loans\n"
        "/repay <LOAN_ID> — repay and unlock collateral\n"
        "/score <WALLET> — your Golgi Score\n"
        "/assets — supported collateral\n"
    )


def cmd_assets() -> str:
    rows = valuation.list_assets()
    lines = ["*Supported collateral*"]
    for a in rows:
        lines.append(f"`{a['asset']:<7}` {a['tier']:<6} max LTV {int(a['max_ltv']*100)}%  ({a['kind']})")
    return "\n".join(lines)


def cmd_borrow(wallet: str, asset: str, amount: float) -> str:
    try:
        q = loans.quote(wallet, asset, amount)
    except ValueError as e:
        return f"⚠ {e}"
    return (
        f"*Quote — {asset.upper()}*\n"
        f"Pledge: {amount} {asset.upper()}\n"
        f"Borrow: *{q.sol_out:.4f} SOL* at {int(q.effective_ltv*100)}% LTV\n"
        f"APR: {q.apr*100:.1f}%  ·  tier: {q.tier}\n"
        f"Liquidation price: ${q.liquidation_price_usd:.4f}\n\n"
        f"Reply /confirm to lock collateral and receive SOL."
    )


def cmd_open(wallet: str, asset: str, amount: float) -> str:
    try:
        loan = loans.open(wallet, asset, amount)
    except ValueError as e:
        return f"⚠ {e}"
    return (
        f"✅ Loan opened `{loan.id[:8]}`\n"
        f"Sent *{loan.principal_sol:.4f} SOL* to {short_wallet(wallet)}\n"
        f"Repay anytime with /repay {loan.id[:8]}"
    )


def cmd_loans(wallet: str) -> str:
    items = loans.list_for_wallet(wallet)
    if not items:
        return "No open loans."
    lines = [f"*Loans for {short_wallet(wallet)}*"]
    for l in items:
        d = loans.get_with_health(l.id)
        lines.append(
            f"`{l.id[:8]}` {l.asset} · debt {d['debt_sol']:.4f} SOL · "
            f"{l.status.value}" + (f" · health {d.get('health','?')}" if 'health' in d else "")
        )
    return "\n".join(lines)


def cmd_repay(loan_id: str) -> str:
    try:
        loan = loans.repay(loan_id)
    except ValueError as e:
        return f"⚠ {e}"
    return f"✅ Repaid `{loan.id[:8]}` — {loan.repaid_sol:.4f} SOL. Collateral released. Score updated — /score"


def cmd_score(wallet: str) -> str:
    p = credit.get(wallet).to_dict()
    t = p["terms"]
    return (
        f"*Golgi Score — {short_wallet(wallet)}*\n"
        f"*{p['score']}* ({p['band']})\n"
        f"Repaid: {p['loans_repaid']}/{p['loans_taken']}  ·  streak: {p['streak']}  ·  liq: {p['liquidations']}\n"
        f"Terms: LTV {'+' if t['ltv_bonus']>=0 else ''}{int(t['ltv_bonus']*100)}%, "
        f"rate {'+' if t['rate_adjustment']>=0 else ''}{int(t['rate_adjustment']*100)}%"
    )
