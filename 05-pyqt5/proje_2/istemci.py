# PROJE 2 - KUTUPHANE YONETIM SISTEMI (ISTEMCI)
#
# PyQt5 masaustu arayuzu. Kullanici islemlerini JSON mesajina cevirip
# ZeroMQ REQ (Request) soketi ile sunucuya gonderir, gelen JSON yanitini
# ekranda gosterir. Istemci ornek.json dosyasina hic dokunmaz; tum veri
# sunucu uzerinden gelir.

import json
import sys

import zmq
from PyQt5.QtWidgets import (
    QAbstractItemView, QApplication, QComboBox, QFormLayout, QHBoxLayout,
    QHeaderView, QLabel, QLineEdit, QMainWindow, QMessageBox, QPushButton,
    QSpinBox, QTableWidget, QTableWidgetItem, QTabWidget, QVBoxLayout, QWidget,
)

SUNUCU_ADRESI = "tcp://localhost:5555"
ZAMAN_ASIMI_MS = 3000  # sunucu bu sure icinde cevap vermezse hata verilir


class SunucuBaglantisi:
    """ZeroMQ REQ soketini yoneten sinif."""

    def __init__(self, adres):
        self.adres = adres
        self.context = zmq.Context()
        self.soket = None
        self._soket_olustur()

    def _soket_olustur(self):
        self.soket = self.context.socket(zmq.REQ)
        self.soket.setsockopt(zmq.RCVTIMEO, ZAMAN_ASIMI_MS)  # cevap bekleme siniri
        self.soket.setsockopt(zmq.LINGER, 0)  # kapanirken bekleme yapma
        self.soket.connect(self.adres)

    def istek_gonder(self, islem, veri=None):
        """Sunucuya {"islem": ..., "veri": ...} gonderir, yanit sozlugunu dondurur."""
        mesaj = json.dumps({"islem": islem, "veri": veri or {}}, ensure_ascii=False)
        try:
            self.soket.send_string(mesaj)
            return json.loads(self.soket.recv_string())
        except zmq.Again:
            # REQ soketi cevap almadan yeni istek gonderemez. Zaman asiminda
            # soketi kapatip yeniden aciyoruz, yoksa soket kilitli kalir.
            self.soket.close()
            self._soket_olustur()
            return {"basarili": False, "veri": None,
                    "mesaj": "Sunucuya ulasilamadi.\n\nOnce baska bir terminalde "
                              "'python3 sunucu.py' komutunu calistirin, "
                              "sonra bu islemi tekrar deneyin."}

    def kapat(self):
        self.soket.close()
        self.context.term()


def tablo_olustur(basliklar):
    """Salt okunur, satir secilebilen bir tablo olusturur."""
    tablo = QTableWidget(0, len(basliklar))
    tablo.setHorizontalHeaderLabels(basliklar)
    tablo.setEditTriggers(QAbstractItemView.NoEditTriggers)
    tablo.setSelectionBehavior(QAbstractItemView.SelectRows)
    tablo.setSelectionMode(QAbstractItemView.SingleSelection)
    tablo.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
    tablo.verticalHeader().setVisible(False)
    return tablo


def tabloyu_doldur(tablo, satirlar, anahtarlar):
    """Sozluk listesini tabloya yazar."""
    tablo.setRowCount(len(satirlar))
    for satir_no, satir in enumerate(satirlar):
        for sutun_no, anahtar in enumerate(anahtarlar):
            tablo.setItem(satir_no, sutun_no, QTableWidgetItem(str(satir.get(anahtar, ""))))


