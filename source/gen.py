import json, datetime as dt, sys
from hijri_converter import Gregorian
from lunardate import LunarDate

D = dt.date
WUKU = ["Sinta","Landep","Ukir","Kulantir","Tolu","Gumbreg","Wariga","Warigadean","Julungwangi","Sungsang",
        "Dungulan","Kuningan","Langkir","Medangsia","Pujut","Pahang","Krulut","Merakih","Tambir","Medangkungan",
        "Matal","Uye","Menail","Prangbakat","Bala","Ugu","Wayang","Klawu","Dukut","Watugunung"]
DEWA = ["Yamadipati","Mahadewa","Mahayekti","Langsur","Bayu","Candra","Asmara","Maharesi","Sambu","Gana",
        "Kamajaya","Indra","Kala","Brahma","Guritna","Tantra","Wisnu","Surenggana","Siwa","Basuki",
        "Sakri","Kuwera","Citragotra","Bisma","Durga","Singajanma","Sri","Sadana","Sakri","Anantaboga"]
INGKEL = ["Wong","Sato","Mina","Manuk","Taru","Buku"]
SAPTA = ["Redite","Soma","Anggara","Buda","Wraspati","Sukra","Saniscara"]
SAPTA_URIP = [5,4,3,7,8,6,9]
PANCA = ["Umanis","Paing","Pon","Wage","Kliwon"]
PANCA_URIP = [5,9,7,4,8]
TRI = ["Pasah","Beteng","Kajeng"]
SAD = ["Tungleh","Aryang","Urukung","Paniron","Was","Maulu"]
CATUR = ["Sri","Laba","Jaya","Menala"]
ASTA = ["Sri","Indra","Guru","Yama","Ludra","Brahma","Kala","Uma"]
SANGA = ["Dangu","Jangur","Gigis","Nohan","Ogan","Erangan","Urungan","Tulus","Dadi"]
DASA = ["Pandita","Pati","Suka","Duka","Sri","Manuh","Manusa","Raja","Dewa","Raksasa"]
JEJEPAN = ["Mina","Taru","Sato","Patra","Wong","Paksi"]
WATEK_MADYA = ["Wong","Gajah","Watu","Buta","Suku"]
WATEK_ALIT = ["Lintah","Uler","Gajah","Lembu"]
LINTANG = ["Gajah","Kiriman","Jong Sarat","Atiwa-tiwa","Sangka Tikel","Bubu Bolong","Sungenge","Uluku","Pedati",
           "Kuda","Gajah Mina","Bade","Maglut","Paglangan","Kala Sungsang","Kukus","Asu","Kartika","Naga",
           "Banyak Angrem","Ru","Patrem","Lembu","Depat","Tangis","Salah Ukur","Perahu Pegat","Puwuh Atarung",
           "Lawean","Kelapa","Yuyu","Lumbung","Kumba","Udang","Begoong"]
SASIH = ["Kasa","Karo","Ketiga","Kapat","Kelima","Kanem","Kepitu","Kewulu","Kesanga","Kedasa","Jiyestha","Sadha"]
HOKKIEN_M = ["Cia Gwe","Ji Gwe","Sa Gwe","Si Gwe","Go Gwe","Lak Gwe","Cit Gwe","Pe Gwe","Kau Gwe","Cap Gwe","Cap It Gwe","Cap Ji Gwe"]
HIJRI_M = ["Muharram","Safar","Rabiul Awal","Rabiul Akhir","Jumadil Awal","Jumadil Akhir","Rajab","Sya'ban",
           "Ramadan","Syawal","Dzulkaidah","Dzulhijjah"]
RASI = [  # (start month, start day, name, western)
    (1,21,"Kumba","Aquarius"),(2,20,"Mina","Pisces"),(3,21,"Mesa","Aries"),(4,20,"Wrsaba","Taurus"),
    (5,21,"Mithuna","Gemini"),(6,21,"Karkata","Cancer"),(7,22,"Singha","Leo"),(8,22,"Kanya","Virgo"),
    (9,22,"Tula","Libra"),(10,22,"Wrscika","Scorpio"),(11,21,"Danuh","Sagittarius"),(12,22,"Mekara","Capricorn")]

PAW_ANCHOR = D(2026,12,6)   # Redite Paing Gumbreg = pawukon day 35 (verified on printed Dec 2026 sheet)
LINT_ANCHOR = D(2026,12,6)  # Lintang Gajah
NGUNA_ANCHOR = D(2026,12,15)  # printed "6/7" -> ngunaratri, every 63 days (Eka Sungsang ke Paing)

