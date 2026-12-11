# PROJE 2 - KUTUPHANE YONETIM SISTEMI (SUNUCU)
#
# Sunucu ZeroMQ REP (Reply) modunda calisir ve 5555 portunu dinler.
# Istemciden gelen her istek JSON formatindadir:
#     {"islem": "<islem_adi>", "veri": {...}}
# Sunucu ornek.json dosyasini okur / gunceller ve her istege su bicimde
# bir JSON yaniti dondurur:
#     {"basarili": true/false, "mesaj": "...", "veri": ...}

import json
import os
from datetime import datetime

import zmq

ADRES = "tcp://*:5555"
KLASOR = os.path.dirname(os.path.abspath(__file__))
VERI_DOSYASI = os.path.join(KLASOR, "ornek.json")


# ---------------------------------------------------------------------------
# JSON dosyasi yonetimi
# ---------------------------------------------------------------------------

def veriyi_oku():
    """ornek.json dosyasini okur. Dosya yoksa bos bir yapi dondurur."""
    if not os.path.exists(VERI_DOSYASI):
        return {"kitaplar": [], "odunc_kayitlari": []}
    with open(VERI_DOSYASI, "r", encoding="utf-8") as dosya:
        veri = json.load(dosya)
    veri.setdefault("kitaplar", [])
    veri.setdefault("odunc_kayitlari", [])
    return veri


def veriyi_yaz(veri):
    """Veriyi once gecici dosyaya yazar, sonra asil dosyanin yerine koyar.
    Boylece yazma sirasinda bir hata olursa ornek.json bozulmaz."""
    gecici = VERI_DOSYASI + ".tmp"
    with open(gecici, "w", encoding="utf-8") as dosya:
        json.dump(veri, dosya, ensure_ascii=False, indent=4)
    os.replace(gecici, VERI_DOSYASI)


# ---------------------------------------------------------------------------
# Yardimci fonksiyonlar
# ---------------------------------------------------------------------------

def yanit(basarili, mesaj, veri=None):
    """Istemciye gonderilecek standart yanit sozlugunu olusturur."""
    return {"basarili": basarili, "mesaj": mesaj, "veri": veri}


def kucuk_harf(metin):
    """Arama icin kucuk harfe cevirme.
    Turkce'de 'I' -> dotless i, 'I with dot' -> 'i' olur. Ardindan dotless i
    de 'i' sayilir; boylece Turkce karakter kullanilmadan yazilmis kitap
    adlarinda da arama calisir ("ince" aramasi "Ince Memed"i bulur)."""
    metin = metin.replace("I", "\u0131").replace("\u0130", "i")
    return metin.lower().replace("\u0131", "i")


def isbn_temizle(isbn):
    """ISBN icindeki tire ve bosluklari siler, x harfini buyuk yapar."""
    return str(isbn).replace("-", "").replace(" ", "").strip().upper()


def isbn_gecerli_mi(isbn):
    """ISBN-13: 13 rakam. ISBN-10: 10 karakter, son hanesi rakam veya X."""
    if len(isbn) == 13:
        return isbn.isdigit()
    if len(isbn) == 10:
        return isbn[:9].isdigit() and (isbn[9].isdigit() or isbn[9] == "X")
    return False


def kitap_bul(veri, isbn):
    """ISBN'e gore kitabi bulur, yoksa None dondurur."""
    isbn = isbn_temizle(isbn)
    for kitap in veri["kitaplar"]:
        if kitap["isbn"] == isbn:
            return kitap
    return None


def simdi():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


# ---------------------------------------------------------------------------
# Islemler (her biri istek verisini alir, yanit sozlugu dondurur)
# ---------------------------------------------------------------------------

def kitaplari_listele(veri, istek):
    return yanit(True, f"{len(veri['kitaplar'])} kitap listelendi.", veri["kitaplar"])


def kitap_ara(veri, istek):
    aranan = kucuk_harf(str(istek.get("aranan", "")).strip())
    if not aranan:
        return yanit(False, "Aranacak bir kelime girin.")

    # Kitap adi veya yazar icinde gecenleri bul
    sonuc = [
        kitap for kitap in veri["kitaplar"]
        if aranan in kucuk_harf(kitap["ad"]) or aranan in kucuk_harf(kitap["yazar"])
    ]
    if not sonuc:
        return yanit(True, "Eslesen kitap bulunamadi.", [])
    return yanit(True, f"{len(sonuc)} kitap bulundu.", sonuc)


def kitap_ekle(veri, istek):
    ad = str(istek.get("ad", "")).strip()
    yazar = str(istek.get("yazar", "")).strip()
    isbn = isbn_temizle(istek.get("isbn", ""))
    adet = istek.get("adet")

    # Bilgilerin kontrolu
    if not ad:
        return yanit(False, "Kitap adi bos olamaz.")
    if not yazar:
        return yanit(False, "Yazar bos olamaz.")
    if not isbn_gecerli_mi(isbn):
        return yanit(False, "ISBN 10 veya 13 haneli olmali (ISBN-10'un son hanesi X olabilir).")
    if isinstance(adet, bool) or not isinstance(adet, int) or adet <= 0:
        return yanit(False, "Adet 0'dan buyuk bir tam sayi olmali.")
    if kitap_bul(veri, isbn):
        return yanit(False, f"{isbn} ISBN numarali kitap zaten kayitli.")

    kitap = {
        "isbn": isbn,
        "ad": ad,
        "yazar": yazar,
        "toplam_adet": adet,
        "mevcut_adet": adet,
    }
    veri["kitaplar"].append(kitap)
    veriyi_yaz(veri)
    return yanit(True, f"'{ad}' kitabi eklendi.", kitap)


