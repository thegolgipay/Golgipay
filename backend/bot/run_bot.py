#!/usr/bin/env python3
"""
Golgipay Telegram bot entrypoint.

Requires: pip install python-telegram-bot  (and TELEGRAM_BOT_TOKEN in .env)
Run: python backend/bot/run_bot.py

The command logic lives in handlers.py (framework-agnostic, unit-tested). This file is only the
thin python-telegram-bot wiring, imported lazily so the rest of the codebase never needs the dep.
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.config import Config
from app.utils.logger import get_logger
from bot import handlers

logger = get_logger("golgipay.bot")


def main():
    if not Config.TELEGRAM_BOT_TOKEN:
        logger.error("TELEGRAM_BOT_TOKEN not set. Add it to .env")
        sys.exit(1)

    try:
        from telegram import Update
        from telegram.ext import Application, CommandHandler, ContextTypes
    except ImportError:
        logger.error("python-telegram-bot not installed. Run: pip install python-telegram-bot")
        sys.exit(1)

    async def start(update, ctx): await update.message.reply_text(handlers.cmd_start(), parse_mode="Markdown")
    async def assets(update, ctx): await update.message.reply_text(handlers.cmd_assets(), parse_mode="Markdown")

    async def borrow(update, ctx):
        wallet = str(update.effective_user.id)  # demo: identify by telegram id
        if len(ctx.args) < 2:
            await update.message.reply_text("Usage: /borrow <ASSET> <AMOUNT>"); return
        asset, amount = ctx.args[0], float(ctx.args[1])
        ctx.user_data["pending"] = (asset, amount)
        await update.message.reply_text(handlers.cmd_borrow(wallet, asset, amount), parse_mode="Markdown")

    async def confirm(update, ctx):
        wallet = str(update.effective_user.id)
        pending = ctx.user_data.get("pending")
        if not pending:
            await update.message.reply_text("Nothing to confirm. Start with /borrow"); return
        asset, amount = pending
        await update.message.reply_text(handlers.cmd_open(wallet, asset, amount), parse_mode="Markdown")
        ctx.user_data.pop("pending", None)

    async def loans_(update, ctx):
        wallet = str(update.effective_user.id)
        await update.message.reply_text(handlers.cmd_loans(wallet), parse_mode="Markdown")

    async def repay(update, ctx):
        if not ctx.args:
            await update.message.reply_text("Usage: /repay <LOAN_ID>"); return
        await update.message.reply_text(handlers.cmd_repay(ctx.args[0]), parse_mode="Markdown")

    async def score(update, ctx):
        wallet = str(update.effective_user.id)
        await update.message.reply_text(handlers.cmd_score(wallet), parse_mode="Markdown")

    app = Application.builder().token(Config.TELEGRAM_BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("assets", assets))
    app.add_handler(CommandHandler("borrow", borrow))
    app.add_handler(CommandHandler("confirm", confirm))
    app.add_handler(CommandHandler("loans", loans_))
    app.add_handler(CommandHandler("repay", repay))
    app.add_handler(CommandHandler("score", score))

    logger.info("Golgipay bot polling...")
    app.run_polling()


if __name__ == "__main__":
    main()
