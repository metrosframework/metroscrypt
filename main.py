import sys
import os
import platform
from PyQt6.QtWidgets import QApplication
from main_window import MainWindow
from theme import set_dark_fusion_theme

def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    window = MainWindow()
    set_dark_fusion_theme(app)
    
    # Apply Windows-specific styling only on Windows
    if platform.system() == "Windows":
        try:
            import pywinstyles
            pywinstyles.change_header_color(window, color="#181818")
        except ImportError:
            print("pywinstyles not available, skipping Windows-specific styling")
    
    window.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
