# PROJE 1 - KUMELERLE TEMEL ISLEMLER
#
# Calisma mantigi:
# 1) Kullanicidan JSON dosyasinin adi alinir, icindeki iki sayi listesi okunur
#    ve kumelere (set) donusturulur.
# 2) Kumeler uzerinde birlesim, kesisim, A - B ve B - A islemleri yapilir.
# 3) Her islemin suresi ayri ayri olculur.
# 4) Sonuc kumeleri ve sureler yeni bir JSON dosyasina yazilir.

import json
import os
import time


def json_oku(dosya_adi):
    """JSON dosyasini okuyup icindeki iki listeyi dondurur."""
    with open(dosya_adi, "r", encoding="utf-8") as dosya:
        veri = json.load(dosya)

    # Beklenen bicim: {"liste_a": [...], "liste_b": [...]}
    if not isinstance(veri, dict) or "liste_a" not in veri or "liste_b" not in veri:
        raise ValueError('JSON dosyasinda "liste_a" ve "liste_b" anahtarlari olmali.')

    liste_a = veri["liste_a"]
    liste_b = veri["liste_b"]

    # Iki degerin de liste olmasi ve sadece sayi icermesi gerekir
    for ad, liste in (("liste_a", liste_a), ("liste_b", liste_b)):
        if not isinstance(liste, list):
            raise ValueError(f'"{ad}" bir liste olmali.')
        for eleman in liste:
            # bool da int sayildigi icin ayrica kontrol ediyoruz
            if isinstance(eleman, bool) or not isinstance(eleman, (int, float)):
                raise ValueError(f'"{ad}" icinde sayi olmayan eleman var: {eleman!r}')

    return liste_a, liste_b


def sureli_islem(islem, kume_1, kume_2):
    """Verilen kume islemini yapar, sonucu ve gecen sureyi dondurur."""
    baslangic = time.perf_counter()
    sonuc = islem(kume_1, kume_2)
    bitis = time.perf_counter()
    return sonuc, bitis - baslangic


def islemleri_yap(kume_a, kume_b):
    """Dort kume islemini yapar ve sonuclari sozluk olarak dondurur."""
    islemler = {
        "birlesim": lambda x, y: x | y,       # x.union(y)
        "kesisim": lambda x, y: x & y,        # x.intersection(y)
        "fark_a_eksi_b": lambda x, y: x - y,  # x.difference(y)
        "fark_b_eksi_a": lambda x, y: y - x,  # y.difference(x)
    }

    sonuclar = {}
    for ad, islem in islemler.items():
        sonuc, sure = sureli_islem(islem, kume_a, kume_b)
        sonuclar[ad] = {
            # set JSON'a yazilamaz, bu yuzden sirali listeye ceviriyoruz
            "sonuc": sorted(sonuc),
            "eleman_sayisi": len(sonuc),
            "sure_saniye": sure,
        }
    return sonuclar


def json_yaz(dosya_adi, veri):
    """Sozlugu okunakli bicimde JSON dosyasina yazar."""
    with open(dosya_adi, "w", encoding="utf-8") as dosya:
        json.dump(veri, dosya, ensure_ascii=False, indent=4)


def main():
    giris_dosyasi = input("Okunacak JSON dosyasinin adini girin (ornek: veriler.json): ").strip()

    # Dosya bulunamazsa programin bulundugu klasore de bak
    if not os.path.exists(giris_dosyasi):
        klasor = os.path.dirname(os.path.abspath(__file__))
        alternatif = os.path.join(klasor, giris_dosyasi)
        if os.path.exists(alternatif):
            giris_dosyasi = alternatif

    try:
        liste_a, liste_b = json_oku(giris_dosyasi)
    except FileNotFoundError:
        print(f"Hata: '{giris_dosyasi}' dosyasi bulunamadi.")
        return
    except json.JSONDecodeError as hata:
        print(f"Hata: Dosya gecerli bir JSON degil ({hata}).")
        return
    except ValueError as hata:
        print(f"Hata: {hata}")
        return

    # Listeleri kumeye donustur (tekrar eden elemanlar otomatik silinir)
    kume_a = set(liste_a)
    kume_b = set(liste_b)

    print(f"\nA kumesi: {sorted(kume_a)}")
    print(f"B kumesi: {sorted(kume_b)}\n")

    sonuclar = islemleri_yap(kume_a, kume_b)

    for ad, bilgi in sonuclar.items():
        print(f"{ad:<15}: {bilgi['sonuc']}  (sure: {bilgi['sure_saniye']:.9f} sn)")

    cikti = {
        "giris_dosyasi": os.path.basename(giris_dosyasi),
        "kume_a": sorted(kume_a),
        "kume_b": sorted(kume_b),
        "islemler": sonuclar,
        "toplam_sure_saniye": sum(b["sure_saniye"] for b in sonuclar.values()),
    }

    # Cikti dosyasi giris dosyasinin yanina "<ad>_sonuc.json" adiyla kaydedilir.
    # (Sabit bir ad kullanilsaydi, giris dosyasinin adi ayni oldugunda
    # giris dosyasinin uzerine yazilirdi.)
    kok = os.path.splitext(os.path.abspath(giris_dosyasi))[0]
    cikis_dosyasi = kok + "_sonuc.json"
    json_yaz(cikis_dosyasi, cikti)
    print(f"\nSonuclar '{cikis_dosyasi}' dosyasina kaydedildi.")


if __name__ == "__main__":
    main()
