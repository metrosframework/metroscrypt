from PyQt6.QtWidgets import QMenu
from PyQt6.QtGui import QPainter, QPainterPath, QColor, QPen
from PyQt6.QtCore import Qt, QRectF
from PyQt6.QtSvg import QSvgRenderer

class StyleMenu(QMenu):
    def __init__(self, parent=None):
        super().__init__(parent)
        
        # Set up styling
        self.setWindowFlags(self.windowFlags() | Qt.WindowType.FramelessWindowHint | Qt.WindowType.NoDropShadowWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        
        # Configurable properties
        self.corner_radius = 6
        self.bg_color = QColor(31, 31, 31)      # #1f1f1f
        self.border_color = QColor(51, 51, 51)  # #333333
        self.text_color = QColor(204, 204, 204)
        self.highlight_color = QColor(0, 120, 212)  # VSCode blue #0078d4

        self.setStyleSheet("QMenu::right-arrow { image: url(resources/assets/dark/chevron-right.svg); }")
        self.chevron_renderer = QSvgRenderer("resources/assets/dark/chevron-right.svg")
    
        self.border_width = 1
    
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # Create path for rounded rectangle
        path = QPainterPath()
        # Adjust rectangle to account for pen width
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        path.addRoundedRect(rect, self.corner_radius, self.corner_radius)
        
        # Draw background
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(self.bg_color)
        painter.drawPath(path)
        
        # Draw border with cosmetic pen to ensure 1px regardless of scaling
        pen = QPen(self.border_color, self.border_width)
        pen.setCosmetic(True)  # Ensures consistent 1px width
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPath(path)
        
        # Set clip path to ensure content stays within rounded corners
        painter.setClipPath(path)
        
        # Let the parent QMenu handle drawing the menu items
        # but don't call the original paintEvent as it would overwrite our custom background
        QMenu.paintEvent(self, event)
        
    def showEvent(self, event):
        # Add extra padding to first and last items
        actions = self.actions()
        if actions:
            # Get first visible action (that's not a separator)
            first_visible = None
            for action in actions:
                if action.isVisible() and not action.isSeparator():
                    first_visible = action
                    break
                    
            # Get last visible action (that's not a separator)
            last_visible = None
            for action in reversed(actions):
                if action.isVisible() and not action.isSeparator():
                    last_visible = action
                    break
                    
            # Add extra spacing by adjusting margins via CSS classes
            if first_visible:
                first_visible.setProperty("class", "first-item")
            if last_visible:
                last_visible.setProperty("class", "last-item")
        
        super().showEvent(event) 