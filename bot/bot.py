"""
Kalender Bali - Telegram bot
- /start, /help: button that opens the Mini App
- /hariini, /besok: today's / tomorrow's wewaran and rerainan
- /pengingat (/reminders): choose which holy days to be reminded of (also set from the Mini App via a deep link)
- /bahasa (/language): Indonesian, English, Russian or German (first guessed from the Telegram app language)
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
CAT_RE = {
    "u": r"^(Hari Raya|Hari Siwaratri|Hari Saraswati|Tawur Kesanga|Ngembak|Sugihan|Penampahan|Penyekeban|Penyajaan|Umanis Galungan|Banyu Pinaruh|Buda Kliwon Pegatwakan)",
    "p": r"^(Purnama|Tilem)",
    "k": r"^Kajeng Kliwon",
    "t": r"^Tumpek",
    "b": r"^(Buda |Anggara Kasih|Hari Bhatara Sri)",
    "o": None,
}
CATS = "upktbo"
TIMES = "sp"
DEFAULT_SUB = {"c": "upk", "t": "sp", "o": []}
LANGS = ("id", "en", "ru", "de")

# ---------------- texts in 4 languages ----------------
# Balinese terms (wuku, wewaran, sasih, names of holy days) stay as they are used in Bali.
TX = {
 "id": {
  "days": ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"],
  "months": ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus", "September", "Oktober", "November", "Desember"],
  "open": "📅 Buka Kalender",
  "welcome": "🙏 <b>Om Swastyastu!</b>\n\nSelamat datang di <b>Kalender Bali</b>.\nWuku, wewaran, purnama &amp; tilem, rerainan, hari baik upacara, otonan keluarga — dalam tampilan kalender Bali klasik. Ketuk sebuah tanggal untuk membaca arti dan latar belakang hari sucinya.\n\nTekan tombol di bawah untuk membuka kalender.\n/hariini · /besok · /pengingat · /bahasa",
  "help": "📅 <b>Cara memakai</b>\n• Tekan <b>Buka Kalender</b> atau tombol <b>Kalender</b> di kiri bawah.\n• <b>Hari ini</b>: rerainan, persiapan dan hitung mundur hari suci.\n• <b>Kalender</b>: ketuk tanggal untuk arti, untuk siapa dan latar belakangnya.\n• <b>Cari</b>: saringan hari baik upacara dan pencarian tanggal.\n• <b>Rerainan → Pelajari</b>: penjelasan semua hari suci.\n• <b>Saya</b>: otonan keluarga, pengingat, bahasa dan panduan sembahyang.\n\nPerintah:\n/hariini – info hari ini\n/besok – info besok\n/pengingat – atur pengingat\n/bahasa – ganti bahasa\n/stop – hentikan pengingat",
  "no_data": "Data kalender belum tersedia. Coba lagi sebentar lagi.",
  "out": "Tanggal ini di luar jangkauan data kalender ({0} – {1}).",
  "no_rr": "Tidak ada rerainan khusus.",
  "who": "Untuk siapa", "prep": "Persiapan", "more": "Latar belakang lengkap ada di aplikasi.",
  "cats": {"u": "Rerainan utama", "p": "Purnama & Tilem", "k": "Kajeng Kliwon", "t": "Tumpek", "b": "Buda, Anggara Kasih, Bhatara Sri", "o": "Otonan keluarga"},
  "times": {"s": "Sehari sebelumnya, 18.00", "p": "Pada harinya, 05.30"},
  "and": " dan ",
  "off": "🔕 Pengingat <b>nonaktif</b>. Pilih kategori dan waktu di bawah untuk mengaktifkan.",
  "on": "🔔 Pengingat <b>aktif</b>", "for": "Untuk", "when": "Waktu (WITA)", "births": "Tanggal lahir",
  "no_births": "Belum ada tanggal lahir. Tambahkan keluarga di tab Saya pada aplikasi, lalu tekan 'Aktifkan pengingat di bot'.",
  "family_btn": "📅 Atur keluarga di aplikasi",
  "tap": "Ketuk untuk mengubah:", "after_set": "Ubah dengan /pengingat · hentikan dengan /stop",
  "bad": "Maaf, pengaturan tidak terbaca. Coba lagi dari aplikasi atau gunakan /pengingat.",
  "stopped": "🔕 Semua pengingat dihentikan. Aktifkan lagi kapan saja dengan /pengingat.",
  "saved": "Tersimpan", "tomorrow": "Besok", "today": "Hari ini",
  "oton": "🎂 <b>Otonan</b> untuk yang lahir {0}",
  "lang_q": "🌐 Pilih bahasa:", "lang_ok": "✅ Bahasa: Bahasa Indonesia",
  "cmds": ["Buka Kalender Bali", "Wewaran dan rerainan hari ini", "Wewaran dan rerainan besok", "Atur pengingat hari suci", "Ganti bahasa", "Hentikan pengingat", "Cara memakai"],
  "desc": "Kalender Bali: wuku, wewaran, purnama & tilem, rerainan beserta arti dan latar belakangnya, hari baik upacara, otonan keluarga dan pengingat hari suci. Tekan Start lalu Buka Kalender.",
  "short": "Kalender Bali klasik + pengingat rerainan",
 },
 "en": {
  "days": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
  "months": ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"],
  "open": "📅 Open calendar",
  "welcome": "🙏 <b>Om Swastyastu!</b>\n\nWelcome to the <b>Balinese Calendar</b>.\nWuku, wewaran, full and new moon, Balinese Hindu holy days, good days for ceremonies and family otonan — in the classic Balinese calendar layout. Tap a date to read what a holy day means, who it is for and its background.\n\nTap the button below to open the calendar.\n/today · /tomorrow · /reminders · /language",
  "help": "📅 <b>How to use</b>\n• Tap <b>Open calendar</b> or the <b>Kalender</b> button at the bottom left.\n• <b>Today</b>: holy days, what to prepare and countdowns.\n• <b>Calendar</b>: tap a date for its meaning, who it is for and the background.\n• <b>Search</b>: good days for ceremonies and date search.\n• <b>Holy days → Learn</b>: explanations of all holy days.\n• <b>Me</b>: family otonan, reminders, language and prayer guide.\n\nCommands:\n/today – today\n/tomorrow – tomorrow\n/reminders – set reminders\n/language – change language\n/stop – stop reminders",
  "no_data": "The calendar data is not available yet. Please try again shortly.",
  "out": "This date is outside the calendar data ({0} – {1}).",
  "no_rr": "No special holy day.",
  "who": "For whom", "prep": "What to do", "more": "The full background is in the app.",
  "cats": {"u": "Main holy days", "p": "Full & new moon", "k": "Kajeng Kliwon", "t": "Tumpek", "b": "Buda, Anggara Kasih, Bhatara Sri", "o": "Family otonan"},
  "times": {"s": "The day before, 18:00", "p": "On the day, 05:30"},
  "and": " and ",
  "off": "🔕 Reminders are <b>off</b>. Choose categories and times below to switch them on.",
  "on": "🔔 Reminders are <b>on</b>", "for": "For", "when": "Time (Bali, WITA)", "births": "Birth dates",
  "no_births": "No birth dates yet. Add your family in the Me tab of the app, then tap 'Turn on reminders in the bot'.",
  "family_btn": "📅 Family in the app",
  "tap": "Tap to change:", "after_set": "Change with /reminders · stop with /stop",
  "bad": "Sorry, these settings could not be read. Try again from the app or use /reminders.",
  "stopped": "🔕 All reminders stopped. Switch them on again any time with /reminders.",
  "saved": "Saved", "tomorrow": "Tomorrow", "today": "Today",
  "oton": "🎂 <b>Otonan</b> for the person born {0}",
  "lang_q": "🌐 Choose a language:", "lang_ok": "✅ Language: English",
  "cmds": ["Open the Balinese calendar", "Today's wewaran and holy days", "Tomorrow's wewaran and holy days", "Holy day reminders", "Change language", "Stop reminders", "How to use"],
  "desc": "Balinese calendar: wuku, wewaran, full and new moon, Balinese Hindu holy days with their meaning and background, good days for ceremonies, family otonan and reminders. Tap Start, then Open calendar.",
  "short": "Classic Balinese calendar + holy day reminders",
 },
 "ru": {
  "days": ["понедельник", "вторник", "среда", "четверг", "пятница", "суббота", "воскресенье"],
  "months": ["января", "февраля", "марта", "апреля", "мая", "июня", "июля", "августа", "сентября", "октября", "ноября", "декабря"],
  "open": "📅 Открыть календарь",
  "welcome": "🙏 <b>Om Swastyastu!</b>\n\nДобро пожаловать в <b>балийский календарь</b>.\nВуку, вевараны, полнолуние и новолуние, праздники балийского индуизма, благоприятные дни для церемоний и отонан семьи — в классическом виде балийского календаря. Нажмите на дату, чтобы узнать, что это за праздник, для кого он и какова его история.\n\nНажмите кнопку ниже, чтобы открыть календарь.\n/today · /tomorrow · /reminders · /language",
  "help": "📅 <b>Как пользоваться</b>\n• Нажмите <b>Открыть календарь</b> или кнопку <b>Kalender</b> слева внизу.\n• <b>Сегодня</b>: праздники, подготовка и обратный отсчёт.\n• <b>Календарь</b>: нажмите на дату — значение, для кого и история.\n• <b>Поиск</b>: благоприятные дни для церемоний и поиск дат.\n• <b>Праздники → Узнать</b>: объяснения всех праздников.\n• <b>Профиль</b>: отонан семьи, напоминания, язык и молитвы.\n\nКоманды:\n/today – сегодня\n/tomorrow – завтра\n/reminders – напоминания\n/language – язык\n/stop – остановить напоминания",
  "no_data": "Данные календаря пока недоступны. Попробуйте чуть позже.",
  "out": "Эта дата вне диапазона календаря ({0} – {1}).",
  "no_rr": "Особых праздников нет.",
  "who": "Для кого", "prep": "Что делают", "more": "Полная история праздника — в приложении.",
  "cats": {"u": "Главные праздники", "p": "Полнолуние и новолуние", "k": "Каджен Кливон", "t": "Тумпек", "b": "Буда, Ангара Касих, Бхатара Шри", "o": "Отонан семьи"},
  "times": {"s": "Накануне, 18:00", "p": "В сам день, 05:30"},
  "and": " и ",
  "off": "🔕 Напоминания <b>выключены</b>. Выберите категории и время ниже, чтобы включить.",
  "on": "🔔 Напоминания <b>включены</b>", "for": "Для", "when": "Время (Бали, WITA)", "births": "Даты рождения",
  "no_births": "Дат рождения пока нет. Добавьте семью во вкладке «Профиль» в приложении и нажмите «Включить напоминания в боте».",
  "family_btn": "📅 Семья в приложении",
  "tap": "Нажмите, чтобы изменить:", "after_set": "Изменить: /reminders · остановить: /stop",
  "bad": "Не удалось прочитать настройки. Попробуйте снова из приложения или через /reminders.",
  "stopped": "🔕 Все напоминания остановлены. Включить снова: /reminders.",
  "saved": "Сохранено", "tomorrow": "Завтра", "today": "Сегодня",
  "oton": "🎂 <b>Отонан</b> для родившегося {0}",
  "lang_q": "🌐 Выберите язык:", "lang_ok": "✅ Язык: русский",
  "cmds": ["Открыть балийский календарь", "Вевараны и праздники сегодня", "Вевараны и праздники завтра", "Напоминания о праздниках", "Сменить язык", "Остановить напоминания", "Как пользоваться"],
  "desc": "Балийский календарь: вуку, вевараны, полнолуние и новолуние, праздники балийского индуизма с объяснением и историей, благоприятные дни для церемоний, отонан семьи и напоминания. Нажмите «Старт», затем «Открыть календарь».",
  "short": "Классический балийский календарь + напоминания о праздниках",
 },
 "de": {
  "days": ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"],
  "months": ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November", "Dezember"],
  "open": "📅 Kalender öffnen",
  "welcome": "🙏 <b>Om Swastyastu!</b>\n\nWillkommen beim <b>balinesischen Kalender</b>.\nWuku, Wewaran, Voll- und Neumond, Feiertage des balinesischen Hinduismus, gute Tage für Zeremonien und Otonan der Familie — im klassischen balinesischen Kalenderlayout. Tippe auf ein Datum, um zu lesen, was ein Feiertag bedeutet, für wen er ist und woher er kommt.\n\nTippe unten, um den Kalender zu öffnen.\n/today · /tomorrow · /reminders · /language",
  "help": "📅 <b>So funktioniert es</b>\n• Tippe auf <b>Kalender öffnen</b> oder unten links auf <b>Kalender</b>.\n• <b>Heute</b>: Feiertage, Vorbereitung und Countdown.\n• <b>Kalender</b>: Tippe auf ein Datum für Bedeutung, für wen und Hintergrund.\n• <b>Suche</b>: gute Tage für Zeremonien und Datumssuche.\n• <b>Feiertage → Lernen</b>: Erklärungen zu allen Feiertagen.\n• <b>Profil</b>: Otonan der Familie, Erinnerungen, Sprache und Gebete.\n\nBefehle:\n/today – heute\n/tomorrow – morgen\n/reminders – Erinnerungen\n/language – Sprache\n/stop – Erinnerungen stoppen",
  "no_data": "Die Kalenderdaten sind noch nicht verfügbar. Bitte gleich noch einmal versuchen.",
  "out": "Dieses Datum liegt außerhalb der Kalenderdaten ({0} – {1}).",
  "no_rr": "Kein besonderer Feiertag.",
  "who": "Für wen", "prep": "Was man tut", "more": "Den ganzen Hintergrund findest du in der App.",
  "cats": {"u": "Hauptfeiertage", "p": "Voll- & Neumond", "k": "Kajeng Kliwon", "t": "Tumpek", "b": "Buda, Anggara Kasih, Bhatara Sri", "o": "Otonan der Familie"},
  "times": {"s": "Am Vortag, 18:00", "p": "Am Tag selbst, 05:30"},
  "and": " und ",
  "off": "🔕 Erinnerungen sind <b>aus</b>. Wähle unten Kategorien und Zeiten, um sie einzuschalten.",
  "on": "🔔 Erinnerungen sind <b>an</b>", "for": "Für", "when": "Zeit (Bali, WITA)", "births": "Geburtsdaten",
  "no_births": "Noch keine Geburtsdaten. Füge deine Familie im Tab Profil der App hinzu und tippe auf 'Erinnerungen im Bot aktivieren'.",
  "family_btn": "📅 Familie in der App",
  "tap": "Zum Ändern tippen:", "after_set": "Ändern mit /reminders · stoppen mit /stop",
  "bad": "Die Einstellungen konnten nicht gelesen werden. Versuche es erneut aus der App oder mit /reminders.",
  "stopped": "🔕 Alle Erinnerungen gestoppt. Jederzeit wieder einschalten mit /reminders.",
  "saved": "Gespeichert", "tomorrow": "Morgen", "today": "Heute",
  "oton": "🎂 <b>Otonan</b> für die Person, geboren am {0}",
  "lang_q": "🌐 Sprache wählen:", "lang_ok": "✅ Sprache: Deutsch",
  "cmds": ["Balinesischen Kalender öffnen", "Wewaran und Feiertage heute", "Wewaran und Feiertage morgen", "Erinnerungen an Feiertage", "Sprache ändern", "Erinnerungen stoppen", "So funktioniert es"],
  "desc": "Balinesischer Kalender: Wuku, Wewaran, Voll- und Neumond, Feiertage des balinesischen Hinduismus mit Bedeutung und Hintergrund, gute Tage für Zeremonien, Otonan der Familie und Erinnerungen. Tippe auf Start, dann auf Kalender öffnen.",
  "short": "Klassischer balinesischer Kalender + Erinnerungen",
 },
}
LANG_NAMES = {"id": "🇮🇩 Bahasa Indonesia", "en": "🇬🇧 English", "ru": "🇷🇺 Русский", "de": "🇩🇪 Deutsch"}
# command names: Indonesian and English both work in every language
CMD_NAMES = ["start", "hariini", "besok", "pengingat", "bahasa", "stop", "help"]
CMD_NAMES_EN = ["start", "today", "tomorrow", "reminders", "language", "stop", "help"]


def tx(lang, key, *args):
    s = TX.get(lang, TX["id"]).get(key) or TX["id"][key]
    for i, a in enumerate(args):
        s = s.replace("{%d}" % i, str(a))
    return s


def lang_from_code(code):
    c = (code or "").lower()[:2]
    return "id" if c in ("id", "ms") else "ru" if c in ("ru", "uk", "be") else "de" if c == "de" else "en"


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
USERS = {}  # chat_id (str) -> {"l": "en", "x": 1}; x = language chosen by the user (not guessed)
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
        if isinstance(g, dict) and name.startswith(g["k"]):
            return g
    return None


def gtext(g, field, lang):
    """One field of a guide entry (m = what, w = for whom, b = background, p = what to do)."""
    return (g.get(lang) or {}).get(field) or g["id"].get(field, "")


def date_label(day, lang="id", weekday=True):
    t = TX.get(lang, TX["id"])
    if lang == "de":
        s = f"{day.day}. {t['months'][day.month - 1]} {day.year}"
    else:
        s = f"{day.day} {t['months'][day.month - 1]} {day.year}"
    return f"{t['days'][day.weekday()]}, {s}" if weekday else s


def user_lang(chat_id):
    return (USERS.get(str(chat_id)) or {}).get("l", "id")


def set_lang(chat_id, lang, chosen):
    """Remember the language; a guess from Telegram never overrides the user's own choice."""
    u = USERS.get(str(chat_id)) or {}
    if lang not in LANGS or (u.get("x") and not chosen) or (u.get("l") == lang and (u.get("x") or not chosen)):
        return
    USERS[str(chat_id)] = {"l": lang, "x": 1 if chosen else u.get("x", 0)}
    save_json("users.json", USERS)


