import sqlite3
import time
from contextlib import contextmanager
from config import DB_PATH, START_SALDO, ADMIN_IDS, OWNER_ID

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    user_id     INTEGER PRIMARY KEY,
    username    TEXT,
    saldo       INTEGER NOT NULL DEFAULT 0,
    wins        INTEGER NOT NULL DEFAULT 0,
    losses      INTEGER NOT NULL DEFAULT 0,
    created_at  INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS admins (
    user_id     INTEGER PRIMARY KEY,
    added_by    INTEGER NOT NULL,
    added_at    INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS settings (
    key         TEXT PRIMARY KEY,
    value       TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS duels (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    chat_id      INTEGER NOT NULL,
    challenger   INTEGER NOT NULL,
    opponent     INTEGER,
    stake        INTEGER NOT NULL,
    status       TEXT NOT NULL,
    winner       INTEGER,
    created_at   INTEGER NOT NULL,
    expires_at   INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS txs (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER NOT NULL,
    amount      INTEGER NOT NULL,
    kind        TEXT NOT NULL,
    note        TEXT,
    created_at  INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS system_earnings (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    duel_id     INTEGER NOT NULL,
    amount      INTEGER NOT NULL,
    created_at  INTEGER NOT NULL
);
"""

@contextmanager
def conn():
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    try:
        yield c
        c.commit()
    finally:
        c.close()

def init_db():
    with conn() as c:
        c.executescript(SCHEMA)

def ensure_user(uid, username):
    now = int(time.time())
    with conn() as c:
        c.execute(
            "INSERT INTO users(user_id,username,saldo,created_at) VALUES(?,?,?,?) "
            "ON CONFLICT(user_id) DO UPDATE SET username=excluded.username",
            (uid, username, START_SALDO, now),
        )

def get_user(uid):
    with conn() as c:
        return c.execute("SELECT * FROM users WHERE user_id=?", (uid,)).fetchone()

def get_saldo(uid):
    row = get_user(uid)
    return row["saldo"] if row else 0

def add_saldo(uid, amount, kind, note=""):
    with conn() as c:
        c.execute("UPDATE users SET saldo = saldo + ? WHERE user_id=?", (amount, uid))
        c.execute(
            "INSERT INTO txs(user_id,amount,kind,note,created_at) VALUES(?,?,?,?,?)",
            (uid, amount, kind, note, int(time.time())),
        )

def top_users(n=10):
    with conn() as c:
        return c.execute(
            "SELECT user_id,username,saldo,wins,losses FROM users ORDER BY saldo DESC LIMIT ?",
            (n,),
        ).fetchall()

def reset_leaderboard():
    with conn() as c:
        c.execute("UPDATE users SET saldo=?, wins=0, losses=0", (START_SALDO,))

def is_admin(uid):
    if uid in ADMIN_IDS or uid == OWNER_ID:
        return True
    with conn() as c:
        return c.execute("SELECT 1 FROM admins WHERE user_id=?", (uid,)).fetchone() is not None

def add_admin(uid, by):
    with conn() as c:
        c.execute(
            "INSERT OR IGNORE INTO admins(user_id,added_by,added_at) VALUES(?,?,?)",
            (uid, by, int(time.time())),
        )

def list_admins():
    with conn() as c:
        return c.execute("SELECT user_id FROM admins").fetchall()

def set_setting(key, value):
    with conn() as c:
        c.execute(
            "INSERT INTO settings(key,value) VALUES(?,?) "
            "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (key, value),
        )

def get_setting(key, default=""):
    with conn() as c:
        r = c.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
    return r["value"] if r else default
