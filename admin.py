from telegram import Update
from telegram.ext import ContextTypes
from config import ADMIN_IDS, OWNER_ID
from db import (is_admin, add_admin, list_admins, set_setting, ensure_user, add_saldo, get_setting, conn)

async def cmd_batalin(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id): return
    if update.effective_chat.type not in ("group", "supergroup"): return
    
    with conn() as c:
        active = c.execute("SELECT id, challenger, opponent, stake FROM duels WHERE chat_id=? AND status IN ('open', 'playing')", (update.effective_chat.id,)).fetchall()
        if not active:
            await update.message.reply_text("✅ Tidak ada duel yang nyangkut di grup ini.")
            return
        for d in active:
            c.execute("UPDATE duels SET status='cancelled' WHERE id=?", (d["id"],))
            if d["opponent"]:
                add_saldo(c, d["challenger"], d["stake"], "refund", f"batal paksa {d['id']}")
                add_saldo(c, d["opponent"], d["stake"], "refund", f"batal paksa {d['id']}")
            else:
                add_saldo(c, d["challenger"], d["stake"], "refund", f"batal paksa {d['id']}")
    await update.message.reply_text("⚠️ Duel nyangkut dibatalkan paksa. Saldo pemain telah dikembalikan.")

# Sertakan fungsi cmd_setwelcome, cmd_tagall, cmd_broadcast, cmd_addadmin, cmd_listadmin, cmd_depo_admin, cmd_untung dari jawaban sebelumnya
