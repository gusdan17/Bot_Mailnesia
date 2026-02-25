import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton
import feedparser
import random
import string
import requests
from bs4 import BeautifulSoup
import re
import json
import os
import uuid

# Masukkan Token dan ID Admin Anda di sini
TOKEN = '8766773528:AAEDtPxNNUVknayursGeNNH_cB8hHRUgN5E'
ADMIN_ID = 7041062311  # GANTI DENGAN ID TELEGRAM ANDA (TIDAK PAKAI TANDA KUTIP)

bot = telebot.TeleBot(TOKEN)
DB_FILE = 'database.json'

# --- FUNGSI DATABASE LISENSI ---
def load_db():
    if not os.path.exists(DB_FILE):
        with open(DB_FILE, 'w') as f:
            json.dump({"users": [], "keys": []}, f)
    with open(DB_FILE, 'r') as f:
        return json.load(f)

def save_db(data):
    with open(DB_FILE, 'w') as f:
        json.dump(data, f)

def cek_akses(user_id):
    if user_id == ADMIN_ID:
        return True
    db = load_db()
    return user_id in db["users"]

# ==========================================
# --- FITUR KHUSUS ADMIN ---
# ==========================================

@bot.message_handler(commands=['genkey'])
def generate_key(message):
    if message.chat.id != ADMIN_ID:
        return
    
    kode_baru = f"KEY-{uuid.uuid4().hex[:8].upper()}"
    db = load_db()
    db["keys"].append(kode_baru)
    save_db(db)
    
    bot.reply_to(message, f"🔑 **Lisensi Baru Berhasil Dibuat!**\n\n`{kode_baru}`\n\nBerikan kode ini kepada pengguna Anda.", parse_mode="Markdown")

@bot.message_handler(commands=['delkey'])
def delete_key(message):
    if message.chat.id != ADMIN_ID:
        return
    try:
        kode_input = message.text.split()[1]
    except IndexError:
        bot.reply_to(message, "⚠️ Format salah. Gunakan: `/delkey KODE_LISENSI`\nContoh: `/delkey KEY-A1B2C3D4`", parse_mode="Markdown")
        return

    db = load_db()
    if kode_input in db["keys"]:
        db["keys"].remove(kode_input)
        save_db(db)
        bot.reply_to(message, f"🗑️ Lisensi `{kode_input}` berhasil dihapus dan tidak bisa lagi digunakan.", parse_mode="Markdown")
    else:
        bot.reply_to(message, "❌ Kode lisensi tidak ditemukan (mungkin sudah terpakai atau salah ketik).")

@bot.message_handler(commands=['deluser'])
def delete_user(message):
    if message.chat.id != ADMIN_ID:
        return
    try:
        user_id_input = int(message.text.split()[1])
    except (IndexError, ValueError):
        bot.reply_to(message, "⚠️ Format salah. Gunakan: `/deluser ID_TELEGRAM_USER`\nContoh: `/deluser 987654321`", parse_mode="Markdown")
        return

    db = load_db()
    if user_id_input in db["users"]:
        db["users"].remove(user_id_input)
        save_db(db)
        bot.reply_to(message, f"🗑️ Akses untuk User ID `{user_id_input}` berhasil dicabut. Pengguna tidak bisa lagi memakai bot.", parse_mode="Markdown")
    else:
        bot.reply_to(message, "❌ User ID tidak ditemukan di dalam daftar pengguna aktif.")

@bot.message_handler(commands=['listdb'])
def list_database(message):
    if message.chat.id != ADMIN_ID:
        return
    
    db = load_db()
    teks = "🗄 **DATABASE BOT SAAT INI**\n\n"
    
    teks += "**🔑 Lisensi Belum Terpakai:**\n"
    if db["keys"]:
        for k in db["keys"]: teks += f"- `{k}`\n"
    else:
        teks += "- (Kosong)\n"
        
    teks += "\n**👤 User ID Berlisensi Aktif:**\n"
    if db["users"]:
        for u in db["users"]: teks += f"- `{u}`\n"
    else:
        teks += "- (Belum ada pengguna)\n"
        
    bot.reply_to(message, teks, parse_mode="Markdown")

