import sys
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

class App(QMainWindow):
    sayac=0

    def __init__(self,parent):
        super(App,self).__init__(parent=None)
        self.mdi=QMdiArea()
        self.setCentralWidget(self.mdi)
        bar=self.menuBar()

        dosya=bar.addMenu("Dosya")
        dosya.addAction("Yeni pencere")
        dosya.addAction("Pencereyi buyut")
        dosya.addAction("Pencereyi kucult")
        dosya.triggered[QAction].connect(self.pencere_action)


    def pencere_action(self, a):
        print("islem yapildi")

        if a.text()=="Yeni pencere":
            App.sayac+=1
            alt=QMdiSubWindow()
            alt.setWidget(QTextEdit())
            alt.setWindowTitle("alt pencere"+str(App.sayac))
            self.mdi.addSubWindow(alt)
            alt.show()

        elif a.text()=="Pencereyi buyut":
            self.mdi.tileSubWindows()

        elif a.text()=="Pencereyi kucult":
            self.mdi.cascadeSubWindows()
if __name__=="__main__":
    app=QApplication(sys.argv)
    basla=App(None)
    basla.show()
    sys.exit(app.exec_())