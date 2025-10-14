"""
Theme utilities for PyQt6 applications
"""

from PyQt6.QtCore import *
from PyQt6.QtWidgets import *
from PyQt6.QtGui import *

def set_dark_fusion_theme(app):
    # Create a dark palette based on Visual Studio dark theme
    dark_palette = QPalette()
    
    # VS Dark Theme Colors (exact Visual Studio colors)
    vs_background = QColor(24, 24, 24)      # Main background #1E1E1E
    vs_dark_gray = QColor(37, 37, 38)       # Secondary background #252526
    vs_medium_gray = QColor(51, 51, 51)     # Borders, inactive items #333333
    vs_light_gray = QColor(212, 212, 212)   # Main text #D4D4D4
    vs_accent_blue = QColor(38, 79, 120)    # Accent/highlight color #007ACC
    vs_selection_blue = QColor(38, 79, 120) # Selection color #264F78
    
    # Set color groups
    dark_palette.setColor(QPalette.ColorRole.Window, vs_background)
    dark_palette.setColor(QPalette.ColorRole.WindowText, vs_light_gray)
    dark_palette.setColor(QPalette.ColorRole.Base, vs_dark_gray)
    dark_palette.setColor(QPalette.ColorRole.AlternateBase, vs_background)
    dark_palette.setColor(QPalette.ColorRole.ToolTipBase, vs_dark_gray)
    dark_palette.setColor(QPalette.ColorRole.ToolTipText, vs_light_gray)
    dark_palette.setColor(QPalette.ColorRole.Text, vs_light_gray)
    dark_palette.setColor(QPalette.ColorRole.Button, vs_dark_gray)
    dark_palette.setColor(QPalette.ColorRole.ButtonText, vs_light_gray)
    dark_palette.setColor(QPalette.ColorRole.BrightText, QColor(255, 255, 255))
    dark_palette.setColor(QPalette.ColorRole.Link, vs_accent_blue)
    dark_palette.setColor(QPalette.ColorRole.Highlight, vs_accent_blue)
    dark_palette.setColor(QPalette.ColorRole.HighlightedText, QColor(255, 255, 255))
    
    # Disabled colors
    dark_palette.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, QColor(128, 128, 128))
    dark_palette.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.Text, QColor(128, 128, 128))
    dark_palette.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.ButtonText, QColor(128, 128, 128))
    
    # Apply the palette
    app.setPalette(dark_palette)
    
    # Additional Visual Studio style customizations with QSS
    vs_style = """
    /* Main window and general elements */
   
    
    /* Remove dock widget separators/dots */
    QMainWindow::separator {
        width: 7px;
        
        background: transparent;
    }
    
 
    QMenuBar {
                background-color: transparent;
                color: #cccccc;
                border-bottom: 1px solid #333333;
                
            }
            QMenuBar::item {
                background-color: transparent;
                padding: 4px 6px;
                border-radius: 0px;
                color: #cccccc;
                margin-top: 2px;
                margin-bottom: 2px;
            }
            QMenuBar::item:selected {
                background-color: #505050;
                color: #cccccc;
                border-radius: 3px;
            }
            QMenuBar::item:pressed {
                background-color: #606060;
                color: #cccccc;
            }
   
            QMenu {
                background-color: transparent;
                border: none;
                padding: 6px 0px;
            }
            QMenu::item {
                padding: 6px 12px;
                color: #EFEFEF;
                border-radius: 3px;
                margin: 2px 6px;
            }
            QMenu::item:selected {
                background-color: #0078d4;
                border: none;
            }
            QMenu::item:disabled {
                color: #6D6D6D;
                background-color: transparent;
            }
            QMenu::separator {
                height: 1px;
                background: #333333;
                margin: 4px 0px;
            }
            QMenu::indicator {
                width: 16px;
                height: 16px;
                padding-left: 4px;
            }
            QMenu::indicator:checked {
                image: url(res/check.svg);
            }
            QMenu::item {
                padding: 4px 20px 4px 24px;
            }
           
    
    
    
    
     
    
    /* Push Buttons */
    QPushButton {
        background-color: #1f1f1f;
        color: #D4D4D4;
        border: 1px solid #3F3F46;
        padding: 6px 12px;
        border-radius: 0px;
    }
    QPushButton:hover {
        background-color: #3E3E42;
    }
    QPushButton:pressed {
        background-color: #007ACC;
    }
    QPushButton:disabled {
        background-color: #2D2D30;
        color: #656565;
    }
    
    
    /* Combo Box */
    QComboBox {
        background-color: #3C3C3C;
        selection-background-color: #007ACC;
        color: #D4D4D4;
        border: 1px solid #3F3F46;
        border-radius: 0px;
        padding: 5px 10px;
        min-width: 6em;
    }
    QComboBox:hover {
        background-color: #434346;
    }
    QComboBox::drop-down {
        subcontrol-origin: padding;
        subcontrol-position: right;
        width: 20px;
        border-left: 1px solid #3F3F46;
        image: url(res/chevron-down.svg);
    }
    QComboBox QAbstractItemView {
        background-color: #1E1E1E;
        border: 1px solid #3F3F46;
        selection-background-color: #094771;
        color: #D4D4D4;
    }
    
    /* Line Edit */
    QLineEdit {
        background-color: #3C3C3C;
        color: #D4D4D4;
        border: 1px solid #3F3F46;
        border-radius: 0px;
        padding: 3px 5px;
    }
    QLineEdit:focus {
        border: 1px solid #007ACC;
    }
    
    
    /* Status Bar */
    QStatusBar {
        background-color: #181818;
        border-top:1px solid #333333;
        color: white;
    }
    QStatusBar QLabel {
        color: white;
    }
    QStatusBar::item {
        border: none;
    }
    
     QTabWidget {
                background-color: #181818;
                border: none;
                color:#ccc;
                border-bottom:1px solid #181818;
               
            }
            QTabWidget::pane {
                background-color: #181818;
           
            }
            QTabBar::scroller {
                background-color: #333333;
            }
            QTabBar::scroller::left-arrow {
                background-color: #333333;
            }
            QTabBar::scroller::right-arrow {
                background-color: #333333;
            }
            QTabBar::tab {
                background-color: #181818;
                color: #969696;
                
                padding: 7px 10px;
                min-width: 80px;
                max-width: 200px;
            }
            QTabBar::tab:selected {
                background-color: #181818;
      

                color: #fff;
                
            }
            QTabBar::tab:hover:!selected {
                background-color: #2d2d2d;
            }
            QTabBar::close-button {
                image: url(res/close.svg);
                subcontrol-position: right;
                margin-right: 2px;
            }
            QTabBar::close-button:hover {
                background-color: #444444;
                border-radius: 3px;
            }
    
    /* Tree View and List View */
    QTreeView, QListView {
        background-color: #181818;
        outline: none;
        color: #D4D4D4;
        border: none;
    }
    QTreeView::item, QListView::item {
        padding: 2px;
        border: none;
    }

    QTreeView::branch:selected {
        background-color: #04395e;
        border: 1px solid #0078d4;
        border-right: none;
        
    }
    QTreeView::item:selected, QListView::item:selected {
        background-color: #04395e;
        border: 1px solid #0078d4;
        border-left: none;
        color: #FFFFFF;

    
    }
    QTreeView::item:hover:!selected, QListView::item:hover:!selected {
        background-color: #3c3c3c;
        
    }
     
    QTreeView::item:!active:selected {
        background-color: #3c3c3c;
        color: #ffffff;
        border: none;
    }

    QTreeView::branch:!active:selected {
        background-color: #3c3c3c;
        color: #ffffff;
        border: none;
    }
    
    
    QTreeView::branch {
        background-color: transparent;
    }
    QTreeView::branch:selected {
        background-color: #04395e;
    }
     
    
    /* Splitter */
    QSplitter::handle {
        background-color: #333333;
    }
    QSplitter::handle:horizontal {
        width: 1px;
    }
    QSplitter::handle:vertical {
        height: 1px;
    }
    QSplitter::handle:horizontal:hover {
        background-color: #007fd4;
        width: 1px;
    }
    QSplitter::handle:vertical:hover {
        background-color: #007fd4;
        height: 1px;
    }
   
    
    
    
    /* Radio Button */
    QRadioButton {
        color: #D4D4D4;
        spacing: 5px;
    }
    QRadioButton::indicator {
        width: 13px;
        height: 13px;
        border: 1px solid #3F3F46;
        border-radius: 7px;
        background-color: #333333;
    }
    QRadioButton::indicator:checked {
        background-color: #007ACC;
        border: 1px solid #3F3F46;
        border-radius: 7px;
        width: 13px;
        height: 13px;
    }
    
    /* Group Box */
    QGroupBox {
        border: 1px solid #333333;
        border-radius: 3px;
        margin-top: 10px;
        padding-top: 10px;
        color: #D4D4D4;
    }
    QGroupBox::title {
        subcontrol-origin: margin;
        subcontrol-position: top left;
        padding: 0 3px;
        color: #D4D4D4;
    }
    
    /* Table View */
    QTableView {
        background-color: #181818;
        alternate-background-color: #333333;
        color: #D4D4D4;
        gridline-color: #181818;
   
        selection-background-color: #094771;
        selection-color: #FFFFFF;
      
    }
   
    QTableView::item:selected {
        background-color: #094771;
        color: #FFFFFF;
    }
    QTableView::item:hover:!selected {
        background-color: #2D2D30;
    }
    QHeaderView {
        background-color: #252526;
        color: #D4D4D4;
    }
    QHeaderView::section {
        background-color: #252526;
        color: #D4D4D4;
        padding: 4px;
        border: none;
        border-right: 1px solid #3F3F46;
        border-bottom: 1px solid #3F3F46;
    }
    QHeaderView::section:checked {
        background-color: #007ACC;
        color: #FFFFFF;
    }
    QHeaderView::section:hover {
        background-color: #333333;
    }
    
    /* Удаление линии между вкладками и содержимым */
    QTabWidget::tab-bar {
        border-bottom: none;
  
    }
    QTabWidget::pane { 
    
        border-top: 0px;
        margin-top: -1px;
        border-top:1px solid #333333;    

    }
    
    
 
  
    """
    app.setStyleSheet(vs_style) 