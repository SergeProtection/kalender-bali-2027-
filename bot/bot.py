"""
Kalender Bali 2027 - Telegram bot
Replies to /start (and any message) with a button that opens the Mini App.
No extra packages needed: only the Python standard library.

Environment variables (set them in Railway -> Variables, never in this file):
  BOT_TOKEN   - the token from @BotFather
  WEBAPP_URL  - your GitHub Pages link, e.g. https://yourname.github.io/kalender-bali-2027/
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request

TOKEN = os.environ.get("BOT_TOKEN", "").strip()
WEBAPP_URL = os.environ.get("WEBAPP_URL", "").strip()

if not TOKEN or not WEBAPP_URL.startswith("https://"):
    print("ERROR: set BOT_TOKEN and WEBAPP_URL (must start with https://) in Railway Variables.", flush=True)
    sys.exit(1)

API = f"https://api.telegram.org/bot{TOKEN}/"

WELCOME = (
    "🙏 <b>Om Swastyastu!</b>\n\n"
    "Selamat datang di <b>Kalender Bali 2027</b>.\n"
    "Wuku, wewaran, purnama &amp; tilem, rerainan, hari libur dan otonan "
    "— semuanya dalam tampilan kalender Bali klasik.\n\n"
    "Tekan tombol di bawah untuk membuka kalender.\n\n"
    "<i>Welcome! Tap the button below to open the Balinese calendar.</i>"
)

HELP = (
    "📅 <b>Cara memakai</b>\n"
    "• Tekan <b>Buka Kalender</b> atau tombol <b>Kalender</b> di kiri bawah.\n"
    "• Geser kiri/kanan untuk ganti bulan.\n"
    "• Ketuk tanggal untuk detail lengkap (wewaran, urip, watek, lintang, sasih).\n"
    "• Tab <b>Rerainan</b>: semua hari raya 2027.\n"
    "• Tab <b>Otonan</b>: masukkan tanggal lahir untuk jadwal otonan.\n\n"
    "Perintah: /start · /help"
)


def call(method, payload=None, timeout=60):
    data = json.dumps(payload or {}).encode()
    req = urllib.request.Request(API + method, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def open_button():
    return {"inline_keyboard": [[{"text": "📅 Buka Kalender", "web_app": {"url": WEBAPP_URL}}]]}


def send(chat_id, text, with_button=True):
    payload = {"chat_id": chat_id, "text": text, "parse_mode": "HTML", "disable_web_page_preview": True}
    if with_button:
        payload["reply_markup"] = open_button()
    call("sendMessage", payload)


def setup():
    # Polling and webhooks can't run together, so remove any webhook first.
    call("deleteWebhook", {"drop_pending_updates": False})
    # Command list shown when users type "/"
    call("setMyCommands", {"commands": [
        {"command": "start", "description": "Buka Kalender Bali 2027"},
        {"command": "help", "description": "Cara memakai kalender"},
    ]})
    # Text shown before a new user presses Start
    call("setMyDescription", {"description":
        "Kalender Bali 2027: wuku, wewaran, purnama & tilem, rerainan, hari libur dan otonan. Tekan Start lalu Buka Kalender."})
    call("setMyShortDescription", {"short_description": "Kalender Bali 2027 – tampilan klasik"})
    # The "Kalender" button next to the message box, for every chat
    call("setChatMenuButton", {"menu_button": {"type": "web_app", "text": "Kalender", "web_app": {"url": WEBAPP_URL}}})
    me = call("getMe")["result"]
    print(f"Bot @{me['username']} is running. Mini App: {WEBAPP_URL}", flush=True)


def handle(update):
    msg = update.get("message")
    if not msg or "chat" not in msg:
        return
    chat_id = msg["chat"]["id"]
    text = (msg.get("text") or "").strip().lower()
    if text.startswith("/help"):
        send(chat_id, HELP)
    else:  # /start and anything else
        send(chat_id, WELCOME)


def main():
    while True:
        try:
            setup()
            break
        except Exception as e:
            print(f"Setup failed ({e}), retrying in 10 s", flush=True)
            time.sleep(10)

    offset = None
    while True:
        try:
            params = {"timeout": 50, "allowed_updates": ["message"]}
            if offset is not None:
                params["offset"] = offset
            res = call("getUpdates", params, timeout=70)
            for upd in res.get("result", []):
                offset = upd["update_id"] + 1
                try:
                    handle(upd)
                except Exception as e:
                    print(f"Could not answer update {upd.get('update_id')}: {e}", flush=True)
        except urllib.error.HTTPError as e:
            body = e.read().decode(errors="ignore")
            print(f"Telegram error {e.code}: {body}", flush=True)
            if e.code == 401:
                print("BOT_TOKEN is wrong. Copy it again from @BotFather.", flush=True)
            time.sleep(15 if e.code == 409 else 5)
        except Exception as e:
            print(f"Connection problem: {e}", flush=True)
            time.sleep(5)


if __name__ == "__main__":
    main()
