"""
Kalender Bali - Telegram bot
- /start, /help: button that opens the Mini App
- /hariini, /besok: today's / tomorrow's wewaran and rerainan
- /pengingat: choose which holy days to be reminded of (also set from the Mini App via a deep link)
- /stop: stop all reminders
- Reminders: 18:00 WITA for the next day and/or 05:30 WITA on the day itself.

Only Python's standard library. Environment variables (Railway -> Variables):
  BOT_TOKEN   - the token from @BotFather
  WEBAPP_URL  - the GitHub Pages link of the calendar, ending in /
  DATA_DIR    - optional, where subscriptions are saved (a Railway volume, e.g. /data)
The calendar data is read from WEBAPP_URL + "data.json", so updating the site updates the bot.
"""
import datetime as dt
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

TOKEN = os.environ.get("BOT_TOKEN", "").strip()
WEBAPP_URL = os.environ.get("WEBAPP_URL", "").strip()
DATA_DIR = os.environ.get("DATA_DIR", "/data" if os.path.isdir("/data") else ".")
WITA = dt.timezone(dt.timedelta(hours=8))
EVENING = (18, 0)   # reminder for tomorrow
MORNING = (5, 30)   # reminder for today

API = f"https://api.telegram.org/bot{TOKEN}/"

# Categories (same letters as the Mini App and build.py)
CATS = {
    "u": ("Rerainan utama", r"^(Hari Raya|Hari Siwaratri|Hari Saraswati|Tawur Kesanga|Ngembak|Sugihan|Penampahan|Penyekeban|Penyajaan|Umanis Galungan|Banyu Pinaruh|Buda Kliwon Pegatwakan)"),
    "p": ("Purnama & Tilem", r"^(Purnama|Tilem)"),
    "k": ("Kajeng Kliwon", r"^Kajeng Kliwon"),
    "t": ("Tumpek", r"^Tumpek"),
    "b": ("Buda, Anggara Kasih, Bhatara Sri", r"^(Buda |Anggara Kasih|Hari Bhatara Sri)"),
    "o": ("Otonan keluarga", None),
}
TIMES = {"s": "Sehari sebelumnya, 18.00", "p": "Pada harinya, 05.30"}
DEFAULT_SUB = {"c": "upk", "t": "sp", "o": []}
HARI = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]  # Python weekday() order
BULAN = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus", "September", "Oktober", "November", "Desember"]

WELCOME = (
    "🙏 <b>Om Swastyastu!</b>\n\n"
    "Selamat datang di <b>Kalender Bali</b>.\n"
    "Wuku, wewaran, purnama &amp; tilem, rerainan, hari baik upacara, otonan keluarga "
    "— dalam tampilan kalender Bali klasik.\n\n"
    "Tekan tombol di bawah untuk membuka kalender.\n"
    "/hariini · /besok · /pengingat\n\n"
    "<i>Welcome! Tap the button below to open the Balinese calendar.</i>"
)
HELP = (
    "📅 <b>Cara memakai</b>\n"
    "• Tekan <b>Buka Kalender</b> atau tombol <b>Kalender</b> di kiri bawah.\n"
    "• <b>Hari ini</b>: rerainan, persiapan dan hitung mundur hari suci.\n"
    "• <b>Cari</b>: saringan hari baik upacara dan pencarian tanggal.\n"
    "• <b>Saya</b>: otonan keluarga, pengingat dan panduan sembahyang.\n\n"
    "Perintah:\n/hariini – info hari ini\n/besok – info besok\n/pengingat – atur pengingat\n/stop – hentikan pengingat"
)

if __name__ == "__main__" and (not TOKEN or not WEBAPP_URL.startswith("https://")):
    print("ERROR: set BOT_TOKEN and WEBAPP_URL (must start with https://) in Railway Variables.", flush=True)
    sys.exit(1)


# ---------------- storage ----------------
def _path(name):
    return os.path.join(DATA_DIR, name)


