# PROJE 3 - METIN ANALIZI, KELIME ARAMA VE DEGISTIRME
#
# Calisma mantigi:
# 1) Kullanicidan metin alinir veya secilen .txt dosyasi okunur.
# 2) Toplam kelime sayisi, en sik kullanilan kelime, cumle sayisi ve
#    ortalama kelime uzunlugu hesaplanir.
# 3) Kullanicinin belirledigi kelime metinde aranir, kac kez gectigi bulunur.
# 4) Kullanici onay verirse kelimeler yeni kelimeyle degistirilir ve guncel
#    metin dosyaya kaydedilir.
# 5) Analiz, arama ve degistirme islemlerinin sureleri ayri ayri olculur.
# 6) Tum sonuclar operation_report.txt dosyasina yazilir.

import os
import re
import time
from collections import Counter
from datetime import datetime

KLASOR = os.path.dirname(os.path.abspath(__file__))
RAPOR_DOSYASI = os.path.join(KLASOR, "operation_report.txt")

# Kelime: harf/rakamlardan olusan parca. "Ankara'ya" gibi kesme isaretli
# kelimeler tek kelime sayilir. \w Turkce harfleri de kapsar.
KELIME_DESENI = re.compile(r"\w+(?:['\u2019]\w+)*")
# Arama ve degistirmede kesme isaretinden once gelen kok de eslesir
# ("Ankara" aranirsa "Ankara'ya" icindeki "Ankara" bulunur).
PARCA_DESENI = re.compile(r"\w+")


def kucuk_harf(metin):
    """Turkce'ye uygun kucuk harf: 'I' -> dotless i, 'I with dot' -> 'i'."""
    return metin.replace("I", "\u0131").replace("\u0130", "i").lower()


def anahtar(kelime):
    """Karsilastirma anahtari: kucuk harfe cevirir ve dotless i'yi de 'i'
    sayar. Boylece Turkce karakter kullanmadan yazilmis metinlerde de
    'Izmir', 'IZMIR' ve 'izmir' ayni kelime kabul edilir."""
    return kucuk_harf(kelime).replace("\u0131", "i")


# ---------------------------------------------------------------------------
# 1) Metnin alinmasi
# ---------------------------------------------------------------------------

def metni_al():
    """Kullaniciya secim yaptirir; (metin, kaynak_dosya) dondurur.
    Metin elle girildiyse kaynak_dosya None olur."""
    print("1 - Metni klavyeden gir")
    print("2 - .txt dosyasindan oku")
    secim = input("Seciminiz (1/2): ").strip()

    if secim == "1":
        print("Metni yazin. Bitirmek icin bos bir satirda Enter'a basin:")
        satirlar = []
        while True:
            satir = input()
            if satir == "":
                break
            satirlar.append(satir)
        return "\n".join(satirlar), None

    if secim == "2":
        dosya_adi = input("Dosya adi veya yolu (ornek: ornek_metin.txt): ").strip()
        # Bulunamazsa programin klasorune de bak
        if not os.path.exists(dosya_adi) and os.path.exists(os.path.join(KLASOR, dosya_adi)):
            dosya_adi = os.path.join(KLASOR, dosya_adi)
        if not dosya_adi.lower().endswith(".txt"):
            raise ValueError("Sadece .txt dosyalari okunabilir.")
        with open(dosya_adi, "r", encoding="utf-8") as dosya:
            return dosya.read(), dosya_adi

    raise ValueError("Gecersiz secim.")


# ---------------------------------------------------------------------------
# 2) Metin analizi
# ---------------------------------------------------------------------------

