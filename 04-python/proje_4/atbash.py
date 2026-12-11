# PROJE 4 - TURKCE KARAKTER DESTEKLI ATBASH METIN SIFRELEME
#
# Atbash: alfabenin ilk harfi son harfle, ikinci harfi sondan ikinciyle...
# yer degistirir. Turk alfabesinde 29 harf vardir:
#   a b c C d e f g G h I i j k l m n o O p r s S t u U v y z
#   (buyuk harfler burada c-cedilla, g-breve, dotless i, o-umlaut,
#    s-cedilla ve u-umlaut harflerini temsil ediyor)
# Ortadaki harf (15. harf "l") kendisiyle eslesir.
#
# Calisma mantigi:
# 1) Kullanicinin sectigi metin dosyasi okunur.
# 2) Turk alfabesindeki harfler ters siradaki karsiliklariyla eslestirilir.
# 3) Sifreleme: metin donusturulur, sifreli metin ayri bir dosyaya yazilir.
# 4) Sifre cozme: ayni esleme ile sifreli metin cozulur, baska dosyaya yazilir.
# 5) Sifreleme ve cozme sureleri ayri ayri olculur.
# 6) Islem turu, giris/cikis dosyalari ve sureler rapor dosyasina yazilir.

import os
import time
from datetime import datetime

KLASOR = os.path.dirname(os.path.abspath(__file__))
RAPOR_DOSYASI = os.path.join(KLASOR, "rapor.txt")

# Turkce karakterler editorde bozuk gorunmesin diye \u kodlariyla yazildi:
# \u00e7 = c-cedilla, \u011f = g-breve, \u0131 = dotless i,
# \u00f6 = o-umlaut, \u015f = s-cedilla, \u00fc = u-umlaut
KUCUK_ALFABE = "abc\u00e7defg\u011fh\u0131ijklmno\u00f6prs\u015ftu\u00fcvyz"
# Buyuk alfabede sira ayni: I (noktasiz) -> \u0131'nin, \u0130 (noktali) -> i'nin buyugu
BUYUK_ALFABE = "ABC\u00c7DEFG\u011eHI\u0130JKLMNO\u00d6PRS\u015eTU\u00dcVYZ"


# ---------------------------------------------------------------------------
# 2) Atbash eslemesi
# ---------------------------------------------------------------------------

def atbash_tablosu_olustur():
    """Her harfi alfabedeki ters karsiligina eslestiren ceviri tablosu.
    Kucuk harf kucuk harfe, buyuk harf buyuk harfe donusur; boylece
    buyuk-kucuk harf yapisi korunur. Alfabede olmayan karakterler
    (bosluk, noktalama, rakam, q/w/x gibi harfler) tabloda yoktur ve
    oldugu gibi kalir."""
    esleme = {}
    for alfabe in (KUCUK_ALFABE, BUYUK_ALFABE):
        ters = alfabe[::-1]  # alfabeyi tersine cevir
        for harf, karsilik in zip(alfabe, ters):
            esleme[harf] = karsilik
    # str.maketrans, str.translate ile cok hizli donusum yapmamizi saglar
    return str.maketrans(esleme)


ATBASH_TABLOSU = atbash_tablosu_olustur()


def atbash(metin):
    """Metni Atbash ile donusturur. Atbash kendi kendisinin tersidir:
    ayni fonksiyon hem sifreler hem de sifreyi cozer."""
    return metin.translate(ATBASH_TABLOSU)


# ---------------------------------------------------------------------------
# 1) Dosya islemleri
# ---------------------------------------------------------------------------

def dosya_yolu(ad):
    """Dosya verilen yolda yoksa programin klasorundeki yolu dondurur."""
    if not os.path.isabs(ad) and not os.path.exists(ad):
        return os.path.join(KLASOR, ad)
    return ad


def dosya_oku(yol):
    with open(yol, "r", encoding="utf-8") as dosya:
        return dosya.read()


