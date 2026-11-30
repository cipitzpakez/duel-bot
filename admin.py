from telegram import Update
from telegram.ext import ContextTypes
from config import ADMIN_IDS, OWNER_ID
from db import (is_admin, add_admin, list_admins, set_setting,
                ensure_user, add_saldo, get_setting, conn)

async def cmd_setwelcome(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id): return
    text = " ".join(ctx.args)
    if not text:
        await update.message.reply_text("Pakai: /setwelcome <teks>")
        return
    set_setting("welcome", text)
    await update.message.reply_text("Welcome message disimpan.")

async def cmd_tagall(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id): return
    if update.effective_chat.type == "private":
        await update.message.reply_text("Hanya di grup.")
        return
    with conn() as c:
        cur = c.cursor()
        cur.execute("SELECT user_id FROM users")
        users = cur.fetchall()
    mentions = " ".join(f"[{r['user_id']}](tg://user?id={r['user_id']})" for r in users[:50])
    await update.message.reply_text(mentions, parse_mode="Markdown")

async def cmd_broadcast(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id): return
    text = " ".join(ctx.args)
    if not text:
        await update.message.reply_text("Pakai: /broadcast <teks>")
        return
    with conn() as c:
        cur = c.cursor()
        cur.execute("SELECT user_id FROM users")
        users = cur.fetchall()
    sent, failed = 0, 0
    for r in users:
        try:
            await ctx.bot.send_message(r["user_id"], text)
            sent += 1
        except Exception:
            failed += 1
    await update.message.reply_text(f"Broadcast selesai. Terkirim: {sent}, gagal: {failed}")

async def cmd_addadmin(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id): return
    if not ctx.args or not ctx.args[0].isdigit():
        await update.message.reply_text("Pakai: /addadmin <user_id>")
        return
    add_admin(int(ctx.args[0]), update.effective_user.id)
    await update.message.reply_text(f"{ctx.args[0]} ditambahkan sebagai admin.")

async def cmd_listadmin(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id): return
    rows = list_admins()
    base = "\n".join(f"- {r['user_id']}" for r in rows) or "(kosong)"
    await update.message.reply_text(f"Admin env: {ADMIN_IDS}\nAdmin DB:\n{base}")

async def cmd_depo_admin(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id): return
    if not update.message.reply_to_message:
        await update.message.reply_text("Reply pesan member, lalu ketik /depo <jumlah>")
        return
    if len(ctx.args) != 1 or not ctx.args[0].isdigit():
        await update.message.reply_text("Format: /depo 5000")
        return
    amount = int(ctx.args[0])
    target_user = update.message.reply_to_message.from_user
    if target_user.is_bot: return
    ensure_user(target_user.id, target_user.username)
    add_saldo(target_user.id, amount, "depo", f"Depo oleh admin {update.effective_user.id}")
    
    target_name = f"@{target_user.username}" if target_user.username else target_user.first_name
    await update.message.reply_text(f"✅ BERHASIL!\nSaldo {target_name} ditambah Rp {amount:,}".replace(",", "."))

async def cmd_untung(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != OWNER_ID: return
    with conn() as c:
        cur = c.cursor()
        cur.execute("SELECT SUM(amount) as total FROM system_earnings")
        res = cur.fetchone()
        total = res["total"] if res["total"] else 0
    await update.message.reply_text(f"💰 Total keuntungan bot (Fee Admin): Rp {total:,}".replace(",", "."))
