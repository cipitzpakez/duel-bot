import os
import logging
from telegram import Update
from telegram.ext import ContextTypes

logger = logging.getLogger(__name__)

# Bot akan mengecek ekstensi gambar yang umum secara otomatis
POSSIBLE_QRIS = ["qris.jpg", "qris.jpeg", "qris.png"]

async def cmd_qr(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    file_path = None
    
    # 1. Cari file QRIS di folder bot
    for filename in POSSIBLE_QRIS:
        if os.path.exists(filename) and os.path.getsize(filename) > 0:
            file_path = filename
            break

    # 2. Jika tidak ketemu, kirim pesan error
    if not file_path:
        await update.message.reply_text(
            "⚠️ Maaf, gambar QRIS belum diatur atau file tidak ditemukan di server.\n"
            "Pastikan nama file adalah `qris.jpg` / `qris.png` dan berada di folder yang sama dengan bot.py."
        )
        return

    caption = (
        "💳 <b>PEMBAYARAN QRIS APTZ</b>\n\n"
        "1. Scan QR di atas menggunakan m-banking atau e-wallet.\n"
        "2. Transfer sesuai nominal yang diinginkan.\n"
        "3. Setelah transfer, kirim screenshot bukti ke grup dan tag Admin.\n\n"
        "Saldo akan otomatis ditambahkan oleh Admin setelah dicek."
    )

    try:
        # 3. Buka dan kirim file gambar
        with open(file_path, "rb") as f:
            await update.message.reply_photo(
                photo=f, 
                caption=caption, 
                parse_mode="HTML" # Pakai HTML agar teks tebal lebih stabil
            )
        logger.info(f"QRIS berhasil dikirim menggunakan file: {file_path}")
        
    except Exception as e:
        logger.error(f"Gagal mengirim QRIS: {e}")
        await update.message.reply_text(
            "⚠️ Terjadi kesalahan saat mengirim gambar. Pastikan file gambar tidak rusak."
      )