# ==========================================
# --- FITUR PENGGUNA (KLIEN) ---
# ==========================================

@bot.message_handler(commands=['redeem'])
def redeem_key(message):
    try:
        kode_input = message.text.split()[1]
    except IndexError:
        bot.reply_to(message, "⚠️ Format salah. Gunakan: `/redeem KODE_ANDA`", parse_mode="Markdown")
        return
    
    user_id = message.chat.id
    db = load_db()
    
    if user_id in db["users"]:
        bot.reply_to(message, "✅ Akun Anda sudah memiliki lisensi aktif.")
        return
        
    if kode_input in db["keys"]:
        db["keys"].remove(kode_input)
        db["users"].append(user_id)
        save_db(db)
        bot.reply_to(message, "🎉 **Lisensi Berhasil Diklaim!** Akses bot telah dibuka. Ketik /start untuk memunculkan menu.", parse_mode="Markdown")
    else:
        bot.reply_to(message, "❌ Kode lisensi tidak valid atau sudah digunakan.")

def menu_utama():
    markup = ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=False)
    markup.add(KeyboardButton("📬 Cek Inbox"))
    markup.row(KeyboardButton("🎲 Buat Email Random"), KeyboardButton("✏️ Buat Email Kustom"))
    return markup

@bot.message_handler(commands=['start', 'help'])
def send_welcome(message):
    if not cek_akses(message.chat.id):
        teks_tolak = (
            "⛔ **Akses Ditolak!**\n\n"
            "Anda membutuhkan lisensi untuk menggunakan bot ini.\n"
            "Jika Anda memiliki lisensi, gunakan perintah:\n"
            "`/redeem KODE_LISENSI`\n\n"
            f"_(ID Telegram Anda: `{message.chat.id}`)_"
        )
        bot.reply_to(message, teks_tolak, parse_mode="Markdown")
        return

    teks_bantuan = (
        "👋 Halo! Selamat datang di bot verifikasi otomatis.\n"
        "Status Lisensi: ✅ **Aktif**\n\n"
        "Silakan gunakan tombol menu di bawah untuk mulai."
    )
    bot.reply_to(message, teks_bantuan, reply_markup=menu_utama(), parse_mode="Markdown")

# --- MENU BAWAH ---
@bot.message_handler(func=lambda message: message.text in ["🎲 Buat Email Random", "✏️ Buat Email Kustom", "📬 Cek Inbox"])
def handle_menu(message):
    if not cek_akses(message.chat.id):
        bot.reply_to(message, "⛔ Anda tidak memiliki akses. Gunakan /redeem untuk mengklaim lisensi.")
        return
    
    if message.text == "🎲 Buat Email Random":
        karakter = string.ascii_lowercase + string.digits
        nama_random = ''.join(random.choice(karakter) for i in range(8))
        bot.reply_to(message, f"🎲 **Email Random Anda siap!**\n\n📧 Alamat Email: `{nama_random}@mailnesia.com`", parse_mode="Markdown")
    elif message.text == "✏️ Buat Email Kustom":
        msg = bot.reply_to(message, "✏️ **Ketik nama email kustom yang Anda inginkan:**\n_(Hanya gunakan huruf dan angka, tanpa spasi)_", parse_mode="Markdown")
        bot.register_next_step_handler(msg, proses_kustom)
    elif message.text == "📬 Cek Inbox":
        msg = bot.reply_to(message, "📬 **Ketik nama email yang ingin dicek:**\n_(Hanya nama depannya saja, tanpa @mailnesia.com)_", parse_mode="Markdown")
        bot.register_next_step_handler(msg, proses_cek_inbox)

def proses_kustom(message):
    if not cek_akses(message.chat.id): return
    nama_kustom = message.text.lower()
    if not nama_kustom.isalnum():
        bot.reply_to(message, "⚠️ Batal. Harap hanya gunakan huruf dan angka tanpa spasi/simbol.", parse_mode="Markdown")
        return
    bot.reply_to(message, f"✅ **Email Kustom Anda siap!**\n\n📧 Alamat Email: `{nama_kustom}@mailnesia.com`", parse_mode="Markdown")