def load_json(name, default):
    try:
        with open(_path(name), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def save_json(name, obj):
    tmp = _path(name + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False)
    os.replace(tmp, _path(name))


SUBS = {}   # chat_id (str) -> {"c": "upk", "t": "sp", "o": ["19900101", ...]}
SENT = {}   # "s"/"p" -> date string of the last run
DATA = None
DATA_AT = 0.0


# ---------------- calendar data ----------------
def refresh_data(force=False):
    """Fetch data.json from the website every 6 hours; keep a local copy for restarts."""
    global DATA, DATA_AT
    if not force and DATA is not None and time.time() - DATA_AT < 6 * 3600:
        return
    try:
        url = WEBAPP_URL.rstrip("/") + "/data.json?t=" + str(int(time.time()))
        with urllib.request.urlopen(url, timeout=30) as r:
            d = json.loads(r.read().decode())
        d["byDate"] = {x["d"]: x for x in d["days"]}
        DATA, DATA_AT = d, time.time()
        save_json("data-cache.json", {k: v for k, v in d.items() if k != "byDate"})
    except Exception as e:  # keep the old copy if the site can't be reached
        print(f"Could not load data.json ({e})", flush=True)
        if DATA is None:
            d = load_json("data-cache.json", None)
            if d:
                d["byDate"] = {x["d"]: x for x in d["days"]}
                DATA, DATA_AT = d, time.time() - 5 * 3600  # retry in an hour


def guide_for(name):
    for g in DATA.get("guide", []):
        if name.startswith(g[0]):
            return g
    return None


def date_label(day):
    return f"{HARI[day.weekday()]}, {day.day} {BULAN[day.month - 1]} {day.year}"


def pawukon(day):
    """Days since 2026-12-06 (pawukon day 35), mod 210 — same as the calendar."""
    return ((day - dt.date(2026, 12, 6)).days + 35) % 210


def is_otonan(birth, day):
    return day >= birth and (day - birth).days % 210 == 0


def day_info(day, full=True):
    """HTML text describing one day."""
    if DATA is None:
        return "Data kalender belum tersedia. Coba lagi sebentar lagi."
    x = DATA["byDate"].get(day.isoformat())
    if not x:
        return f"{date_label(day)}\nTanggal ini di luar jangkauan data kalender ({DATA['first']} – {DATA['last']})."
    N = DATA["names"]
    kk = x["t"] == 2 and x["p"] == 4
    lines = [f"<b>{date_label(day)}</b>",
             f"{N['sapta'][x['s']]} {N['panca'][x['p']]} · Wuku {N['wuku'][x['wuku']]} · {N['tri'][x['t']]}",
             f"Sasih {x['sas']} · {x['pg']} {x['tt']} · Saka {x['saka']}"]
    if x["pur"]:
        lines.append("🌕 Purnama")
    if x["til"]:
        lines.append("🌑 Tilem")
    if x["rr"]:
        lines.append("")
        for r in x["rr"]:
            g = guide_for(r)
            lines.append(f"🌺 <b>{esc(r)}</b>")
            if g and full:
                lines.append(esc(g[1]))
                if g[2]:
                    lines.append(f"<i>Persiapan:</i> {esc(g[2])}")
    for k in ("hol", "cuti"):
        if x.get(k):
            lines.append(f"🇮🇩 {esc(x[k])}")
    if not x["rr"] and not kk:
        lines.append("\nTidak ada rerainan khusus.")
    if full:
        ing = N["ingkel"][x["wuku"] % 6]
        lines.append(f"\nIngkel {ing} · Urip {x['u'][0] + x['u'][1]} · Lintang {N['lintang'][x['l']]}")
    return "\n".join(lines)


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


# ---------------- Telegram API ----------------
def call(method, payload=None, timeout=60):
    data = json.dumps(payload or {}).encode()
    req = urllib.request.Request(API + method, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def open_button(text="📅 Buka Kalender", path=""):
    return {"inline_keyboard": [[{"text": text, "web_app": {"url": WEBAPP_URL + path}}]]}


def send(chat_id, text, markup="open"):
    payload = {"chat_id": chat_id, "text": text, "parse_mode": "HTML", "disable_web_page_preview": True}
    if markup == "open":
        payload["reply_markup"] = open_button()
    elif markup:
        payload["reply_markup"] = markup
    return call("sendMessage", payload)


# ---------------- reminders settings ----------------
def parse_payload(p):
    """'r_upko_sp_19900101_19951224' from the Mini App -> subscription dict, or None."""
    m = re.fullmatch(r"r_([upktbo]*|-)_([sp]*|-)((?:_\d{8}){0,4})", p or "")
    if not m:
        return None
    births = []
    for b in m.group(3).split("_")[1:]:
        try:
            births.append(dt.date(int(b[:4]), int(b[4:6]), int(b[6:])).strftime("%Y%m%d"))
        except ValueError:
            pass
    c = "".join(k for k in CATS if k in m.group(1))
    t = "".join(k for k in TIMES if k in m.group(2))
    return {"c": c, "t": t, "o": births}


def settings_text(sub):
    if not sub["c"] or not sub["t"]:
        return "🔕 Pengingat <b>nonaktif</b>. Pilih kategori dan waktu di bawah untuk mengaktifkan."
    cats = ", ".join(CATS[k][0] for k in sub["c"])
    times = " dan ".join(TIMES[k] for k in sub["t"])
    s = f"🔔 Pengingat <b>aktif</b>\n<b>Untuk:</b> {cats}\n<b>Waktu (WITA):</b> {times}"
    if "o" in sub["c"]:
        if sub["o"]:
            s += "\n<b>Tanggal lahir:</b> " + ", ".join(f"{b[6:]}-{b[4:6]}-{b[:4]}" for b in sub["o"])
        else:
            s += "\n<i>Belum ada tanggal lahir. Tambahkan keluarga di tab Saya pada aplikasi, lalu tekan 'Aktifkan pengingat di bot'.</i>"
    return s


def settings_markup(sub):
    rows = []
    for k, (name, _) in CATS.items():
        rows.append([{"text": ("✅ " if k in sub["c"] else "⬜ ") + name, "callback_data": "c" + k}])
    for k, name in TIMES.items():
        rows.append([{"text": ("✅ " if k in sub["t"] else "⬜ ") + name, "callback_data": "t" + k}])
    rows.append([{"text": "📅 Atur keluarga di aplikasi", "web_app": {"url": WEBAPP_URL + "?tab=saya"}}])
    return {"inline_keyboard": rows}


def get_sub(chat_id):
    return SUBS.get(str(chat_id)) or dict(DEFAULT_SUB, c="", t="", o=[])


def set_sub(chat_id, sub):
    SUBS[str(chat_id)] = sub  # kept even when switched off, so toggling one by one works
    save_json("subs.json", SUBS)


# ---------------- handlers ----------------
def handle_message(msg):
    chat_id = msg["chat"]["id"]
    text = (msg.get("text") or "").strip()
    cmd, _, arg = text.partition(" ")
    cmd = cmd.lower().split("@")[0]
    today = dt.datetime.now(WITA).date()
    if cmd == "/start" and arg.startswith("r_"):
        sub = parse_payload(arg)
        if sub is None:
            send(chat_id, "Maaf, pengaturan tidak terbaca. Coba lagi dari aplikasi atau gunakan /pengingat.")
            return
        set_sub(chat_id, sub)
        send(chat_id, settings_text(sub) + "\n\nUbah dengan /pengingat · hentikan dengan /stop", settings_markup(sub))
    elif cmd == "/help":
        send(chat_id, HELP)
    elif cmd in ("/hariini", "/today"):
        refresh_data()
        send(chat_id, day_info(today))
    elif cmd in ("/besok", "/tomorrow"):
        refresh_data()
        send(chat_id, day_info(today + dt.timedelta(1)))
    elif cmd in ("/pengingat", "/ingat", "/reminder"):
        sub = SUBS.get(str(chat_id)) or dict(DEFAULT_SUB)
        if str(chat_id) not in SUBS:
            set_sub(chat_id, sub)  # first time: switch on the defaults, user can untick
        send(chat_id, settings_text(sub) + "\n\nKetuk untuk mengubah:", settings_markup(sub))
    elif cmd == "/stop":
        set_sub(chat_id, dict(get_sub(chat_id), c="", t=""))
        send(chat_id, "🔕 Semua pengingat dihentikan. Aktifkan lagi kapan saja dengan /pengingat.")
    else:  # /start and anything else
        send(chat_id, WELCOME)


def handle_callback(cq):
    data = cq.get("data", "")
    msg = cq.get("message") or {}
    chat_id = (msg.get("chat") or {}).get("id")
    if not chat_id or len(data) != 2 or data[0] not in "ct":
        call("answerCallbackQuery", {"callback_query_id": cq["id"]})
        return
    sub = dict(get_sub(chat_id))
    field, k = data[0], data[1]
    valid = CATS if field == "c" else TIMES
    if k in valid:
        cur = sub[field]
        cur = cur.replace(k, "") if k in cur else cur + k
        sub[field] = "".join(x for x in valid if x in cur)
    set_sub(chat_id, sub)
    call("answerCallbackQuery", {"callback_query_id": cq["id"], "text": "Tersimpan"})
    try:
        call("editMessageText", {"chat_id": chat_id, "message_id": msg["message_id"], "parse_mode": "HTML",
                                 "text": settings_text(sub) + "\n\nKetuk untuk mengubah:",
                                 "reply_markup": settings_markup(sub)})
    except urllib.error.HTTPError:
        pass  # "message is not modified"


# ---------------- scheduler ----------------
def items_for(sub, day):
    """Lines to send to one subscriber for one day."""
    x = DATA["byDate"].get(day.isoformat()) if DATA else None
    out = []
    if x:
        for r in x["rr"]:
            if any(CATS[k][1] and re.search(CATS[k][1], r) for k in sub["c"]):
                g = guide_for(r)
                line = f"🌺 <b>{esc(r)}</b>"
                if g and g[2]:
                    line += f"\n<i>Persiapan:</i> {esc(g[2])}"
                out.append(line)
    if "o" in sub["c"]:
        for b in sub["o"]:
            birth = dt.date(int(b[:4]), int(b[4:6]), int(b[6:]))
            if is_otonan(birth, day):
                out.append(f"🎂 <b>Otonan</b> untuk yang lahir {birth.day} {BULAN[birth.month - 1]} {birth.year}")
    return out


def run_reminders(now):
    """Called often; sends each reminder batch once per day inside its time window."""
    today = now.date()
    jobs = []
    if (now.hour, now.minute) >= EVENING and now.hour < 22:
        jobs.append(("s", today + dt.timedelta(1), "Besok"))
    if (now.hour, now.minute) >= MORNING and now.hour < 10:
        jobs.append(("p", today, "Hari ini"))
    for key, day, word in jobs:
        if SENT.get(key) == today.isoformat():
            continue
        refresh_data()
        if DATA is None:
            return
        SENT[key] = today.isoformat()
        save_json("sent.json", SENT)  # mark first: never send twice, even after a crash
        N = DATA["names"]
        x = DATA["byDate"].get(day.isoformat())
        head = f"🙏 <b>{word}, {date_label(day)}</b>"
        if x:
            head += f"\n{N['sapta'][x['s']]} {N['panca'][x['p']]} · Wuku {N['wuku'][x['wuku']]} · Sasih {x['sas']}"
        sent = 0
        for chat_id, sub in list(SUBS.items()):
            if key not in sub["t"] or not sub["c"]:
                continue
            lines = items_for(sub, day)
            if not lines:
                continue
            try:
                send(int(chat_id), head + "\n\n" + "\n\n".join(lines))
                sent += 1
            except urllib.error.HTTPError as e:
                if e.code == 403:  # user blocked the bot
                    SUBS.pop(chat_id, None)
                    save_json("subs.json", SUBS)
                else:
                    print(f"Reminder to {chat_id} failed: {e.code}", flush=True)
            except Exception as e:
                print(f"Reminder to {chat_id} failed: {e}", flush=True)
            time.sleep(0.05)  # stay far below Telegram's rate limit
        print(f"Reminders '{key}' for {day}: {sent} sent", flush=True)


# ---------------- main ----------------
def setup():
    call("deleteWebhook", {"drop_pending_updates": False})
    call("setMyCommands", {"commands": [
        {"command": "start", "description": "Buka Kalender Bali"},
        {"command": "hariini", "description": "Wewaran dan rerainan hari ini"},
        {"command": "besok", "description": "Wewaran dan rerainan besok"},
        {"command": "pengingat", "description": "Atur pengingat hari suci"},
        {"command": "stop", "description": "Hentikan pengingat"},
        {"command": "help", "description": "Cara memakai"},
    ]})
    call("setMyDescription", {"description":
        "Kalender Bali: wuku, wewaran, purnama & tilem, rerainan, hari baik upacara, otonan keluarga dan pengingat hari suci. Tekan Start lalu Buka Kalender."})
    call("setMyShortDescription", {"short_description": "Kalender Bali klasik + pengingat rerainan"})
    call("setChatMenuButton", {"menu_button": {"type": "web_app", "text": "Kalender", "web_app": {"url": WEBAPP_URL}}})
    me = call("getMe")["result"]
    active = sum(1 for v in SUBS.values() if v["c"] and v["t"])
    print(f"Bot @{me['username']} is running. Mini App: {WEBAPP_URL} · data dir: {DATA_DIR} · {active} active subscribers", flush=True)


def main():
    global SUBS, SENT
    os.makedirs(DATA_DIR, exist_ok=True)
    SUBS = load_json("subs.json", {})
    SENT = load_json("sent.json", {})
    refresh_data(force=True)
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
            run_reminders(dt.datetime.now(WITA))
        except Exception as e:
            print(f"Reminder run failed: {e}", flush=True)
        try:
            params = {"timeout": 25, "allowed_updates": ["message", "callback_query"]}
            if offset is not None:
                params["offset"] = offset
            res = call("getUpdates", params, timeout=45)
            for upd in res.get("result", []):
                offset = upd["update_id"] + 1
                try:
                    if "callback_query" in upd:
                        handle_callback(upd["callback_query"])
                    elif "message" in upd and "chat" in upd["message"]:
                        handle_message(upd["message"])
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
