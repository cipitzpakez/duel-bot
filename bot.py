import logging
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, ContextTypes, filters, CallbackQueryHandler

from config import BOT_TOKEN
from db import init_db, ensure_user, get_user, is_admin
from duel import cmd_open, on_callback, on_dice
from admin import cmd_setwelcome, cmd_tagall, cmd_broadcast, cmd_addadmin, cmd_listadmin, cmd_depo_admin, cmd_untung
from leaderboard import cmd_top, cmd_resetleaderboard
from payment import cmd_qr

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("bot")

async def cmd_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    ensure_user(u.id, u.username)
    await update.message.reply_text("Bot Duel siap!\nKetik /help untuk daftar perintah.")

async def cmd_help(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "MEMBER:\n/start /help /profile /poin /top\n"
        "/open <taruhan> <emoji> (Contoh: /open 5000 🎲)\n"
        "/qr — Pembayaran QRIS\n\n"
        "ADMIN:\n/depo <jumlah> (Reply chat member)\n"
        "/setwelcome /tagall /broadcast /addadmin /listadmin\n"
        "/resetleaderboard /untung"
    )

async def cmd_poin(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    ensure_user(u.id, u.username)
    await update.message.reply_text(f"Saldo kamu: {get_user(u.id)['saldo']}")

async def cmd_profile(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    ensure_user(u.id, u.username)
    row = get_user(u.id)
    await update.message.reply_text(f"ID: {u.id}\nSaldo: {row['saldo']}\nW/L: {row['wins']}/{row['losses']}\nAdmin: {is_admin(u.id)}")

def main():
    init_db()
    app = Application.builder().token(BOT_TOKEN).build()
    
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("help", cmd_help))
    app.add_handler(CommandHandler("poin", cmd_poin))
    app.add_handler(CommandHandler("profile", cmd_profile))
    app.add_handler(CommandHandler("open", cmd_open))
    app.add_handler(CommandHandler("qr", cmd_qr))
    app.add_handler(CommandHandler("top", cmd_top))
    app.add_handler(CommandHandler("resetleaderboard", cmd_resetleaderboard))
    app.add_handler(CommandHandler("setwelcome", cmd_setwelcome))
    app.add_handler(CommandHandler("tagall", cmd_tagall))
    app.add_handler(CommandHandler("broadcast", cmd_broadcast))
    app.add_handler(CommandHandler("addadmin", cmd_addadmin))
    app.add_handler(CommandHandler("listadmin", cmd_listadmin))
    app.add_handler(CommandHandler("depo", cmd_depo_admin))
    app.add_handler(CommandHandler("untung", cmd_untung))
    
    app.add_handler(CallbackQueryHandler(on_callback))
    app.add_handler(MessageHandler(filters.Dice.ALL, on_dice))
    
    log.info("starting polling")
    app.run_polling()

if __name__ == "__main__":
    main()
