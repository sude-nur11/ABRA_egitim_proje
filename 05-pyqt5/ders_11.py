import sys
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *


class App(QMainWindow):
    def __init__(self, parent):
        super(App, self).__init__(parent=None)
        self.setGeometry(10,10,400,400)
        self.setWindowTitle("kombos")
        combo = QComboBox(self)
        combo.addItem("Python")
        combo.addItem("C++")
        combo.addItem("Java")

        combo.move(50, 50)

        self.label = QLabel(self)
        self.label.move(50, 20)
        combo.activated[str].connect(self.combo_changed)
        self.show()

    def combo_changed(self, text):
        self.label.setText(text)
        self.label.adjustSize()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    basla = App(None)
    basla.show()
    sys.exit(app.exec_())