def paw(d): return ((d - PAW_ANCHOR).days + 35) % 210

def wewaran(d):
    p = paw(d)
    s = p % 7; pc = (p+1) % 5
    urip = SAPTA_URIP[s] + PANCA_URIP[pc]
    if p < 71: c = p % 4
    elif p < 73: c = 2
    else: c = (p-2) % 4
    if p < 71: a = p % 8
    elif p < 73: a = 6
    else: a = (p-2) % 8
    sg = 0 if p < 4 else (p-3) % 9
    return dict(paw=p, wuku=p//7, sapta=s, panca=pc, tri=p%3, sad=p%6, catur=c, asta=a, sanga=sg,
                dasa=urip % 10, dwi=("Menga" if urip % 2 == 0 else "Pepet"), eka=("Luang" if urip % 2 else ""),
                urip=urip, jejepan=p % 6, madya=urip % 5, alit=urip % 4,
                lintang=((d - LINT_ANCHOR).days) % 35)

def is_nguna(d): return (d - NGUNA_ANCHOR).days % 63 == 0

def tithi_series(start, t0, end):
    """start date having tithi t0 (1..30, single). returns {date:[tithis]}"""
    out = {}; t = t0; d = start
    out[d] = [t]
    while d < end:
        d += dt.timedelta(1)
        t = t % 30 + 1
        if is_nguna(d):
            out[d] = [t, t % 30 + 1]; t = t % 30 + 1
        else:
            out[d] = [t]
    return out

# ---- verification against printed 2026 sheets ----
ser = tithi_series(D(2026,1,1), 13, D(2026,12,31))
def lab(ts): return "/".join(str(x if x <= 15 else x-15) for x in ts)
checks = {D(2026,1,3):"15",D(2026,1,4):"1",D(2026,1,18):"15",D(2026,1,31):"13",
          D(2026,12,9):"15",D(2026,12,13):"4",D(2026,12,15):"6/7",D(2026,12,23):"15"}
for k,v in checks.items():
    assert lab(ser[k]) == v, (k, ser[k], v)
assert 30 in ser[D(2026,1,18)] and 15 in ser[D(2026,1,3)] and 30 in ser[D(2026,12,9)] and 15 in ser[D(2026,12,23)]
w = wewaran(D(2026,1,4)); assert WUKU[w['wuku']]=="Merakih" and ASTA[w['asta']]=="Brahma" and SANGA[w['sanga']]=="Dadi" and CATUR[w['catur']]=="Laba" and DASA[w['dasa']]=="Pandita" and JEJEPAN[w['jejepan']]=="Paksi"
w = wewaran(D(2026,12,6)); assert ASTA[w['asta']]=="Yama" and SANGA[w['sanga']]=="Erangan" and SAD[w['sad']]=="Maulu" and TRI[w['tri']]=="Kajeng" and DASA[w['dasa']]=="Sri"
assert LINTANG[wewaran(D(2026,1,17))['lintang']]=="Puwuh Atarung"
w = wewaran(D(2026,12,1)); assert WATEK_MADYA[w['madya']]=="Watu" and WATEK_ALIT[w['alit']]=="Lintah"
for dd in (D(2026,1,7), D(2026,12,25)):
    w = wewaran(dd); print("BhatariSri check", dd, SAPTA[w['sapta']], PANCA[w['panca']], CATUR[w['catur']], ASTA[w['asta']], DASA[w['dasa']], WUKU[w['wuku']], lab(ser[dd]))

# ---- Dec 2026 - Dec 2027 ----
ser2026 = ser  # verified series (Jan-Dec 2026), used for 1-8 Dec 2026
FIRST, LAST = D(2026,12,1), D(2027,12,31)
start = D(2026,12,9)  # tilem (pangelong 15) Kenam -> Kepitu begins Dec 10
ser = tithi_series(start, 30, D(2028,1,31))
# sasih sequence from Dec 10, 2026 (penanggal 1 Kepitu); nampih Jiyestha in Saka 1949 (1949 % 19 = 11)
seq = ["Kepitu","Kewulu","Kesanga","Kedasa","Jiyestha","Mala Jiyestha","Sadha","Kasa","Karo","Ketiga","Kapat","Kelima","Kenam","Kepitu","Kewulu"]
idx = -1; sasih_of = {}
d = start
prev_had_tilem = True
while d <= D(2028,1,31):
    ts = ser[d]
    if prev_had_tilem and d != start: idx += 1
    sasih_of[d] = seq[idx] if idx >= 0 else "Kenam"
    prev_had_tilem = 30 in ts
    d += dt.timedelta(1)