def dosya_yaz(yol, metin):
    with open(yol, "w", encoding="utf-8") as dosya:
        dosya.write(metin)


# ---------------------------------------------------------------------------
# 3-4-5) Sifreleme / cozme ve sure olcumu
# ---------------------------------------------------------------------------

def islem_yap(islem_turu, giris, cikis):
    """Giris dosyasini okur, Atbash uygular, sonucu cikis dosyasina yazar.
    Sadece donusumun suresi olculur (dosya okuma/yazma haric)."""
    metin = dosya_oku(giris)

    baslangic = time.perf_counter()
    sonuc = atbash(metin)
    sure = time.perf_counter() - baslangic

    dosya_yaz(cikis, sonuc)
    print(f"{islem_turu} tamamlandi: {os.path.basename(giris)} -> "
          f"{os.path.basename(cikis)} ({sure:.9f} sn)")
    return {
        "islem": islem_turu,
        "giris": giris,
        "cikis": cikis,
        "karakter": len(metin),
        "sure": sure,
    }


# ---------------------------------------------------------------------------
# 6) Raporlama
# ---------------------------------------------------------------------------

def rapor_yaz(kayitlar):
    """Islemleri rapor dosyasinin sonuna ekler; eski kayitlar silinmez."""
    satirlar = [
        "=" * 55,
        f"Tarih: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
    ]
    for k in kayitlar:
        satirlar += [
            "-" * 55,
            f"Islem turu     : {k['islem']}",
            f"Giris dosyasi  : {k['giris']}",
            f"Cikis dosyasi  : {k['cikis']}",
            f"Karakter sayisi: {k['karakter']}",
            f"Gecen sure     : {k['sure']:.9f} sn",
        ]
    satirlar.append("")

    with open(RAPOR_DOSYASI, "a", encoding="utf-8") as dosya:
        dosya.write("\n".join(satirlar) + "\n")


# ---------------------------------------------------------------------------
# Ana program
# ---------------------------------------------------------------------------

def main():
    print("1 - Sifrele")
    print("2 - Sifre coz")
    print("3 - Sifrele ve ardindan coz (ikisini birden yap)")
    secim = input("Seciminiz (1/2/3): ").strip()
    if secim not in ("1", "2", "3"):
        print("Hata: Gecersiz secim.")
        return

    giris = dosya_yolu(input("Okunacak dosya (ornek: ornek_metin.txt): ").strip())
    if not os.path.isfile(giris):
        print(f"Hata: '{giris}' dosyasi bulunamadi.")
        return

    # Cikis dosyalari giris dosyasinin yanina, ondan turetilen adlarla yazilir
    kok, uzanti = os.path.splitext(giris)
    uzanti = uzanti or ".txt"
    kayitlar = []

    try:
        if secim == "1":
            kayitlar.append(islem_yap("Sifreleme", giris, f"{kok}_sifreli{uzanti}"))
        elif secim == "2":
            kayitlar.append(islem_yap("Sifre cozme", giris, f"{kok}_cozulmus{uzanti}"))
        else:
            sifreli = f"{kok}_sifreli{uzanti}"
            cozulmus = f"{kok}_cozulmus{uzanti}"
            kayitlar.append(islem_yap("Sifreleme", giris, sifreli))
            kayitlar.append(islem_yap("Sifre cozme", sifreli, cozulmus))
            # Cozulen metin orijinalle ayni mi?
            ayni = dosya_oku(giris) == dosya_oku(cozulmus)
            print("Kontrol: cozulen metin orijinalle "
                  + ("AYNI." if ayni else "FARKLI! Bir sorun var."))
    except UnicodeDecodeError:
        print("Hata: Dosya UTF-8 formatinda bir metin dosyasi degil.")
        return

    rapor_yaz(kayitlar)
    print(f"Rapor '{RAPOR_DOSYASI}' dosyasina eklendi.")


if __name__ == "__main__":
    main()
