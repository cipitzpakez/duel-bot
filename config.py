import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
ADMIN_IDS = [int(x) for x in os.getenv("ADMIN_IDS", "").split(",") if x.strip().isdigit()]
OWNER_ID = int(os.getenv("OWNER_ID", "0"))
DB_PATH = "data.db" # Tidak dipakai lagi, tapi dibiarkan agar tidak error
START_SALDO = int(os.getenv("START_SALDO", "0"))
MIN_STAKE = int(os.getenv("MIN_STAKE", "5000"))
MAX_STAKE = int(os.getenv("MAX_STAKE", "100000000"))
DUEL_TIMEOUT_SEC = int(os.getenv("DUEL_TIMEOUT_SEC", "120"))

if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN is not set")
