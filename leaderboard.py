from telegram import Update
from telegram.ext import ContextTypes
from db import top_users, reset_leaderboard, is_admin

async def cmd_top(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    rows = top_users(10)
    body = "\n".join(
        f"{i+1}. {r['username'] or r['user_id']} — Saldo: {r['saldo']} (W{r['wins']}/L{r['losses']})"
        for i, r in enumerate(rows)
    ) or "(kosong)"
    await update.message.reply_text("Leaderboard:\n" + body)

async def cmd_resetleaderboard(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id): return
    reset_leaderboard()
    await update.message.reply_text("Leaderboard direset ke saldo awal.")
