import sys, os
from PyQt6.QtWidgets import QApplication
from main_window import MainWindow
from theme import set_dark_fusion_theme

def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    window = MainWindow()
    set_dark_fusion_theme(app)
    import pywinstyles
    pywinstyles.change_header_color(window, color="#181818") 
    window.show()
    sys.exit(app.exec())
 