"""Rebuild the site: python3 -W ignore gen.py && python3 build.py

Writes to the repository root (served by GitHub Pages):
  index.html            the Mini App (data embedded)
  data.json             the same data, read by the Telegram bot
  rerainan-utama.ics    main holy days, for phone calendars (alert 18:00 the day before)
  rerainan.ics          all rerainan incl. purnama, tilem, kajeng kliwon, tumpek
"""
import json, re, datetime as dt
from pathlib import Path

here = Path(__file__).parent
root = here.parent
data_txt = (here / "data.json").read_text(encoding="utf-8")
data = json.loads(data_txt)
html = (here / "template.html").read_text(encoding="utf-8")
i18n_txt = (here / "i18n.js").read_text(encoding="utf-8")
(root / "index.html").write_text(html.replace("__DATA__", data_txt).replace("__I18N__", i18n_txt), encoding="utf-8")
(root / "data.json").write_text(data_txt, encoding="utf-8")

# Categories, shared with bot.py (keep in sync)
CATS = {
    "u": r"^(Hari Raya|Hari Siwaratri|Hari Saraswati|Tawur Kesanga|Ngembak|Sugihan|Penampahan|Penyekeban|Penyajaan|Umanis Galungan|Banyu Pinaruh|Buda Kliwon Pegatwakan)",
    "p": r"^(Purnama|Tilem)",
    "k": r"^Kajeng Kliwon",
    "t": r"^Tumpek",
    "b": r"^(Buda |Anggara Kasih|Hari Bhatara Sri)",
}


def ics(name, cats):
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Kalender Bali//ID", "CALSCALE:GREGORIAN",
           "METHOD:PUBLISH", f"X-WR-CALNAME:{name}", "X-WR-TIMEZONE:Asia/Makassar"]
    for x in data["days"]:
        names = [r for r in x["rr"] if any(re.search(CATS[c], r) for c in cats)]
        if not names:
            continue
        d = dt.date.fromisoformat(x["d"])
        nxt = d + dt.timedelta(1)
        title = " · ".join(names).replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,")
        out += ["BEGIN:VEVENT", f"UID:{x['d']}-{''.join(cats)}@kalender-bali", f"DTSTAMP:{stamp}",
                f"DTSTART;VALUE=DATE:{d:%Y%m%d}", f"DTEND;VALUE=DATE:{nxt:%Y%m%d}",
                f"SUMMARY:{title}", "TRANSP:TRANSPARENT",
                "BEGIN:VALARM", "ACTION:DISPLAY", f"DESCRIPTION:Besok: {title}", "TRIGGER:-PT6H", "END:VALARM",
                "END:VEVENT"]
    out.append("END:VCALENDAR")
    # RFC 5545: CRLF line endings, lines folded at 75 octets
    lines = []
    for ln in out:
        b = ln.encode()
        while len(b) > 75:
            cut = 75
            while (b[cut] & 0xC0) == 0x80:  # don't split a UTF-8 character
                cut -= 1
            lines.append(b[:cut].decode()); b = b" " + b[cut:]
        lines.append(b.decode())
    return "\r\n".join(lines) + "\r\n"


(root / "rerainan-utama.ics").write_text(ics("Rerainan Utama Bali", "u"), encoding="utf-8", newline="")
(root / "rerainan.ics").write_text(ics("Rerainan Bali", "upktb"), encoding="utf-8", newline="")
print("index.html, data.json, rerainan-utama.ics, rerainan.ics rebuilt in", root)