def proses_cek_inbox(message):
    if not cek_akses(message.chat.id): return
    nama_mailbox = message.text.lower().replace("@mailnesia.com", "")
    pesan_loading = bot.reply_to(message, f"🔄 Sedang mengecek inbox untuk `{nama_mailbox}@mailnesia.com`...", parse_mode="Markdown")
    rss_url = f"https://mailnesia.com/rss/{nama_mailbox}"
    feed = feedparser.parse(rss_url)

    if not feed.entries:
        bot.edit_message_text(f"📭 Inbox untuk **{nama_mailbox}@mailnesia.com** kosong.", chat_id=message.chat.id, message_id=pesan_loading.message_id, parse_mode="Markdown")
        return

    response = f"📬 **5 Pesan Terbaru untuk {nama_mailbox}@mailnesia.com:**\n\n"
    markup = InlineKeyboardMarkup()
    for i, entry in enumerate(feed.entries[:5]):
        judul = entry.title
        link = entry.link
        response += f"**{i+1}. {judul}**\n〰️〰️〰️〰️〰️〰️〰️〰️〰️〰️\n"
        try:
            email_id = link.rstrip('/').split('/')[-1]
            markup.add(InlineKeyboardButton(f"🔑 Ambil OTP dari Pesan {i+1}", callback_data=f"read|{nama_mailbox}|{email_id}"))
        except Exception: pass
    bot.edit_message_text(response, chat_id=message.chat.id, message_id=pesan_loading.message_id, parse_mode="Markdown", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith('read|'))
def callback_read_email(call):
    if not cek_akses(call.message.chat.id):
        bot.answer_callback_query(call.id, "⛔ Akses Ditolak!", show_alert=True)
        return

    _, nama_mailbox, email_id = call.data.split('|')
    url = f"https://mailnesia.com/mailbox/{nama_mailbox}/{email_id}"
    bot.answer_callback_query(call.id, "Sedang mengekstrak OTP...")
    
    try:
        req = requests.get(url)
        soup = BeautifulSoup(req.text, 'html.parser')
        
        isi_pesan = None
        div_plain = soup.find('div', id='text_plain')
        div_html = soup.find('div', id='text_html')
        
        if div_plain: isi_pesan = div_plain.get_text(strip=True, separator=' ')
        elif div_html: isi_pesan = div_html.get_text(strip=True, separator=' ')
        
        if not isi_pesan:
            bot.send_message(call.message.chat.id, "⚠️ Pesan tidak bisa dibaca.", parse_mode="Markdown")
            return
            
        otp_matches = re.findall(r'\b\d{4,8}\b', isi_pesan)
        otp_unik = list(dict.fromkeys(otp_matches))
        
        if otp_unik:
            daftar_otp = "\n".join([f"Kandidat OTP: `{otp}`" for otp in otp_unik])
            teks_balasan = f"🔐 **Kode OTP Berhasil Diekstrak!**\n\n{daftar_otp}\n\n🔗 [Link ke Email Full]({url})"
        else:
            teks_balasan = f"⚠️ **Bot tidak mendeteksi format OTP.**\n🔗 [Cek Manual di sini]({url})"
            
        bot.send_message(call.message.chat.id, teks_balasan, parse_mode="Markdown", disable_web_page_preview=True)
        
    except Exception as e:
        bot.send_message(call.message.chat.id, "❌ Terjadi kesalahan.")

from flask import Flask
import threading

# --- WEB SERVER PALSU AGAR BOT TIDAK MATI DI CLOUD ---
app = Flask(__name__)

@app.route('/')
def home():
    return "Bot Mailnesia sedang berjalan dengan baik!"

def run_web():
    # Render menggunakan port yang diberikan oleh environment, default 8080
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port)

# --- MENJALANKAN SERVER DAN BOT BERSAMAAN ---
if __name__ == "__main__":
    print("Memulai Web Server...")
    t = threading.Thread(target=run_web)
    t.start()
    
    print("Bot Telegram siap melayani 24/7...")
    bot.polling(none_stop=True)
