"""
Custom scrollbar implementation with auto-hide when not in focus
"""

from PyQt6.QtCore import (
    QObject, QTimer, QPropertyAnimation, QEasingCurve, 
    pyqtProperty, QEvent, Qt
)
from PyQt6.QtWidgets import QAbstractScrollArea, QApplication, QScrollBar
from PyQt6.QtGui import *

class OpacityAnimation(QObject):
    """Вспомогательный класс для анимации прозрачности"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._opacity = 0.0
        
    @pyqtProperty(float)
    def opacity(self):
        return self._opacity
        
    @opacity.setter
    def opacity(self, value):
        self._opacity = value
        
class ScrollbarStyler:
    """Class to apply VSCode-like scrollbars to an application"""
    
    @staticmethod
    def apply_scrollbar_style(app, fade_timeout=1000):
        """
        Применить стиль скроллбаров VSCode ко всему приложению
        
        Args:
            app: QApplication - экземпляр приложения
            fade_timeout: int - время в мс до исчезновения скроллбара
        """
        # Базовый стиль для скроллбаров
        scrollbar_style = f"""
        /* Базовый стиль скроллбаров */
        QScrollBar:vertical {{
            background: transparent;
            width: 10px;
            margin: 0px;
            border-radius: 4px;
        }}
        
        QScrollBar:horizontal {{
            background: transparent;
            height: 10px;
            margin: 0px;
            border-radius: 4px;
        }}
        
        /* Стиль для ползунка (бегунка) скроллбара */
        QScrollBar::handle:vertical, QScrollBar::handle:horizontal {{
            background-color: rgba(128, 128, 128, 0.5);
            border-radius: 4px;
            min-height: 20px;
        }}
        
        QScrollBar::handle:vertical:hover, QScrollBar::handle:horizontal:hover {{
            background-color: rgba(128, 128, 128, 0.8);
        }}
        
        QScrollBar::handle:vertical:pressed, QScrollBar::handle:horizontal:pressed {{
            background-color: rgba(128, 128, 128, 1.0);
        }}
        
        /* Убираем кнопки-стрелки на скроллбарах */
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical,
        QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
            height: 0px;
            width: 0px;
            background: none;
            border: none;
        }}
        
        /* Убираем фон за пределами ползунка */
        QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical,
        QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {{
            background: none;
        }}
        """
        
        # Добавляем стиль к существующим стилям приложения
        current_style = app.styleSheet()
        app.setStyleSheet(current_style + scrollbar_style)
        
        # Устанавливаем глобальный фильтр событий для отслеживания фокуса
        app.installEventFilter(ScrollbarEventFilter(app, fade_timeout))
        
class ScrollbarEventFilter(QObject):
    """Обработчик событий для автоматического скрытия скроллбаров"""
    
    def __init__(self, parent, fade_timeout=1000):
        super().__init__(parent)
        self.fade_timeout = fade_timeout
        self.active_widgets = set()  # Виджеты с активными скроллбарами
        self.fade_timers = {}  # Таймеры исчезновения для каждого виджета
        self.scroll_timers = {}  # Таймеры для обработки скроллинга
        self.animations = {}  # Анимации для плавного изменения прозрачности
        self.animation_targets = {}  # Объекты анимации
        self.current_opacity = {}  # Текущая прозрачность для каждого виджета
        
    def eventFilter(self, obj, event):
        """Фильтр событий для отслеживания скроллбаров"""
        # Обрабатываем только QAbstractScrollArea и их подклассы
        if isinstance(obj, QAbstractScrollArea) or (hasattr(obj, 'viewport') and callable(getattr(obj, 'viewport', None))):
            # Когда виджет получает фокус или курсор наводится на него
            if event.type() in (QEvent.Type.Enter, QEvent.Type.FocusIn):
                self.show_scrollbars(obj)
                
            # Когда виджет теряет фокус или курсор уходит
            elif event.type() in (QEvent.Type.Leave, QEvent.Type.FocusOut):
                # Запускаем таймер на скрытие скроллбаров
                self.start_fade_timer(obj)
                
            # Сброс таймера при взаимодействии с виджетом
            elif event.type() in (QEvent.Type.MouseMove, QEvent.Type.MouseButtonPress, QEvent.Type.KeyPress):
                if obj in self.active_widgets:
                    self.show_scrollbars(obj)
            
            # Специальная обработка скроллинга - скроллбары должны быть видны во время скроллинга
            elif event.type() == QEvent.Type.Wheel:
                self.handle_scroll_event(obj)
                
        return False  # Всегда пропускаем событие дальше
    
    def handle_scroll_event(self, widget):
        """Обработка события скроллинга"""
        # Показываем скроллбары
        self.show_scrollbars(widget)
        
        # Остановим предыдущий таймер скроллинга, если он есть
        if widget in self.scroll_timers:
            self.scroll_timers[widget].stop()
        
        # Создаем таймер для скрытия скроллбаров после окончания скроллинга
        scroll_timer = QTimer(self)
        scroll_timer.setSingleShot(True)
        scroll_timer.timeout.connect(lambda: self.start_fade_timer(widget))
        
        # Запускаем таймер
        scroll_timer.start(self.fade_timeout)
        self.scroll_timers[widget] = scroll_timer
    
    def show_scrollbars(self, widget):
        """Показать скроллбары для виджета с анимацией"""
        # Если таймер на скрытие активен, останавливаем его
        self.stop_fade_timer(widget)
        
        # Если есть активная анимация, останавливаем её
        self.stop_animation(widget)
        
        # Сначала восстанавливаем политику скроллбаров
        if hasattr(widget, 'verticalScrollBar') and callable(getattr(widget, 'verticalScrollBar', None)):
            widget.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
            
        if hasattr(widget, 'horizontalScrollBar') and callable(getattr(widget, 'horizontalScrollBar', None)):
            widget.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
            
        # Убеждаемся, что скроллбары видимы
        if hasattr(widget, 'verticalScrollBar') and callable(widget.verticalScrollBar):
            v_scrollbar = widget.verticalScrollBar()
            if v_scrollbar and v_scrollbar.maximum() > 0:  # Только если скроллинг нужен
                v_scrollbar.setVisible(True)
                
        if hasattr(widget, 'horizontalScrollBar') and callable(widget.horizontalScrollBar):
            h_scrollbar = widget.horizontalScrollBar()
            if h_scrollbar and h_scrollbar.maximum() > 0:  # Только если скроллинг нужен
                h_scrollbar.setVisible(True)
        
        # Инициализируем текущую прозрачность, если не задана
        if widget not in self.current_opacity:
            self.current_opacity[widget] = 0.0
            
        # Создаем или получаем объект анимации
        if widget not in self.animation_targets:
            self.animation_targets[widget] = OpacityAnimation(self)
            
        # Устанавливаем начальное значение
        target = self.animation_targets[widget]
        target.opacity = self.current_opacity[widget]
            
        # Создаем анимацию появления
        animation = QPropertyAnimation(target, b"opacity")
        animation.setDuration(150)  # Быстрое появление (150мс) для лучшей отзывчивости
        animation.setStartValue(self.current_opacity[widget])
        animation.setEndValue(1.0)
        animation.setEasingCurve(QEasingCurve.Type.OutCubic)  # Более плавное замедление
        
        # Обновляем прозрачность во время анимации
        animation.valueChanged.connect(lambda value: self.update_scrollbar_opacity(widget, value))
        animation.finished.connect(lambda: self.animation_finished(widget, 1.0))
        
        # Сохраняем и запускаем анимацию
        self.animations[widget] = animation
        animation.start()
        
        # Добавляем виджет в список активных
        self.active_widgets.add(widget)
    
    def hide_scrollbars(self, widget):
        """Скрыть скроллбары для виджета с анимацией"""
        if widget in self.active_widgets:
            # Если есть активная анимация, останавливаем её
            self.stop_animation(widget)
            
            # Инициализируем текущую прозрачность, если не задана
            if widget not in self.current_opacity:
                self.current_opacity[widget] = 1.0
                
            # Создаем или получаем объект анимации
            if widget not in self.animation_targets:
                self.animation_targets[widget] = OpacityAnimation(self)
                
            # Устанавливаем начальное значение
            target = self.animation_targets[widget]
            target.opacity = self.current_opacity[widget]
                
            # Создаем анимацию исчезновения
            animation = QPropertyAnimation(target, b"opacity")
            animation.setDuration(400)  # Медленное исчезновение (400мс) для более естественного эффекта
            animation.setStartValue(self.current_opacity[widget])
            animation.setEndValue(0.0)
            animation.setEasingCurve(QEasingCurve.Type.InOutQuad)  # Плавное замедление в начале и конце
            
            # Обновляем прозрачность во время анимации
            animation.valueChanged.connect(lambda value: self.update_scrollbar_opacity(widget, value))
            animation.finished.connect(lambda: self.animation_finished(widget, 0.0))
            
            # Сохраняем и запускаем анимацию
            self.animations[widget] = animation
            animation.start()
    
    def update_scrollbar_opacity(self, widget, opacity):
        """Обновить прозрачность скроллбаров с сохранением значения"""
        self.current_opacity[widget] = opacity
        self.set_scrollbar_opacity(widget, opacity)
    
    def animation_finished(self, widget, final_opacity):
        """Обработка окончания анимации"""
        self.current_opacity[widget] = final_opacity
        
        # Если прозрачность стала нулевой, удаляем виджет из активных
        if final_opacity <= 0 and widget in self.active_widgets:
            self.active_widgets.remove(widget)
            # Полностью скрываем скроллбары
            self.hide_scrollbars_completely(widget)
            
        # Удаляем анимацию из словаря
        if widget in self.animations:
            del self.animations[widget]
    
    def stop_animation(self, widget):
        """Остановить текущую анимацию для виджета"""
        if widget in self.animations:
            animation = self.animations[widget]
            animation.stop()
            # Сохраняем текущее значение прозрачности
            if widget in self.animation_targets:
                self.current_opacity[widget] = self.animation_targets[widget].opacity
            del self.animations[widget]
    
    def start_fade_timer(self, widget):
        """Запустить таймер на скрытие скроллбаров"""
        # Если таймер уже существует, перезапускаем его
        if widget in self.fade_timers:
            timer = self.fade_timers[widget]
            timer.stop()
        else:
            # Создаем новый таймер и привязываем его к родительскому объекту
            timer = QTimer(self)
            timer.setSingleShot(True)
            timer.timeout.connect(lambda: self.hide_scrollbars(widget))
            self.fade_timers[widget] = timer
            
        # Запускаем таймер
        timer.start(self.fade_timeout)
    
    def stop_fade_timer(self, widget):
        """Остановить таймер на скрытие скроллбаров"""
        if widget in self.fade_timers:
            self.fade_timers[widget].stop()
    
    def set_scrollbar_opacity(self, widget, opacity):
        """Установить прозрачность скроллбаров виджета"""
        try:
            if hasattr(widget, 'verticalScrollBar') and callable(widget.verticalScrollBar):
                v_scrollbar = widget.verticalScrollBar()
                if v_scrollbar:
                    # Анимируем ширину скроллбара в зависимости от прозрачности
                    # При opacity=0 ширина 6px, при opacity=1 ширина 10px
                    width = 6 + (opacity * 4)
                    
                    v_scrollbar.setStyleSheet(f"""
                    QScrollBar:vertical {{
                        background: transparent;
                        width: {width}px;
                        margin: 0px;
                        border: none;
                    }}
                    
                    QScrollBar::handle:vertical {{
                        background-color: rgba(128, 128, 128, {opacity * 0.4});
                        border-radius: 0px;
                        min-height: 40px;
                        border: none;
                    }}
                    
                    QScrollBar::handle:vertical:hover {{
                        background-color: rgba(144, 144, 144, {min(opacity * 0.7, 0.7)});
                    }}
                    
                    QScrollBar::handle:vertical:pressed {{
                        background-color: rgba(160, 160, 160, {min(opacity * 0.8, 0.8)});
                    }}
                    
                    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
                        height: 0px;
                        background: none;
                        border: none;
                    }}
                    
                    QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
                        background: transparent;
                        border: none;
                    }}
                    """)
            
            if hasattr(widget, 'horizontalScrollBar') and callable(widget.horizontalScrollBar):
                h_scrollbar = widget.horizontalScrollBar()
                if h_scrollbar:
                    # Анимируем высоту скроллбара в зависимости от прозрачности
                    # При opacity=0 высота 6px, при opacity=1 высота 10px
                    height = 6 + (opacity * 4)
                    
                    h_scrollbar.setStyleSheet(f"""
                    QScrollBar:horizontal {{
                        background: transparent;
                        height: {height}px;
                        margin: 0px;
                        border: none;
                    }}
                    
                    QScrollBar::handle:horizontal {{
                        background-color: rgba(128, 128, 128, {opacity * 0.4});
                        border-radius: 0px;
                        min-width: 40px;
                        border: none;
                    }}
                    
                    QScrollBar::handle:horizontal:hover {{
                        background-color: rgba(144, 144, 144, {min(opacity * 0.7, 0.7)});
                    }}
                    
                    QScrollBar::handle:horizontal:pressed {{
                        background-color: rgba(160, 160, 160, {min(opacity * 0.8, 0.8)});
                    }}
                    
                    QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
                        width: 0px;
                        background: none;
                        border: none;
                    }}
                    
                    QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {{
                        background: transparent;
                        border: none;
                    }}
                    """)
        except Exception as e:
            print(f"Error setting scrollbar opacity: {e}") 
    
    def hide_scrollbars_completely(self, widget):
        """Полностью скрыть скроллбары"""
        if hasattr(widget, 'verticalScrollBar') and callable(widget.verticalScrollBar):
            v_scrollbar = widget.verticalScrollBar()
            if v_scrollbar:
                # Полностью скрываем вертикальный скроллбар
                v_scrollbar.setVisible(False)  
                # Устанавливаем политику для удаления из layout
                widget.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
                
        if hasattr(widget, 'horizontalScrollBar') and callable(widget.horizontalScrollBar):
            h_scrollbar = widget.horizontalScrollBar()
            if h_scrollbar:
                # Полностью скрываем горизонтальный скроллбар
                h_scrollbar.setVisible(False)
                # Устанавливаем политику для удаления из layout
                widget.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
                
    def show_scrollbars(self, widget):
        """Показать скроллбары для виджета с анимацией"""
        # Если таймер на скрытие активен, останавливаем его
        self.stop_fade_timer(widget)
        
        # Если есть активная анимация, останавливаем её
        self.stop_animation(widget)
        
        # Сначала восстанавливаем политику скроллбаров
        if hasattr(widget, 'verticalScrollBar') and callable(getattr(widget, 'verticalScrollBar', None)):
            widget.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
            
        if hasattr(widget, 'horizontalScrollBar') and callable(getattr(widget, 'horizontalScrollBar', None)):
            widget.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
            
        # Убеждаемся, что скроллбары видимы
        if hasattr(widget, 'verticalScrollBar') and callable(widget.verticalScrollBar):
            v_scrollbar = widget.verticalScrollBar()
            if v_scrollbar and v_scrollbar.maximum() > 0:  # Только если скроллинг нужен
                v_scrollbar.setVisible(True)
                
        if hasattr(widget, 'horizontalScrollBar') and callable(widget.horizontalScrollBar):
            h_scrollbar = widget.horizontalScrollBar()
            if h_scrollbar and h_scrollbar.maximum() > 0:  # Только если скроллинг нужен
                h_scrollbar.setVisible(True)
        
        # Инициализируем текущую прозрачность, если не задана
        if widget not in self.current_opacity:
            self.current_opacity[widget] = 0.0
            
        # Создаем или получаем объект анимации
        if widget not in self.animation_targets:
            self.animation_targets[widget] = OpacityAnimation(self)
            
        # Устанавливаем начальное значение
        target = self.animation_targets[widget]
        target.opacity = self.current_opacity[widget]
            
        # Создаем анимацию появления
        animation = QPropertyAnimation(target, b"opacity")
        animation.setDuration(150)  # Быстрое появление (150мс) для лучшей отзывчивости
        animation.setStartValue(self.current_opacity[widget])
        animation.setEndValue(1.0)
        animation.setEasingCurve(QEasingCurve.Type.OutCubic)  # Более плавное замедление
        
        # Обновляем прозрачность во время анимации
        animation.valueChanged.connect(lambda value: self.update_scrollbar_opacity(widget, value))
        animation.finished.connect(lambda: self.animation_finished(widget, 1.0))
        
        # Сохраняем и запускаем анимацию
        self.animations[widget] = animation
        animation.start()
        
        # Добавляем виджет в список активных
        self.active_widgets.add(widget)
    
    def hide_scrollbars_completely(self, widget):
        """Полностью скрыть скроллбары"""
        if hasattr(widget, 'verticalScrollBar') and callable(widget.verticalScrollBar):
            v_scrollbar = widget.verticalScrollBar()
            if v_scrollbar:
                # Полностью скрываем вертикальный скроллбар
                v_scrollbar.setVisible(False)  
                # Устанавливаем политику для удаления из layout
                widget.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
                
        if hasattr(widget, 'horizontalScrollBar') and callable(widget.horizontalScrollBar):
            h_scrollbar = widget.horizontalScrollBar()
            if h_scrollbar:
                # Полностью скрываем горизонтальный скроллбар
                h_scrollbar.setVisible(False)
                # Устанавливаем политику для удаления из layout
                widget.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff) 