def rasi(d):
    best = None
    for m, dd, n, wn in RASI:
        st = D(d.year, m, dd)
        if st <= d: best = (st, n, wn)
    if best is None:
        best = (D(d.year-1, 12, 22), "Mekara", "Capricorn")
    return best[1], best[2], (d - best[0]).days + 1

NATIONAL = {
 "2026-12-25":"Hari Raya Natal",
 "2027-01-01":"Tahun Baru Masehi 2027","2027-01-05":"Isra Mikraj Nabi Muhammad SAW",
 "2027-02-06":"Tahun Baru Imlek 2578 Kongzili","2027-03-08":"Hari Suci Nyepi, Tahun Baru Saka 1949",
 "2027-03-10":"Hari Raya Idulfitri 1448 H","2027-03-11":"Hari Raya Idulfitri 1448 H",
 "2027-03-26":"Wafat Yesus Kristus","2027-03-28":"Hari Paskah","2027-05-01":"Hari Buruh Internasional",
 "2027-05-06":"Kenaikan Yesus Kristus","2027-05-17":"Hari Raya Iduladha 1448 H","2027-05-20":"Hari Raya Waisak 2571 BE",
 "2027-06-01":"Hari Lahir Pancasila","2027-06-06":"Tahun Baru Islam 1449 H","2027-08-15":"Maulid Nabi Muhammad SAW",
 "2027-08-17":"Hari Proklamasi Kemerdekaan RI","2027-12-25":"Hari Raya Natal","2027-12-26":"Isra Mikraj Nabi Muhammad SAW 1449 H"}
CUTI = {"2026-12-24":"Cuti bersama Natal","2027-02-05":"Cuti bersama Imlek","2027-03-09":"Cuti bersama Idulfitri","2027-03-12":"Cuti bersama Idulfitri",
        "2027-03-15":"Cuti bersama Idulfitri","2027-03-25":"Cuti bersama Wafat Yesus Kristus",
        "2027-05-18":"Cuti bersama Iduladha","2027-05-19":"Cuti bersama Waisak","2027-12-24":"Cuti bersama Natal"}
PERINGATAN = {
 "01-02":"HUT Legiun Veteran RI","01-03":"HUT Departemen Agama","01-05":"HUT Korps Wanita Angkatan Laut","01-10":"Hari Tritura",
 "01-12":"Hari Keselamatan dan Kesehatan Kerja","01-26":"HUT Maskapai Penerbangan Garuda","01-31":"Hari Lahir NU",
 "02-05":"HUT HMI","02-09":"HUT PWI","02-13":"HUT Persatuan Farmasi Indonesia","02-23":"HUT Rotary Club",
 "03-01":"Hari Kehakiman Indonesia","03-03":"Hari Dewan Kerajinan Indonesia","03-06":"HUT Kostrad","03-11":"Hari Supersemar",
 "03-18":"Hari Arsitektur Indonesia","03-23":"Hari Meteorologi Sedunia","03-30":"HUT Kota Singaraja",
 "04-06":"Hari Nelayan","04-07":"Hari Kesehatan Sedunia","04-09":"Hari Penerbangan Nasional","04-15":"Hari Zeni TNI AD",
 "04-16":"Hari Kopassus","04-18":"Hari Konferensi Asia Afrika","04-19":"Hari Hansip","04-21":"Hari Kartini",
 "04-24":"Hari Angkutan Nasional","04-27":"Hari Pemasyarakatan Indonesia","04-28":"Hari Puputan Klungkung",
 "05-01":"Hari Pembebasan Irian Barat","05-02":"Hari Pendidikan Nasional","05-08":"Hari Palang Merah Sedunia","05-11":"Hari POM ABRI",
 "05-19":"Hari Korps Cacad Veteran Indonesia","05-20":"Hari Kebangkitan Nasional","05-21":"Hari Buku Nasional",
 "05-27":"HUT Kodam IX Udayana","05-29":"Hari Lansia Nasional","05-31":"Hari Tanpa Tembakau Sedunia",
 "06-01":"Hari Anak-anak Sedunia","06-03":"Hari Pasar Modal Indonesia","06-05":"Hari Lingkungan Hidup Sedunia",
 "06-21":"Hari Krida Pertanian","06-22":"HUT Kota Jakarta","06-24":"Hari Bidan Indonesia","06-29":"Hari Keluarga Berencana Nasional",
 "07-01":"Hari Bhayangkara RI","07-05":"Hari Bank Nasional","07-12":"Hari Koperasi Indonesia","07-16":"HUT TVRI Stasiun Denpasar",
 "07-22":"Hari Kejaksaan","07-23":"HUT KNPI","07-29":"Hari Bakti TNI AU",
 "08-05":"HUT Dharma Wanita Indonesia","08-10":"Hari Veteran Nasional","08-14":"Hari Pramuka · HUT Provinsi Bali",
 "08-19":"Hari Departemen Luar Negeri","08-21":"Hari Maritim Nasional","08-24":"HUT TVRI",
 "09-01":"Hari Polwan","09-08":"Hari Aksara · Hari Pamong Praja","09-11":"Hari RRI","09-17":"Hari Perhubungan · Hari Palang Merah Indonesia",
 "09-20":"Hari Puputan Badung","09-24":"Hari Bakti Agraria","09-27":"Hari Pos dan Telekomunikasi","09-28":"Hari Kereta Api",
 "09-29":"Hari Sarjana Indonesia · Hari Universitas Udayana","09-30":"Peringatan G30S/PKI",
 "10-01":"Hari Kesaktian Pancasila","10-05":"HUT ABRI/TNI","10-16":"Hari Pangan Sedunia","10-20":"HUT Golkar",
 "10-24":"Hari Dokter Indonesia · Hari Perserikatan Bangsa-Bangsa","10-26":"Hari Keuangan","10-27":"Hari Listrik Nasional","10-28":"Hari Sumpah Pemuda",
 "11-10":"Hari Pahlawan","11-12":"Hari Kesehatan Nasional","11-14":"Hari Brimob","11-20":"Hari Puputan Margarana",
 "11-25":"Hari Guru (HUT PGRI)","11-29":"Hari Korpri",
 "12-09":"Hari Armada RI","12-10":"Hari Hak Asasi Manusia","12-12":"Hari Transmigrasi","12-15":"Hari Infanteri","12-19":"Hari Trikora",
 "12-20":"Hari Kesetiakawanan Sosial Nasional","12-22":"Hari Ibu · Hari KOWAD","12-27":"Hari Indonesia Masuk PBB"}

