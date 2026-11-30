import os
import time
import psycopg2
from psycopg2.extras import DictCursor
from contextlib import contextmanager
from config import START_SALDO, ADMIN_IDS, OWNER_ID

DATABASE_URL = os.getenv("DATABASE_URL", "")

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    user_id     BIGINT PRIMARY KEY,
    username    TEXT,
    saldo       BIGINT NOT NULL DEFAULT 0,
    wins        INT NOT NULL DEFAULT 0,
    losses      INT NOT NULL DEFAULT 0,
    created_at  BIGINT NOT NULL
);
CREATE TABLE IF NOT EXISTS admins (
    user_id     BIGINT PRIMARY KEY,
    added_by    BIGINT NOT NULL,
    added_at    BIGINT NOT NULL
);
CREATE TABLE IF NOT EXISTS settings (
    key         TEXT PRIMARY KEY,
    value       TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS duels (
    id           SERIAL PRIMARY KEY,
    chat_id      BIGINT NOT NULL,
    challenger   BIGINT NOT NULL,
    opponent     BIGINT,
    stake        BIGINT NOT NULL,
    status       TEXT NOT NULL,
    winner       BIGINT,
    created_at   BIGINT NOT NULL,
    expires_at   BIGINT NOT NULL
);
CREATE TABLE IF NOT EXISTS txs (
    id          SERIAL PRIMARY KEY,
    user_id     BIGINT NOT NULL,
    amount      BIGINT NOT NULL,
    kind        TEXT NOT NULL,
    note        TEXT,
    created_at  BIGINT NOT NULL
);
CREATE TABLE IF NOT EXISTS system_earnings (
    id          SERIAL PRIMARY KEY,
    duel_id     INT NOT NULL,
    amount      BIGINT NOT NULL,
    created_at  BIGINT NOT NULL
);
"""

@contextmanager
def conn():
    c = psycopg2.connect(DATABASE_URL, cursor_factory=DictCursor)
    try:
        yield c
        c.commit()
    except Exception as e:
        c.rollback()
        raise e
    finally:
        c.close()

def init_db():
    with conn() as c:
        cur = c.cursor()
        cur.execute(SCHEMA)
        cur.execute("INSERT INTO settings(key,value) VALUES('welcome','Selamat datang {name}') ON CONFLICT (key) DO NOTHING")

def ensure_user(uid, username):
    now = int(time.time())
    with conn() as c:
        cur = c.cursor()
        cur.execute(
            "INSERT INTO users(user_id,username,saldo,created_at) VALUES(%s,%s,%s,%s) "
            "ON CONFLICT(user_id) DO UPDATE SET username=EXCLUDED.username",
            (uid, username, START_SALDO, now),
        )

def get_user(uid):
    with conn() as c:
        cur = c.cursor()
        cur.execute("SELECT * FROM users WHERE user_id=%s", (uid,))
        return cur.fetchone()

def get_saldo(uid):
    row = get_user(uid)
    return row["saldo"] if row else 0

def add_saldo(uid, amount, kind, note=""):
    with conn() as c:
        cur = c.cursor()
        cur.execute("UPDATE users SET saldo = saldo + %s WHERE user_id=%s", (amount, uid))
        cur.execute(
            "INSERT INTO txs(user_id,amount,kind,note,created_at) VALUES(%s,%s,%s,%s,%s)",
            (uid, amount, kind, note, int(time.time())),
        )

def top_users(n=10):
    with conn() as c:
        cur = c.cursor()
        cur.execute(
            "SELECT user_id,username,saldo,wins,losses FROM users ORDER BY saldo DESC LIMIT %s",
            (n,),
        )
        return cur.fetchall()

def reset_leaderboard():
    with conn() as c:
        cur = c.cursor()
        cur.execute("UPDATE users SET saldo=%s, wins=0, losses=0", (START_SALDO,))

def is_admin(uid):
    if uid in ADMIN_IDS or uid == OWNER_ID:
        return True
    with conn() as c:
        cur = c.cursor()
        cur.execute("SELECT 1 FROM admins WHERE user_id=%s", (uid,))
        return cur.fetchone() is not None

def add_admin(uid, by):
    with conn() as c:
        cur = c.cursor()
        cur.execute(
            "INSERT INTO admins(user_id,added_by,added_at) VALUES(%s,%s,%s) ON CONFLICT (user_id) DO NOTHING",
            (uid, by, int(time.time())),
        )

def list_admins():
    with conn() as c:
        cur = c.cursor()
        cur.execute("SELECT user_id FROM admins")
        return cur.fetchall()

def set_setting(key, value):
    with conn() as c:
        cur = c.cursor()
        cur.execute(
            "INSERT INTO settings(key,value) VALUES(%s,%s) "
            "ON CONFLICT(key) DO UPDATE SET value=EXCLUDED.value",
            (key, value),
        )

def get_setting(key, default=""):
    with conn() as c:
        cur = c.cursor()
        cur.execute("SELECT value FROM settings WHERE key=%s", (key,))
        r = cur.fetchone()
        return r["value"] if r else default