class AnaPencere(QMainWindow):
    def __init__(self):
        super().__init__()
        self.baglanti = SunucuBaglantisi(SUNUCU_ADRESI)

        self.setWindowTitle("Kutuphane Yonetim Sistemi")
        self.resize(820, 520)

        self.sekmeler = QTabWidget()
        self.sekmeler.addTab(self._kitaplar_sekmesi(), "Kitaplar")
        self.sekmeler.addTab(self._ekle_sekmesi(), "Kitap Ekle")
        self.sekmeler.addTab(self._odunc_sekmesi(), "Odunc Al")
        self.sekmeler.addTab(self._iade_sekmesi(), "Iade Et")
        self.sekmeler.currentChanged.connect(self.sekme_degisti)
        self.setCentralWidget(self.sekmeler)

        self.kitaplari_listele()

    # ---------------------------------------------------------------- sekmeler

    def _kitaplar_sekmesi(self):
        sayfa = QWidget()
        duzen = QVBoxLayout(sayfa)

        arama_satiri = QHBoxLayout()
        self.arama_kutusu = QLineEdit()
        self.arama_kutusu.setPlaceholderText("Kitap adi veya yazar...")
        self.arama_kutusu.returnPressed.connect(self.kitap_ara)
        ara_butonu = QPushButton("Ara")
        ara_butonu.clicked.connect(self.kitap_ara)
        listele_butonu = QPushButton("Tumunu Listele")
        listele_butonu.clicked.connect(self.kitaplari_listele)
        arama_satiri.addWidget(self.arama_kutusu)
        arama_satiri.addWidget(ara_butonu)
        arama_satiri.addWidget(listele_butonu)

        self.kitap_tablosu = tablo_olustur(["ISBN", "Kitap Adi", "Yazar", "Toplam", "Mevcut"])

        duzen.addLayout(arama_satiri)
        duzen.addWidget(self.kitap_tablosu)
        return sayfa

    def _ekle_sekmesi(self):
        sayfa = QWidget()
        form = QFormLayout(sayfa)

        self.ekle_ad = QLineEdit()
        self.ekle_yazar = QLineEdit()
        self.ekle_isbn = QLineEdit()
        self.ekle_isbn.setPlaceholderText("10 veya 13 haneli")
        self.ekle_adet = QSpinBox()
        self.ekle_adet.setRange(1, 1000)
        ekle_butonu = QPushButton("Kitabi Ekle")
        ekle_butonu.clicked.connect(self.kitap_ekle)

        form.addRow("Kitap Adi:", self.ekle_ad)
        form.addRow("Yazar:", self.ekle_yazar)
        form.addRow("ISBN:", self.ekle_isbn)
        form.addRow("Adet:", self.ekle_adet)
        form.addRow(ekle_butonu)
        return sayfa

    def _odunc_sekmesi(self):
        sayfa = QWidget()
        form = QFormLayout(sayfa)

        self.odunc_kitap = QComboBox()  # mevcut kitaplar sunucudan doldurulur
        self.odunc_kullanici = QLineEdit()
        self.odunc_kullanici.setPlaceholderText("Odunc alan kisinin adi")
        odunc_butonu = QPushButton("Odunc Al")
        odunc_butonu.clicked.connect(self.odunc_al)

        form.addRow("Kitap:", self.odunc_kitap)
        form.addRow("Kullanici:", self.odunc_kullanici)
        form.addRow(odunc_butonu)
        return sayfa

    def _iade_sekmesi(self):
        sayfa = QWidget()
        duzen = QVBoxLayout(sayfa)

        duzen.addWidget(QLabel("Iade edilmemis odunc kayitlari (iade edilecek satiri secin):"))
        self.odunc_tablosu = tablo_olustur(["No", "ISBN", "Kitap Adi", "Kullanici", "Odunc Tarihi"])
        duzen.addWidget(self.odunc_tablosu)

        butonlar = QHBoxLayout()
        yenile_butonu = QPushButton("Yenile")
        yenile_butonu.clicked.connect(self.oduncleri_listele)
        iade_butonu = QPushButton("Secili Kitabi Iade Et")
        iade_butonu.clicked.connect(self.iade_et)
        butonlar.addWidget(yenile_butonu)
        butonlar.addStretch()
        butonlar.addWidget(iade_butonu)
        duzen.addLayout(butonlar)
        return sayfa

    # ----------------------------------------------------------- yardimcilar

    def istek(self, islem, veri=None, basari_mesaji_goster=False):
        """Istegi gonderir; hata varsa uyari kutusu acar, durum cubuguna yazar."""
        cevap = self.baglanti.istek_gonder(islem, veri)
        self.statusBar().showMessage(cevap["mesaj"], 5000)
        if not cevap["basarili"]:
            QMessageBox.warning(self, "Hata", cevap["mesaj"])
        elif basari_mesaji_goster:
            QMessageBox.information(self, "Basarili", cevap["mesaj"])
        return cevap

    def sekme_degisti(self, indeks):
        # Sekmeye gecildiginde guncel veriyi sunucudan al
        if indeks == 0:
            self.kitaplari_listele()
        elif indeks == 2:
            self.odunc_kitaplarini_doldur()
        elif indeks == 3:
            self.oduncleri_listele()

    # ------------------------------------------------------------- islemler

    def kitaplari_listele(self):
        cevap = self.istek("listele")
        if cevap["basarili"]:
            tabloyu_doldur(self.kitap_tablosu, cevap["veri"],
                           ["isbn", "ad", "yazar", "toplam_adet", "mevcut_adet"])

    def kitap_ara(self):
        cevap = self.istek("ara", {"aranan": self.arama_kutusu.text()})
        if cevap["basarili"]:
            tabloyu_doldur(self.kitap_tablosu, cevap["veri"],
                           ["isbn", "ad", "yazar", "toplam_adet", "mevcut_adet"])

    def kitap_ekle(self):
        veri = {
            "ad": self.ekle_ad.text(),
            "yazar": self.ekle_yazar.text(),
            "isbn": self.ekle_isbn.text(),
            "adet": self.ekle_adet.value(),
        }
        cevap = self.istek("ekle", veri, basari_mesaji_goster=True)
        if cevap["basarili"]:
            self.ekle_ad.clear()
            self.ekle_yazar.clear()
            self.ekle_isbn.clear()
            self.ekle_adet.setValue(1)

    def odunc_kitaplarini_doldur(self):
        cevap = self.istek("listele")
        self.odunc_kitap.clear()
        if cevap["basarili"]:
            for kitap in cevap["veri"]:
                metin = f"{kitap['ad']} - {kitap['yazar']} (mevcut: {kitap['mevcut_adet']})"
                self.odunc_kitap.addItem(metin, kitap["isbn"])  # gizli veri: ISBN

    def odunc_al(self):
        isbn = self.odunc_kitap.currentData()
        if isbn is None:
            QMessageBox.warning(self, "Hata", "Once bir kitap secin.")
            return
        veri = {"isbn": isbn, "kullanici": self.odunc_kullanici.text()}
        cevap = self.istek("odunc_al", veri, basari_mesaji_goster=True)
        if cevap["basarili"]:
            self.odunc_kullanici.clear()
            self.odunc_kitaplarini_doldur()  # mevcut adetleri guncelle

    def oduncleri_listele(self):
        cevap = self.istek("odunc_listele")
        if cevap["basarili"]:
            tabloyu_doldur(self.odunc_tablosu, cevap["veri"],
                           ["id", "isbn", "kitap_adi", "kullanici", "odunc_tarihi"])

    def iade_et(self):
        satir = self.odunc_tablosu.currentRow()
        if satir < 0:
            QMessageBox.warning(self, "Hata", "Once iade edilecek kaydi secin.")
            return
        veri = {
            "isbn": self.odunc_tablosu.item(satir, 1).text(),
            "kullanici": self.odunc_tablosu.item(satir, 3).text(),
        }
        cevap = self.istek("iade_et", veri, basari_mesaji_goster=True)
        if cevap["basarili"]:
            self.oduncleri_listele()

    def closeEvent(self, olay):
        self.baglanti.kapat()
        super().closeEvent(olay)


def main():
    uygulama = QApplication(sys.argv)
    pencere = AnaPencere()
    pencere.show()
    sys.exit(uygulama.exec_())


if __name__ == "__main__":
    main()