def rerainan(d, w, ts, sas):
    r = []
    p, s, pc = w['paw'], w['sapta'], w['panca']
    wk = WUKU[w['wuku']]
    fixed = {
      14:"Redite Umanis Ukir", 29:"Soma Umanis Tolu", 50:"Soma Paing Warigadean", 135:"Anggara Paing Medangkungan",
      67:"Sugihan Jawa", 68:"Sugihan Bali", 80:"Buda Paing Kuningan",
      203:"Kajeng Kliwon Pamelastali (Watugunung Runtuh)", 205:"Paid-paidan", 206:"Hari Urip",
      207:"Hari Patetegan", 208:"Hari Pangredanaan",
      0:"Banyu Pinaruh", 1:"Soma Ribek", 2:"Sabuh Mas", 3:"Hari Raya Pagerwesi",
      13:"Tumpek Landep", 48:"Tumpek Wariga (Uduh / Bubuh)",
      70:"Penyekeban Galungan", 71:"Penyajaan Galungan", 72:"Penampahan Galungan", 73:"Hari Raya Galungan",
      74:"Umanis Galungan", 76:"Pemaridan Guru", 77:"Ulihan", 78:"Pemacekan Agung",
      82:"Penampahan Kuningan", 83:"Hari Raya Kuningan (Tumpek Kuningan)", 108:"Buda Kliwon Pegatwakan",
      118:"Tumpek Krulut", 153:"Tumpek Kandang (Uye)", 188:"Tumpek Wayang", 209:"Hari Saraswati"}
    if p in fixed: r.append(fixed[p])
    if s == 6 and pc == 4 and p not in fixed: r.append("Tumpek " + wk)
    if s == 3 and pc == 4 and p not in fixed: r.append("Buda Kliwon " + wk)
    if s == 3 and pc == 3: r.append("Buda Wage (Cemeng) " + wk)
    if s == 2 and pc == 4: r.append("Anggara Kasih " + wk)
    if s == 5 and pc == 0: r.append("Hari Bhatara Sri")
    if w['tri'] == 2 and pc == 4:
        r.append("Kajeng Kliwon " + ("Uwudan" if max(ts) > 15 else "Enyitan"))
    if 15 in ts: r.append("Purnama Sasih " + sas)
    if 30 in ts: r.append("Tilem Sasih " + sas)
    if 29 in ts and sas == "Kepitu": r.append("Hari Siwaratri")
    if 30 in ts and sas == "Kesanga": r.append("Tawur Kesanga / Pengerupukan")
    return r

