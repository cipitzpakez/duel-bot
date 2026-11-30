import time
import asyncio
from datetime import datetime
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from telegram.helpers import escape_markdown

from config import MIN_STAKE, MAX_STAKE, DUEL_TIMEOUT_SEC
from db import conn, ensure_user, get_user, get_saldo, add_saldo
from games import DICE_GAMES

SEP = "━━━━━━━━━━━━━━━━━━━"
THROWS_PER_MATCH = 3
MATCH_TIMEOUT_SEC = 120
_pending: dict[int, dict] = {}

def _display(user_row, fallback_id: int) -> str:
    if user_row and user_row["username"]:
        return f"@{user_row['username']}"
    return str(fallback_id)

def _fmt_int(n: int) -> str:
    return f"{n:,}".replace(",", ".")

def hitung_fee(taruhan: int) -> int:
    if taruhan < 5000: return 0
    return ((taruhan // 10000) + 1) * 1000

async def cmd_open(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type not in ("group", "supergroup"): return
    u = update.effective_user
    ensure_user(u.id, u.username)
    
    with conn() as c:
        cur = c.cursor()
        cur.execute("SELECT * FROM duels WHERE chat_id=%s AND status IN ('open', 'playing') LIMIT 1", (update.effective_chat.id,))
        active = cur.fetchone()
        
    if active:
        ch = get_user(active["challenger"])
        op = get_user(active["opponent"]) if active["opponent"] else None
        ch_name = _display(ch, active["challenger"])
        op_name = _display(op, active["opponent"]) if op else "Menunggu Lawan"
        warn = f"❌ *MASIH ADA DUEL AKTIF!*\n\nSesi duel ({escape_markdown(ch_name)} vs {escape_markdown(op_name)}) sedang berlangsung.\nSelesaikan duel saat ini terlebih dahulu."
        await update.message.reply_text(warn, parse_mode="Markdown")
        return

    if len(ctx.args) != 2: return
    stake_txt, emoji_txt = ctx.args
    if emoji_txt not in DICE_GAMES or not stake_txt.isdigit(): return
    stake = int(stake_txt)
    if not (MIN_STAKE <= stake <= MAX_STAKE) or get_saldo(u.id) < stake: return

    game_name, emoji = DICE_GAMES[emoji_txt]
    fee = hitung_fee(stake)
    hadiah = (stake * 2) - fee

    with conn() as c:
        add_saldo(u.id, -stake, "duel_lock", "kunci taruhan")
        cur = c.cursor()
        now = int(time.time())
        cur.execute("INSERT INTO duels(chat_id,challenger,opponent,stake,status,created_at,expires_at) VALUES(%s,%s,%s,%s,%s,%s,%s) RETURNING id", (update.effective_chat.id, u.id, None, stake, "open", now, now + DUEL_TIMEOUT_SEC))
        did = cur.fetchone()["id"]
        cur.execute("INSERT INTO settings(key,value) VALUES(%s,%s) ON CONFLICT (key) DO UPDATE SET value=EXCLUDED.value", (f"duel_game:{did}", emoji))

    text = (
        f"⚔️ TANTANGAN DUEL TERBUKA!\n{SEP}\n"
        f"👤 Penantang: {_display(get_user(u.id), u.id)}\n"
        f"💰 Taruhan: Rp {_fmt_int(stake)}\n"
        f"👑 Pot Kemenangan: Rp {_fmt_int(hadiah)} (Fee: Rp {_fmt_int(fee)})\n"
        f"🎮 Game: 3 {game_name.capitalize()} {emoji}\n"
        f"{SEP}\n👉 Tekan tombol di bawah untuk bertanding!"
    )
    kb = InlineKeyboardMarkup([[InlineKeyboardButton(f"AMBIL (Rp {_fmt_int(stake)})", callback_data=f"take:{did}")], [InlineKeyboardButton("Batal", callback_data=f"cancel:{did}")]])
    await update.message.reply_text(text, reply_markup=kb)

async def on_callback(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    data, u = q.data or "", q.from_user
    ensure_user(u.id, u.username)

    if data.startswith("cancel:"):
        did = int(data.split(":")[1])
        with conn() as c:
            cur = c.cursor()
            cur.execute("SELECT * FROM duels WHERE id=%s AND status='open'", (did,))
            d = cur.fetchone()
            if d and d["challenger"] == u.id:
                cur.execute("UPDATE duels SET status='cancelled' WHERE id=%s", (did,))
                add_saldo(u.id, d["stake"], "duel_refund", "batal")
                await q.edit_message_text("❌ Tantangan dibatalkan.")
        return

    if data.startswith("take:"):
        did = int(data.split(":")[1])
        with conn() as c:
            cur = c.cursor()
            cur.execute("SELECT * FROM duels WHERE id=%s AND status='open'", (did,))
            d = cur.fetchone()
            if not d or d["challenger"] == u.id or get_saldo(u.id) < d["stake"]: return
            add_saldo(u.id, -d["stake"], "duel_lock", "taruhan")
            cur.execute("UPDATE duels SET status='playing', opponent=%s WHERE id=%s", (u.id, did))
            cur.execute("SELECT value FROM settings WHERE key=%s", (f"duel_game:{did}",))
            g = cur.fetchone()
            emoji = g["value"] if g else "🎲"
            
            cur.execute("SELECT * FROM duels WHERE id=%s", (did,))
            d = cur.fetchone()
        
        await q.edit_message_text(f"✅ Diambil oleh @{u.username}! Duel dimulai.")
        await _run_duel(q.message, ctx, d, emoji)

async def _run_duel(message, ctx, d, emoji):
    did = d["id"]
    a_id, b_id = d["challenger"], d["opponent"]
    wins_a = wins_b = 0
    match_lines = []

    for match_no in (1, 2, 3):
        if wins_a >= 2 or wins_b >= 2: break
        await message.reply_text(f"M{match_no} DI MULAI 123 !!!")
        _pending[did] = {"match": match_no, "emoji": emoji, "a_id": a_id, "b_id": b_id, "a_throws": [], "b_throws": [], "event": asyncio.Event()}
        try:
            await asyncio.wait_for(_pending[did]["event"].wait(), timeout=MATCH_TIMEOUT_SEC)
        except asyncio.TimeoutError:
            await message.reply_text("⏰ Match timeout! Uang dikembalikan.")
            with conn() as c:
                cur = c.cursor()
                cur.execute("UPDATE duels SET status='cancelled' WHERE id=%s", (did,))
                add_saldo(a_id, d["stake"], "refund", "timeout")
                add_saldo(b_id, d["stake"], "refund", "timeout")
            _pending.pop(did, None)
            return

        st = _pending.pop(did)
        sum_a, sum_b = sum(st["a_throws"]), sum(st["b_throws"])
        if sum_a > sum_b: wins_a += 1; result = f"WIN {_display(get_user(a_id), a_id)}"
        elif sum_b > sum_a: wins_b += 1; result = f"WIN {_display(get_user(b_id), b_id)}"
        else: result = "SERI"
        
        line = f"M{match_no}\n{result}\n(Total {sum_a} vs {sum_b})"
        match_lines.append(line)
        await message.reply_text(line)

    if wins_a == wins_b:
        with conn() as c:
            cur = c.cursor()
            cur.execute("UPDATE duels SET status='done' WHERE id=%s", (did,))
            add_saldo(a_id, d["stake"], "refund", "seri")
            add_saldo(b_id, d["stake"], "refund", "seri")
        res = "SERI"
    else:
        win_id = a_id if wins_a > wins_b else b_id
        lose_id = b_id if wins_a > wins_b else a_id
        fee = hitung_fee(d["stake"])
        with conn() as c:
            cur = c.cursor()
            add_saldo(win_id, (d["stake"]*2)-fee, "win", f"duel #{did}")
            if fee > 0: 
                cur.execute("INSERT INTO system_earnings(duel_id,amount,created_at) VALUES(%s,%s,%s)", (did, fee, int(time.time())))
            cur.execute("UPDATE users SET wins=wins+1 WHERE user_id=%s", (win_id,))
            cur.execute("UPDATE users SET losses=losses+1 WHERE user_id=%s", (lose_id,))
            cur.execute("UPDATE duels SET status='done', winner=%s WHERE id=%s", (win_id, did))
        res = f"WIN {_display(get_user(win_id), win_id)}"

    tanggal = datetime.now().strftime("%d, %Y %b di %H:%M")
    lines = [f"🗓 [{tanggal}]"] + match_lines + ["", f"🏆 DUEL SELESAI: {res} ({wins_a} - {wins_b})"]
    await message.reply_text("\n\n".join(lines))

async def on_dice(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    msg = update.message
    if not msg.dice: return
    uid = msg.from_user.id
    for did, st in _pending.items():
        if uid in (st["a_id"], st["b_id"]) and msg.dice.emoji == st["emoji"]:
            bucket = st["a_throws"] if uid == st["a_id"] else st["b_throws"]
            if len(bucket) < 3:
                bucket.append(msg.dice.value)
                await msg.reply_text(f"{msg.from_user.first_name}: {msg.dice.emoji} {msg.dice.value} ({len(bucket)}/3)")
                if len(st["a_throws"]) == 3 and len(st["b_throws"]) == 3:
                    st["event"].set()
            break
