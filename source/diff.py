import json
D={x['d']:x for x in json.load(open('data.json'))['days']}
REF={1:{6:["Siwa"],7:["Sugihan Jawa","Tilem Kepitu"],8:["Sugihan Bali"],10:["Penyekeban"],11:["Penyajaan"],12:["Penampahan Galungan"],13:["Raya Galungan"],14:["Umanis Galungan"],16:["Pemaridan"],17:["Ulihan"],18:["Pemacekan"],20:["Buda Paing Kuningan"],22:["Penampahan Kuningan","Purnama Kewulu"],23:["Uwudan","Kuningan"],27:["Buda Wage (Cemeng) Langkir"],29:["Bhatara Sri"]},
2:{2:["Anggara Kasih Medangsia"],6:["Tilem Kewulu"],17:["Pegatwakan"],20:["Purnama Kesanga"],22:["Uwudan"],27:["Tumpek Krulut"]},
3:{3:["Buda Wage (Cemeng) Merakih"],5:["Bhatara Sri"],7:["Tilem Kesanga"],8:["Nyepi"],9:["Anggara Kasih Tambir","Ngembak"],16:["Anggara Paing Medangkungan"],22:["Purnama Kedasa"],24:["Uwudan","Buda Kliwon Matal"]},
4:{3:["Tumpek Kandang"],6:["Tilem Kedasa"],7:["Buda Wage (Cemeng) Menail"],9:["Bhatara Sri"],13:["Anggara Kasih Prangbakat"],20:["Purnama Jiyestha"],23:["Uwudan"],28:["Buda Kliwon Ugu"]},
5:{5:["Tilem Jiyestha"],8:["Tumpek Wayang"],12:["Buda Wage (Cemeng) Klawu"],14:["Bhatara Sri"],18:["Anggara Kasih Dukut"],20:["Purnama Mala Jiyestha"],23:["Uwudan","Pamelastali"],25:["Paid"],26:["Hari Urip"],27:["Patetegan"],28:["Pangredanaan"],29:["Saraswati"],30:["Banyu Pinaruh"],31:["Soma Ribek"]},
6:{1:["Sabuh Mas"],2:["Pagerwesi"],4:["Tilem Mala Jiyestha"],12:["Tumpek Landep"],13:["Redite Umanis Ukir"],16:["Buda Wage (Cemeng) Ukir"],18:["Bhatara Sri"],19:["Purnama Sadha"],22:["Uwudan","Anggara Kasih Kulantir"],28:["Soma Umanis Tolu"]},
7:{3:["Tilem Sadha"],7:["Buda Kliwon Gumbreg"],17:["Tumpek Wariga"],18:["Purnama Kasa"],19:["Soma Paing Warigadean"],21:["Buda Wage (Cemeng) Warigadean"],22:["Uwudan"],23:["Bhatara Sri"],27:["Anggara Kasih Julungwangi"]},
8:{2:["Tilem Kasa"],5:["Sugihan Jawa"],6:["Sugihan Bali"],8:["Penyekeban"],9:["Penyajaan"],10:["Penampahan Galungan"],11:["Raya Galungan"],12:["Umanis Galungan"],14:["Pemaridan"],15:["Ulihan"],16:["Pemacekan"],17:["Purnama Karo"],18:["Buda Paing Kuningan"],20:["Penampahan Kuningan"],21:["Uwudan","Kuningan"],25:["Buda Wage (Cemeng) Langkir"],27:["Bhatara Sri"],31:["Tilem Karo","Anggara Kasih Medangsia"]},
9:{15:["Pegatwakan","Purnama Ketiga"],20:["Uwudan"],25:["Tumpek Krulut"],29:["Buda Wage (Cemeng) Merakih"],30:["Tilem Ketiga"]},
10:{1:["Bhatara Sri"],5:["Anggara Kasih Tambir"],12:["Anggara Paing Medangkungan"],15:["Purnama Kapat"],20:["Uwudan","Buda Kliwon Matal"],29:["Tilem Kapat"],30:["Tumpek Kandang"]},
11:{3:["Buda Wage (Cemeng) Menail"],5:["Bhatara Sri"],9:["Anggara Kasih Prangbakat"],13:["Purnama Kelima"],19:["Uwudan"],24:["Buda Kliwon Ugu"],28:["Tilem Kelima"]},
12:{4:["Tumpek Wayang"],8:["Buda Wage (Cemeng) Klawu"],10:["Bhatara Sri"],13:["Purnama Kenam"],14:["Anggara Kasih Dukut"],19:["Uwudan","Pamelastali"],21:["Paid"],22:["Hari Urip"],23:["Patetegan"],24:["Pangredanaan"],25:["Saraswati"],26:["Banyu Pinaruh"],27:["Soma Ribek"],28:["Sabuh Mas","Tilem Kenam"],29:["Pagerwesi"]}}
miss=[];extra=[]
for m,dd in REF.items():
    for d,keys in dd.items():
        rr=" | ".join(D[f"2027-{m:02d}-{d:02d}"]['rr']).replace(" Sasih "," ")
        for k in keys:
            if k not in rr: miss.append((m,d,k,rr))
    for k,x in D.items():
        if not k.startswith("2027-") or int(k[5:7])!=m: continue
        day=int(k[8:])
        for r in (r.replace(" Sasih "," ") for r in x['rr']):
            keys=dd.get(day,[])
            if not any(kk in r or r in kk for kk in keys) and not r.startswith("Kajeng Kliwon Enyitan"):
                extra.append((m,day,r))
print("MISSING:",*miss,sep="\n")
print("EXTRA (ours, not in ref):",*extra,sep="\n")
