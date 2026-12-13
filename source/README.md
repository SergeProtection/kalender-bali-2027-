# Kalender Bali — Telegram Mini App (source)

The website served by GitHub Pages is the repository root. It is generated from this folder:

| File | What it is |
|---|---|
| `gen.py` | Computes every day from 1 Dec 2026 to 31 Dec 2027 → `data.json`. Asserts against the printed Jan 2026 and Dec 2026 sheets. |
| `guide.py` | For each rerainan, in Indonesian, English, Russian and German: what it is, for whom, background, what to do (used by the app and the bot). |
| `i18n.js` | All other app texts in the same 4 languages. Balinese terms are not translated. |
| `template.html` | The Mini App UI. The placeholders `__DATA__` and `__I18N__` are replaced by `data.json` and `i18n.js`. |
| `build.py` | Writes `index.html`, `data.json`, `rerainan-utama.ics` and `rerainan.ics` to the repository root. |
| `diff.py` | Compares the 2027 rerainan with the reference app (kalenderbali.com). |

Rebuild after any change:

```bash
cd source && pip install --break-system-packages hijri-converter lunardate && python3 -W ignore gen.py && python3 diff.py && python3 build.py
```

Commit the changed root files; GitHub Pages updates within about a minute. Telegram caches pages, so fully close and reopen the Mini App.

## What the app has
- **Hari ini**: today's wewaran, rerainan with meaning and what to prepare, Uncal Balung / Rangda Tiga / Ingkel notes, countdowns to the next holy days and family otonan, and the next 14 days.
- **Kalender**: the month grid in the layout of the printed calendar (Dec 2026 – Dec 2027). Tap a day for all details, share it, or look for good days around it.
- **Cari**: a first filter for ceremony days (pawiwahan, dewa/manusa yadnya, ngaben, building, planting, animals) using only rules with a published source, which the app lists on screen; plus a free search by rerainan name, wewaran, wuku, sasih, purnama/tilem.
- **Rerainan**: the full list with filters, and `.ics` files to add holy days to a phone calendar (alert 18:00 the day before).
- **Saya**: family birth dates → wewaran kelahiran and otonan, Telegram reminder settings, Puja Trisandhya and Kramaning Sembah, Ingkel table. Saved in Telegram CloudStorage (synced across the user's devices).

## Bot (`../bot/`)
Runs on Railway (project `kalender-bali-bot`). It reads `data.json` from the website, so rebuilding the site also updates the bot's data. Subscriptions are stored in `DATA_DIR` (a Railway volume at `/data`). The Mini App opens the bot with `?start=r_<categories>_<times>_<birthdates>`.

## Data notes
- Pawukon and wewaran are calculated from the printed December 2026 sheet and checked against it and the January 2026 sheet.
- Purnama and tilem use the Eka Sungsang ke Paing pangalantaka. Ngunaratri falls every 63 days, anchored on 15 Dec 2026 (6/7). In 2027 it falls on 20 Apr and 28 Dec. Nampih: Mala Jiyestha (Saka 1949).
- Hijriah dates follow the Indonesian dates for Idulfitri, Iduladha, 1 Muharram, Maulid and Isra Mikraj (1 Rajab 1448 = 10 Dec 2026, from Isra Mikraj on 5 Jan 2027).
- National holidays and cuti bersama: SKB 3 Menteri 2026 (December) and 2027.
- Ceremony-day filter sources: Jurnal Pangkaja (UHN Sugriwa) on dewasa pawiwahan; I.B.S. Ardhana (2005) *Pokok-Pokok Wariga* for the Rangda Tiga and Tanpa Guru wuku (via the Apache-2.0 library balinese-date-java-lib); RRI Denpasar on Uncal Balung; detikBali daily calendar; the Ingkel rule. It is not a full ala-ayuning dewasa.