def odunc_al(veri, istek):
    isbn = isbn_temizle(istek.get("isbn", ""))
    kullanici = str(istek.get("kullanici", "")).strip()

    if not kullanici:
        return yanit(False, "Odunc alan kisinin adini girin.")

    kitap = kitap_bul(veri, isbn)
    if kitap is None:
        return yanit(False, f"{isbn} ISBN numarali kitap bulunamadi.")
    if kitap["mevcut_adet"] <= 0:
        return yanit(False, f"'{kitap['ad']}' kitabinin stokta kopyasi kalmadi.")

    # Ayni kisi ayni kitabi iade etmeden ikinci kez alamaz
    for kayit in veri["odunc_kayitlari"]:
        if (kayit["isbn"] == isbn and not kayit["iade_edildi"]
                and kucuk_harf(kayit["kullanici"]) == kucuk_harf(kullanici)):
            return yanit(False, f"{kullanici} bu kitabi zaten odunc almis.")

    yeni_id = max((k["id"] for k in veri["odunc_kayitlari"]), default=0) + 1
    kayit = {
        "id": yeni_id,
        "isbn": isbn,
        "kitap_adi": kitap["ad"],
        "kullanici": kullanici,
        "odunc_tarihi": simdi(),
        "iade_edildi": False,
        "iade_tarihi": None,
    }
    kitap["mevcut_adet"] -= 1
    veri["odunc_kayitlari"].append(kayit)
    veriyi_yaz(veri)
    return yanit(True, f"'{kitap['ad']}' kitabi {kullanici} adina odunc verildi.", kayit)


def iade_et(veri, istek):
    isbn = isbn_temizle(istek.get("isbn", ""))
    kullanici = str(istek.get("kullanici", "")).strip()

    if not kullanici:
        return yanit(False, "Iade eden kisinin adini girin.")

    # Iade edilmemis ve bilgileri tutan odunc kaydini bul
    kayit = None
    for k in veri["odunc_kayitlari"]:
        if (k["isbn"] == isbn and not k["iade_edildi"]
                and kucuk_harf(k["kullanici"]) == kucuk_harf(kullanici)):
            kayit = k
            break
    if kayit is None:
        return yanit(False, f"{kullanici} adina bu kitap icin aktif bir odunc kaydi yok.")

    kitap = kitap_bul(veri, isbn)
    if kitap is None:
        return yanit(False, "Kayittaki kitap kutuphanede bulunamadi.")

    kayit["iade_edildi"] = True
    kayit["iade_tarihi"] = simdi()
    kitap["mevcut_adet"] += 1
    veriyi_yaz(veri)
    return yanit(True, f"'{kitap['ad']}' kitabi iade alindi.", kayit)


def odunc_listele(veri, istek):
    """Henuz iade edilmemis odunc kayitlarini dondurur."""
    aktif = [k for k in veri["odunc_kayitlari"] if not k["iade_edildi"]]
    return yanit(True, f"{len(aktif)} aktif odunc kaydi var.", aktif)


# Islem adi -> fonksiyon eslemesi
ISLEMLER = {
    "listele": kitaplari_listele,
    "ara": kitap_ara,
    "ekle": kitap_ekle,
    "odunc_al": odunc_al,
    "iade_et": iade_et,
    "odunc_listele": odunc_listele,
}


def istegi_isle(ham_mesaj):
    """Gelen ham mesaji cozer, ilgili islemi calistirir ve yaniti dondurur."""
    try:
        istek = json.loads(ham_mesaj)
    except json.JSONDecodeError:
        return yanit(False, "Gecersiz JSON mesaji.")

    if not isinstance(istek, dict):
        return yanit(False, "Istek bir JSON nesnesi olmali.")

    islem_adi = istek.get("islem")
    islem = ISLEMLER.get(islem_adi)
    if islem is None:
        return yanit(False, f"Bilinmeyen islem: {islem_adi}")

    istek_verisi = istek.get("veri") or {}
    if not isinstance(istek_verisi, dict):
        return yanit(False, "'veri' alani bir JSON nesnesi olmali.")

    try:
        veri = veriyi_oku()
        return islem(veri, istek_verisi)
    except Exception as hata:  # sunucu hicbir durumda cokmesin
        return yanit(False, f"Sunucu hatasi: {hata}")


def main():
    context = zmq.Context()
    soket = context.socket(zmq.REP)
    try:
        soket.bind(ADRES)
    except zmq.ZMQError:
        # Port baska bir program (genelde zaten acik olan baska bir
        # sunucu.py) tarafindan kullaniliyorsa buraya duseriz
        print(f"Hata: {ADRES} adresi kullanimda. Sunucu zaten baska bir "
              "terminalde calisiyor olabilir; ikinci kez acmaniza gerek yok.")
        soket.close()
        context.term()
        return
    print(f"Sunucu {ADRES} adresinde dinliyor... (kapatmak icin Ctrl+C)")

    try:
        while True:
            # REP soketi: once bir istek alir, sonra mutlaka bir yanit gonderir
            ham_mesaj = soket.recv_string()
            print(f"Istek  : {ham_mesaj}")
            cevap = istegi_isle(ham_mesaj)
            print(f"Yanit  : {cevap['basarili']} - {cevap['mesaj']}")
            soket.send_string(json.dumps(cevap, ensure_ascii=False))
    except KeyboardInterrupt:
        print("\nSunucu kapatiliyor.")
    finally:
        soket.close()
        context.term()


if __name__ == "__main__":
    main()