def metni_analiz_et(metin):
    kelimeler = KELIME_DESENI.findall(metin)
    toplam_kelime = len(kelimeler)

    # En sik kelime: buyuk/kucuk harf farki gozetilmeden sayilir.
    # Esitlik varsa hepsi listelenir.
    sayac = Counter(anahtar(k) for k in kelimeler)
    # Ekranda gosterim icin her kelimenin metindeki ilk yazilisini sakla
    ilk_yazilis = {}
    for k in kelimeler:
        ilk_yazilis.setdefault(anahtar(k), k)
    if sayac:
        en_cok = max(sayac.values())
        en_sik_kelimeler = sorted(ilk_yazilis[k] for k, s in sayac.items() if s == en_cok)
    else:
        en_cok, en_sik_kelimeler = 0, []

    # Cumle: . ! ? ile biten parca. "..." veya "?!" tek bitis sayilir.
    # Icinde en az bir kelime olan parcalar sayilir; sonda noktasi olmayan
    # son cumle de sayilmis olur.
    parcalar = re.split(r"[.!?]+", metin)
    cumle_sayisi = sum(1 for p in parcalar if PARCA_DESENI.search(p))

    ortalama_uzunluk = (
        sum(len(k) for k in kelimeler) / toplam_kelime if toplam_kelime else 0
    )

    return {
        "toplam_kelime": toplam_kelime,
        "en_sik_kelimeler": en_sik_kelimeler,
        "en_sik_tekrar": en_cok,
        "cumle_sayisi": cumle_sayisi,
        "ortalama_kelime_uzunlugu": ortalama_uzunluk,
    }


# ---------------------------------------------------------------------------
# 3) Kelime arama
# ---------------------------------------------------------------------------

def kelime_ara(metin, aranan):
    """Aranan kelimenin metinde tam kelime olarak kac kez gectigini bulur.
    'kitap' aranirsa 'kitaplar' sayilmaz; buyuk/kucuk harf fark etmez."""
    hedef = anahtar(aranan)
    return sum(1 for m in PARCA_DESENI.finditer(metin) if anahtar(m.group()) == hedef)


# ---------------------------------------------------------------------------
# 4) Kelime degistirme
# ---------------------------------------------------------------------------

def kelime_degistir(metin, aranan, yeni):
    """Eslesen tum kelimeleri yeni kelimeyle degistirir.
    (yeni_metin, degistirilen_sayi) dondurur."""
    hedef = anahtar(aranan)
    sayi = 0

    def degistir(eslesme):
        nonlocal sayi
        if anahtar(eslesme.group()) == hedef:
            sayi += 1
            return yeni
        return eslesme.group()

    yeni_metin = PARCA_DESENI.sub(degistir, metin)
    return yeni_metin, sayi


def guncel_dosya_adi(kaynak_dosya):
    """Orijinal dosyanin uzerine yazmamak icin yeni bir dosya adi uretir."""
    if kaynak_dosya is None:
        return os.path.join(KLASOR, "guncel_metin.txt")
    kok, uzanti = os.path.splitext(kaynak_dosya)
    return f"{kok}_guncel{uzanti}"


# ---------------------------------------------------------------------------
# 5) Sure olcumu
# ---------------------------------------------------------------------------

def sure_olc(fonksiyon, *argumanlar):
    """Fonksiyonu calistirir; (sonuc, gecen_sure_saniye) dondurur."""
    baslangic = time.perf_counter()
    sonuc = fonksiyon(*argumanlar)
    return sonuc, time.perf_counter() - baslangic


# ---------------------------------------------------------------------------
# 6) Rapor olusturma
# ---------------------------------------------------------------------------

