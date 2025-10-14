from PyQt6.QtWidgets import QApplication

class UIConstants:
    """Константы для размеров и отступов элементов интерфейса"""
    
    # Базовый коэффициент масштабирования для DPI
    DPI_SCALE_FACTOR = 1.0
    
    @staticmethod
    def initialize_dpi_scaling():
        """Инициализация коэффициента масштабирования на основе текущего DPI экрана"""
        # Получаем основной экран
        primary_screen = QApplication.primaryScreen()
        if primary_screen:
            # Получаем физический DPI экрана
            dpi = primary_screen.physicalDotsPerInch()
            logical_dpi = primary_screen.logicalDotsPerInch()
            
            # Если физический DPI > 120, используем масштабирование
            if dpi > 120:
                UIConstants.DPI_SCALE_FACTOR = dpi / 96.0  # 96 - стандартный DPI
            # Если система уже выполняет масштабирование, корректируем наш коэффициент
            elif logical_dpi != dpi:
                UIConstants.DPI_SCALE_FACTOR = logical_dpi / 96.0
                
            print(f"DPI Scaling: Physical DPI={dpi}, Logical DPI={logical_dpi}, Scale Factor={UIConstants.DPI_SCALE_FACTOR}")
    
    @staticmethod
    def scale(value):
        """Масштабирует значение в соответствии с DPI экрана"""
        return round(value * UIConstants.DPI_SCALE_FACTOR)
    
    # Размеры панелей и элементов UI (адаптируемые под DPI)
    @staticmethod
    def get_activity_bar_width():
        return UIConstants.scale(48)
    
    @staticmethod
    def get_title_bar_height():
        return UIConstants.scale(32)
    
    @staticmethod
    def get_explorer_default_width():
        return UIConstants.scale(250)
    
    @staticmethod
    def get_editor_default_width():
        return UIConstants.scale(750)
    
    @staticmethod
    def get_status_bar_height():
        return UIConstants.scale(22)
    
    @staticmethod
    def get_output_panel_default_height():
        return UIConstants.scale(150)
    
    # Базовые константы размеров и отступов
    ACTIVITY_BAR_WIDTH = 48
    TITLE_BAR_HEIGHT = 32
    EXPLORER_DEFAULT_WIDTH = 250
    EDITOR_DEFAULT_WIDTH = 750
    STATUS_BAR_HEIGHT = 22
    OUTPUT_PANEL_DEFAULT_HEIGHT = 150
    
    # Размеры кнопок и иконок
    ACTIVITY_BUTTON_SIZE = 48
    ICON_SIZE_LARGE = 24
    ICON_SIZE_NORMAL = 24
    ICON_SIZE_SMALL = 16
    TAB_BUTTONS_HEIGHT = 24
    
    # Отступы
    DEFAULT_SPACING = 8
    NO_SPACING = 0
    NO_MARGINS = (0, 0, 0, 0)
    SEARCH_BOX_WIDTH = 400
    
    # Минимальные видимые размеры
    MIN_VISIBLE_SCREEN_PIXELS = 50
    MIN_VISIBLE_WINDOW_SIZE = 100
    MAX_WINDOW_WIDTH = 4000
    MAX_WINDOW_HEIGHT = 3000
    
    # Цвета интерфейса
    BACKGROUND_COLOR = "#181818"
    START_PAGE_COLOR = "#1f1f1f"
    TAB_COLOR_SELECTED = "#1f1f1f"
    TAB_COLOR_NORMAL = "#181818"
    ACCENT_COLOR = "#007acc"
    TEXT_COLOR = "#ffffff"
    
    # Константы для статус-бара
    DEFAULT_LINE_ENDING = "CRLF"
    DEFAULT_ENCODING = "UTF-8"
    DEFAULT_INDENTATION = "Spaces: 4"
    
    # Константы для порогов и задержек
    WINDOW_STATE_SAVE_DELAY = 500  # мс
    DEFAULT_ANIMATION_DURATION = 150  # мс
    MAX_CLOSED_TABS = 10 

  