def pawukon(day):
    """Days since 2026-12-06 (pawukon day 35), mod 210 — same as the calendar."""
    return ((day - dt.date(2026, 12, 6)).days + 35) % 210


def is_otonan(birth, day):
    return day >= birth and (day - birth).days % 210 == 0


def day_info(day, lang="id", full=True):
    """HTML text describing one day."""
    if DATA is None:
        return tx(lang, "no_data")
    x = DATA["byDate"].get(day.isoformat())
    if not x:
        return f"{date_label(day, lang)}\n" + tx(lang, "out", DATA["first"], DATA["last"])
    N = DATA["names"]
    kk = x["t"] == 2 and x["p"] == 4
    lines = [f"<b>{date_label(day, lang)}</b>",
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
                lines.append(esc(gtext(g, "m", lang)))
                if gtext(g, "w", lang):
                    lines.append(f"<i>{tx(lang, 'who')}:</i> {esc(gtext(g, 'w', lang))}")
                if gtext(g, "p", lang):
                    lines.append(f"<i>{tx(lang, 'prep')}:</i> {esc(gtext(g, 'p', lang))}")
    for k in ("hol", "cuti"):
        if x.get(k):
            lines.append(f"🇮🇩 {esc(x[k])}")
    if not x["rr"] and not kk:
        lines.append("\n" + tx(lang, "no_rr"))
    elif full and any(guide_for(r) for r in x["rr"]):
        lines.append("\n<i>" + tx(lang, "more") + "</i>")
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


def open_button(lang="id", path=""):
    return {"inline_keyboard": [[{"text": tx(lang, "open"), "web_app": {"url": WEBAPP_URL + path}}]]}


def send(chat_id, text, markup="open"):
    payload = {"chat_id": chat_id, "text": text, "parse_mode": "HTML", "disable_web_page_preview": True}
    if markup == "open":
        payload["reply_markup"] = open_button(user_lang(chat_id))
    elif markup:
        payload["reply_markup"] = markup
    return call("sendMessage", payload)


# ---------------- reminders settings ----------------
def parse_payload(p):
    """'r_upko_sp_en_19900101_19951224' from the Mini App -> (subscription dict, language or None), or None.
    The language part is optional (older links have none)."""
    m = re.fullmatch(r"r_([upktbo]*|-)_([sp]*|-)(?:_(id|en|ru|de))?((?:_\d{8}){0,4})", p or "")
    if not m:
        return None
    births = []
    for b in m.group(4).split("_")[1:]:
        try:
            births.append(dt.date(int(b[:4]), int(b[4:6]), int(b[6:])).strftime("%Y%m%d"))
        except ValueError:
            pass
    c = "".join(k for k in CATS if k in m.group(1))
    t = "".join(k for k in TIMES if k in m.group(2))
    return {"c": c, "t": t, "o": births}, m.group(3)


def settings_text(sub, lang="id"):
    t = TX.get(lang, TX["id"])
    if not sub["c"] or not sub["t"]:
        return t["off"]
    cats = ", ".join(t["cats"][k] for k in sub["c"])
    times = t["and"].join(t["times"][k] for k in sub["t"])
    s = f"{t['on']}\n<b>{t['for']}:</b> {esc(cats)}\n<b>{t['when']}:</b> {times}"
    if "o" in sub["c"]:
        if sub["o"]:
            s += f"\n<b>{t['births']}:</b> " + ", ".join(f"{b[6:]}-{b[4:6]}-{b[:4]}" for b in sub["o"])
        else:
            s += f"\n<i>{t['no_births']}</i>"
    return s


def settings_markup(sub, lang="id"):
    t = TX.get(lang, TX["id"])
    rows = []
    for k in CATS:
        rows.append([{"text": ("✅ " if k in sub["c"] else "⬜ ") + t["cats"][k], "callback_data": "c" + k}])
    for k in TIMES:
        rows.append([{"text": ("✅ " if k in sub["t"] else "⬜ ") + t["times"][k], "callback_data": "t" + k}])
    rows.append([{"text": t["family_btn"], "web_app": {"url": WEBAPP_URL + "?tab=saya"}}])
    return {"inline_keyboard": rows}


def lang_markup(cur):
    return {"inline_keyboard": [[{"text": ("✅ " if k == cur else "") + LANG_NAMES[k], "callback_data": "l" + k}] for k in LANGS]}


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
    code = (msg.get("from") or {}).get("language_code")
    if code:
        set_lang(chat_id, lang_from_code(code), False)
    if cmd == "/start" and arg.startswith("r_"):
        res = parse_payload(arg)
        if res is None:
            send(chat_id, tx(user_lang(chat_id), "bad"))
            return
        sub, lang = res
        if lang:
            set_lang(chat_id, lang, True)  # the language chosen in the Mini App
        lang = user_lang(chat_id)
        set_sub(chat_id, sub)
        send(chat_id, settings_text(sub, lang) + "\n\n" + tx(lang, "after_set"), settings_markup(sub, lang))
        return
    lang = user_lang(chat_id)
    if cmd == "/help":
        send(chat_id, tx(lang, "help"))
    elif cmd in ("/hariini", "/today"):
        refresh_data()
        send(chat_id, day_info(today, lang))
    elif cmd in ("/besok", "/tomorrow"):
        refresh_data()
        send(chat_id, day_info(today + dt.timedelta(1), lang))
    elif cmd in ("/pengingat", "/ingat", "/reminder", "/reminders"):
        sub = SUBS.get(str(chat_id)) or dict(DEFAULT_SUB)
        if str(chat_id) not in SUBS:
            set_sub(chat_id, sub)  # first time: switch on the defaults, user can untick
        send(chat_id, settings_text(sub, lang) + "\n\n" + tx(lang, "tap"), settings_markup(sub, lang))
    elif cmd in ("/bahasa", "/language", "/lang", "/sprache", "/язык"):
        send(chat_id, tx(lang, "lang_q"), lang_markup(lang))
    elif cmd == "/stop":
        set_sub(chat_id, dict(get_sub(chat_id), c="", t=""))
        send(chat_id, tx(lang, "stopped"))
    else:  # /start and anything else
        send(chat_id, tx(lang, "welcome"))


def handle_callback(cq):
    data = cq.get("data", "")
    msg = cq.get("message") or {}
    chat_id = (msg.get("chat") or {}).get("id")
    if chat_id and data[:1] == "l" and data[1:] in LANGS:
        set_lang(chat_id, data[1:], True)
        lang = data[1:]
        call("answerCallbackQuery", {"callback_query_id": cq["id"], "text": tx(lang, "saved")})
        try:
            call("editMessageText", {"chat_id": chat_id, "message_id": msg["message_id"], "parse_mode": "HTML",
                                     "text": tx(lang, "lang_ok"), "reply_markup": lang_markup(lang)})
        except urllib.error.HTTPError:
            pass
        send(chat_id, tx(lang, "welcome"))
        return
    if not chat_id or len(data) != 2 or data[0] not in "ct":
        call("answerCallbackQuery", {"callback_query_id": cq["id"]})
        return
    lang = user_lang(chat_id)
    sub = dict(get_sub(chat_id))
    field, k = data[0], data[1]
    valid = CATS if field == "c" else TIMES  # strings: "upktbo" / "sp"
    if k in valid:
        cur = sub[field]
        cur = cur.replace(k, "") if k in cur else cur + k
        sub[field] = "".join(x for x in valid if x in cur)
    set_sub(chat_id, sub)
    call("answerCallbackQuery", {"callback_query_id": cq["id"], "text": tx(lang, "saved")})
    try:
        call("editMessageText", {"chat_id": chat_id, "message_id": msg["message_id"], "parse_mode": "HTML",
                                 "text": settings_text(sub, lang) + "\n\n" + tx(lang, "tap"),
                                 "reply_markup": settings_markup(sub, lang)})
    except urllib.error.HTTPError:
        pass  # "message is not modified"


# ---------------- scheduler ----------------
def items_for(sub, day, lang="id"):
    """Lines to send to one subscriber for one day."""
    x = DATA["byDate"].get(day.isoformat()) if DATA else None
    out = []
    if x:
        for r in x["rr"]:
            if any(CAT_RE.get(k) and re.search(CAT_RE[k], r) for k in sub["c"]):
                g = guide_for(r)
                line = f"🌺 <b>{esc(r)}</b>"
                if g:
                    line += f"\n{esc(gtext(g, 'm', lang))}"
                    if gtext(g, "p", lang):
                        line += f"\n<i>{tx(lang, 'prep')}:</i> {esc(gtext(g, 'p', lang))}"
                out.append(line)
    if "o" in sub["c"]:
        for b in sub["o"]:
            birth = dt.date(int(b[:4]), int(b[4:6]), int(b[6:]))
            if is_otonan(birth, day):
                out.append(tx(lang, "oton", date_label(birth, lang, weekday=False)))
    return out


def run_reminders(now):
    """Called often; sends each reminder batch once per day inside its time window."""
    today = now.date()
    jobs = []
    if (now.hour, now.minute) >= EVENING and now.hour < 22:
        jobs.append(("s", today + dt.timedelta(1), "tomorrow"))
    if (now.hour, now.minute) >= MORNING and now.hour < 10:
        jobs.append(("p", today, "today"))
    for key, day, word in jobs:  # word: "tomorrow" / "today"
        if SENT.get(key) == today.isoformat():
            continue
        refresh_data()
        if DATA is None:
            return
        SENT[key] = today.isoformat()
        save_json("sent.json", SENT)  # mark first: never send twice, even after a crash
        N = DATA["names"]
        x = DATA["byDate"].get(day.isoformat())
        sent = 0
        for chat_id, sub in list(SUBS.items()):
            if key not in sub["t"] or not sub["c"]:
                continue
            lang = user_lang(chat_id)
            head = f"🙏 <b>{tx(lang, word)}, {date_label(day, lang)}</b>"
            if x:
                head += f"\n{N['sapta'][x['s']]} {N['panca'][x['p']]} · Wuku {N['wuku'][x['wuku']]} · Sasih {x['sas']}"
            lines = items_for(sub, day, lang)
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
    # Indonesian is the default; Telegram shows the other languages to users whose app is set to them
    for lang in LANGS:
        names = CMD_NAMES if lang == "id" else CMD_NAMES_EN
        extra = {} if lang == "id" else {"language_code": lang}
        call("setMyCommands", dict(extra, commands=[{"command": c, "description": d} for c, d in zip(names, tx(lang, "cmds"))]))
        call("setMyDescription", dict(extra, description=tx(lang, "desc")))
        call("setMyShortDescription", dict(extra, short_description=tx(lang, "short")))
    call("setChatMenuButton", {"menu_button": {"type": "web_app", "text": "Kalender", "web_app": {"url": WEBAPP_URL}}})
    me = call("getMe")["result"]
    active = sum(1 for v in SUBS.values() if v["c"] and v["t"])
    print(f"Bot @{me['username']} is running. Mini App: {WEBAPP_URL} · data dir: {DATA_DIR} · {active} active subscribers", flush=True)


def main():
    global SUBS, SENT, USERS
    os.makedirs(DATA_DIR, exist_ok=True)
    SUBS = load_json("subs.json", {})
    USERS = load_json("users.json", {})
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