def rapor_yaz(bilgi):
    analiz = bilgi["analiz"]
    satirlar = [
        "=" * 50,
        "METIN ISLEM RAPORU",
        "=" * 50,
        f"Tarih                    : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"Metin kaynagi            : {bilgi['kaynak']}",
        "",
        "--- METIN ANALIZI ---",
        f"Toplam kelime sayisi     : {analiz['toplam_kelime']}",
        f"En sik kullanilan kelime : {', '.join(analiz['en_sik_kelimeler']) or '-'}"
        f" ({analiz['en_sik_tekrar']} kez)",
        f"Cumle sayisi             : {analiz['cumle_sayisi']}",
        f"Ortalama kelime uzunlugu : {analiz['ortalama_kelime_uzunlugu']:.2f} harf",
        "",
        "--- KELIME ARAMA ---",
        f"Aranan kelime            : {bilgi['aranan']}",
        f"Eslesme sayisi           : {bilgi['eslesme']}",
        "",
        "--- KELIME DEGISTIRME ---",
    ]
    if bilgi["degistirme_yapildi"]:
        satirlar += [
            f"Yeni kelime              : {bilgi['yeni']}",
            f"Degistirilen kelime sayisi: {bilgi['degistirilen']}",
            f"Guncel metin dosyasi     : {bilgi['guncel_dosya']}",
        ]
    else:
        satirlar += [
            "Degistirme yapilmadi.",
            "Degistirilen kelime sayisi: 0",
        ]

    satirlar += [
        "",
        "--- ISLEM SURELERI ---",
        f"Metin analizi            : {bilgi['sure_analiz']:.9f} sn",
        f"Kelime arama             : {bilgi['sure_arama']:.9f} sn",
    ]
    if bilgi["degistirme_yapildi"]:
        satirlar.append(f"Kelime degistirme        : {bilgi['sure_degistirme']:.9f} sn")
    else:
        satirlar.append("Kelime degistirme        : yapilmadi")
    satirlar.append("")

    with open(RAPOR_DOSYASI, "w", encoding="utf-8") as dosya:
        dosya.write("\n".join(satirlar))


# ---------------------------------------------------------------------------
# Ana program
# ---------------------------------------------------------------------------

def main():
    try:
        metin, kaynak_dosya = metni_al()
    except FileNotFoundError:
        print("Hata: Dosya bulunamadi.")
        return
    except (ValueError, UnicodeDecodeError) as hata:
        print(f"Hata: {hata}")
        return

    if not metin.strip():
        print("Hata: Metin bos.")
        return

    # 2) Analiz
    analiz, sure_analiz = sure_olc(metni_analiz_et, metin)
    print("\n--- METIN ANALIZI ---")
    print(f"Toplam kelime sayisi     : {analiz['toplam_kelime']}")
    print(f"En sik kullanilan kelime : {', '.join(analiz['en_sik_kelimeler'])}"
          f" ({analiz['en_sik_tekrar']} kez)")
    print(f"Cumle sayisi             : {analiz['cumle_sayisi']}")
    print(f"Ortalama kelime uzunlugu : {analiz['ortalama_kelime_uzunlugu']:.2f} harf")

    # 3) Arama
    while True:
        aranan = input("\nAranacak kelime: ").strip()
        if re.fullmatch(r"\w+", aranan):
            break
        print("Lutfen bosluk veya noktalama icermeyen tek bir kelime girin.")

    eslesme, sure_arama = sure_olc(kelime_ara, metin, aranan)
    print(f"'{aranan}' kelimesi metinde {eslesme} kez geciyor.")

    # 4) Degistirme (sadece eslesme varsa ve kullanici onaylarsa)
    bilgi = {
        "kaynak": kaynak_dosya or "klavyeden girildi",
        "analiz": analiz,
        "aranan": aranan,
        "eslesme": eslesme,
        "degistirme_yapildi": False,
        "sure_analiz": sure_analiz,
        "sure_arama": sure_arama,
    }

    if eslesme > 0:
        onay = input("Bu kelimeyi degistirmek ister misiniz? (e/h): ").strip().lower()
        if onay == "e":
            yeni = input("Yeni kelime: ").strip()
            while not yeni:
                yeni = input("Yeni kelime bos olamaz, tekrar girin: ").strip()
            (yeni_metin, degistirilen), sure_degistirme = sure_olc(
                kelime_degistir, metin, aranan, yeni)

            dosya_adi = guncel_dosya_adi(kaynak_dosya)
            with open(dosya_adi, "w", encoding="utf-8") as dosya:
                dosya.write(yeni_metin)

            print(f"{degistirilen} kelime degistirildi. Guncel metin: {dosya_adi}")
            bilgi.update({
                "degistirme_yapildi": True,
                "yeni": yeni,
                "degistirilen": degistirilen,
                "guncel_dosya": dosya_adi,
                "sure_degistirme": sure_degistirme,
            })

    # 6) Rapor
    rapor_yaz(bilgi)
    print(f"\nRapor '{RAPOR_DOSYASI}' dosyasina kaydedildi.")


if __name__ == "__main__":
    main()