# Hijri: Umm al-Qura month starts, overridden with Indonesian (SKB 2027 / Kemenag) dates
HSTARTS = {}
d = D(2026,11,1)
while d <= D(2028,1,31):
    h = Gregorian(d.year, d.month, d.day).to_hijri()
    if h.day == 1: HSTARTS[(h.year, h.month)] = d
    d += dt.timedelta(1)
HSTARTS[(1448,7)] = D(2026,12,10)  # Isra Mikraj 27 Rajab 1448 = 5 Jan 2027 (SKB 2027)
HSTARTS[(1448,10)] = D(2027,3,10); HSTARTS[(1448,12)] = D(2027,5,8)
HSTARTS[(1449,1)] = D(2027,6,6); HSTARTS[(1449,3)] = D(2027,8,4); HSTARTS[(1449,7)] = D(2027,11,30)
HLIST = sorted(HSTARTS.items(), key=lambda kv: kv[1])
def hijri(d):
    cur = None
    for (yy, mm), st in HLIST:
        if st <= d: cur = (yy, mm, st)
    return [(d - cur[2]).days + 1, cur[1], cur[0]]

days = []
d = FIRST
while d <= LAST:
    w = wewaran(d); ts = ser2026[d] if d < start else ser[d]; sas = sasih_of.get(d, "Kenam")
    h = Gregorian(d.year, d.month, d.day).to_hijri()
    ld = LunarDate.fromSolarDate(d.year, d.month, d.day)
    rn, rw, rday = rasi(d)
    saka = 1949 if d >= D(2027,3,8) else 1948
    key = d.isoformat()
    lbl = lab(ts)
    rr = rerainan(d, w, ts, sas)
    if key == "2027-03-08": rr.insert(0, "Hari Raya Nyepi, Tahun Baru Saka 1949")
    if key == "2027-03-09": rr.append("Ngembak Geni")
    FAKS = ("Hari Siwaratri","Penampahan Galungan","Hari Raya Galungan","Umanis Galungan","Hari Raya Kuningan","Hari Saraswati","Hari Raya Pagerwesi","Ngembak Geni")
    fak = [x.split(" (")[0] for x in rr if x.startswith(FAKS)] or None
    days.append(dict(
        d=key, pw=w['paw'], wuku=w['wuku'], s=w['sapta'], p=w['panca'], t=w['tri'], sd=w['sad'], c=w['catur'], a=w['asta'],
        sg=w['sanga'], ds=w['dasa'], dw=w['dwi'], ek=w['eka'], u=[SAPTA_URIP[w['sapta']], PANCA_URIP[w['panca']]],
        j=w['jejepan'], wm=w['madya'], wa=w['alit'], l=w['lintang'],
        tt=lbl, pg=("Pangelong / Penanggal" if ts == [30, 1] else ("Pangelong" if max(ts) > 15 else "Penanggal")),
        pur=15 in ts, til=30 in ts, ng=len(ts) == 2,
        sas=sas, saka=saka,
        hj=hijri(d), cn=[ld.day, ld.month, ld.isLeapMonth, ld.year],
        rs=[rn, rw, rday],
        hol=NATIONAL.get(key), cuti=CUTI.get(key), per=PERINGATAN.get(key[5:]),
        fak=fak, rr=rr))
    d += dt.timedelta(1)

# print purnama/tilem for check
for x in days:
    if x['pur'] or x['til']: print(x['d'], "Purnama" if x['pur'] else "Tilem", x['sas'], x['tt'], "ngunaratri" if x['ng'] else "")
for x in days:
    if any(k in " ".join(x['rr']) for k in ("Galungan","Kuningan","Saraswati","Nyepi","Siwaratri","Pagerwesi")):
        if "Raya" in " ".join(x['rr']) or "Saraswati" in " ".join(x['rr']) or "Siwaratri" in " ".join(x['rr']) or "Pagerwesi" in " ".join(x['rr']):
            print(x['d'], x['rr'])

from guide import GUIDE
NAMES = dict(wuku=WUKU, dewa=DEWA, ingkel=INGKEL, sapta=SAPTA, panca=PANCA, tri=TRI, sad=SAD, catur=CATUR,
             asta=ASTA, sanga=SANGA, dasa=DASA, jejepan=JEJEPAN, madya=WATEK_MADYA, alit=WATEK_ALIT, lintang=LINTANG)
json.dump(dict(first=FIRST.isoformat(), last=LAST.isoformat(), names=NAMES, guide=GUIDE, days=days),
          open("data.json","w"), separators=(",",":"), ensure_ascii=False)
print(len(days), "days written")
