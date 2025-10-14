import time
from PyQt6.QtCore import QTimer
from PyQt6.QtGui import QIcon


class WindowStateManager:
    """Менеджер для сохранения и восстановления состояния сплиттеров и панелей"""
    
    def __init__(self, window, config):
        """Инициализация менеджера
        
        Args:
            window: Ссылка на окно приложения
            config: Ссылка на конфигурацию
        """
        self.window = window
        self.config = config
        self.last_save_time = 0
        self.save_interval = 500  # WINDOW_STATE_SAVE_DELAY
        self.save_pending = False
        self.save_timer = QTimer()
        self.save_timer.setSingleShot(True)
        self.save_timer.timeout.connect(self._save_states_now)
        
        # Кэширование значений для предотвращения излишних сохранений
        self._cache = {
            'splitters': {
                'main': None,
                'editor': None
            },
            'panel_states': {
                'explorer_visible': None,
                'panel_maximized': None,
                'last_output_size': None
            }
        }
    
    def schedule_save(self):
        """Запланировать отложенное сохранение состояния"""
        # Отменяем предыдущий таймер, если он активен
        if self.save_timer.isActive():
            self.save_timer.stop()
        
        # Запускаем новый таймер
        self.save_timer.start(self.save_interval)
        self.save_pending = True
    
    def _save_states_now(self):
        """Немедленно сохранить все состояния"""
        try:
            self._save_splitter_state()
            self._save_panel_states()
            
            # Сохраняем конфигурацию в файл
            if hasattr(self.config, "save"):
                self.config.save()
                
            self.save_pending = False
            self.last_save_time = time.time()
        except Exception as e:
            print(f"Ошибка при сохранении состояния: {e}")
    
    def _save_splitter_state(self):
        """Сохранить состояние сплиттеров"""
        if not self.window or not self.config:
            return
            
        try:
            # Сохраняем состояние основного сплиттера
            if hasattr(self.window, 'main_splitter'):
                main_sizes = self.window.main_splitter.sizes()
                if len(main_sizes) >= 2 and sum(main_sizes) > 0:
                    # Проверяем, изменились ли значения
                    if self._cache['splitters']['main'] != main_sizes:
                        self._cache['splitters']['main'] = main_sizes
                        self.config.set("ui", "explorer_width", main_sizes[0])
                        self.config.set("ui", "editor_width", main_sizes[1])
            
            # Сохраняем состояние сплиттера редактора
            if hasattr(self.window, 'editor_splitter'):
                editor_sizes = self.window.editor_splitter.sizes()
                if len(editor_sizes) >= 2 and sum(editor_sizes) > 0:
                    # Проверяем, изменились ли значения
                    if self._cache['splitters']['editor'] != editor_sizes:
                        self._cache['splitters']['editor'] = editor_sizes
                        self.config.set("ui", "editor_height", editor_sizes[0])
                        self.config.set("ui", "output_height", editor_sizes[1])
        except Exception as e:
            print(f"Ошибка при сохранении состояния сплиттеров: {e}")
    
    def _save_panel_states(self):
        """Сохранить состояние видимости панелей"""
        if not self.window or not self.config:
            return
            
        try:
            # Сохраняем состояние панелей
            if hasattr(self.window, 'panel_maximized'):
                panel_maximized = self.window.panel_maximized
                if self._cache['panel_states']['panel_maximized'] != panel_maximized:
                    self._cache['panel_states']['panel_maximized'] = panel_maximized
                    self.config.set("ui", "panel_maximized", panel_maximized)
            
            if hasattr(self.window, 'explorer_visible'):
                explorer_visible = self.window.explorer_visible
                if self._cache['panel_states']['explorer_visible'] != explorer_visible:
                    self._cache['panel_states']['explorer_visible'] = explorer_visible
                    self.config.set("ui", "explorer_visible", explorer_visible)
            
            if hasattr(self.window, 'last_output_size') and self.window.last_output_size > 0:
                last_output_size = self.window.last_output_size
                if self._cache['panel_states']['last_output_size'] != last_output_size:
                    self._cache['panel_states']['last_output_size'] = last_output_size
                    self.config.set("ui", "last_output_size", last_output_size)
        except Exception as e:
            print(f"Ошибка при сохранении состояния панелей: {e}")
    
    def restore_window_state(self):
        """Заглушка для обратной совместимости"""
        pass  # Восстановление размера окна теперь происходит в frameless_window.py
    
    def restore_splitter_state(self):
        """Восстановить настройки разделителей из конфигурации"""
        if not self.window or not self.config:
            return
            
        try:
            from ui.constants import UIConstants
            
            # Получаем настройки основного сплиттера
            explorer_width = self.config.get("ui", "explorer_width", fallback=UIConstants.get_explorer_default_width())
            editor_width = self.config.get("ui", "editor_width", fallback=UIConstants.get_editor_default_width())
            
            # Получаем настройки сплиттера редактора
            editor_height = self.config.get("ui", "editor_height", fallback=400)
            output_height = self.config.get("ui", "output_height", fallback=UIConstants.get_output_panel_default_height())
            
            # Получаем настройки панелей
            panel_maximized = self.config.get("ui", "panel_maximized", fallback=False)
            last_output_size = self.config.get("ui", "last_output_size", fallback=UIConstants.get_output_panel_default_height())
            
            # Применяем настройки основного сплиттера
            if hasattr(self.window, 'main_splitter') and explorer_width > 0 and editor_width > 0:
                self.window.main_splitter.setSizes([explorer_width, editor_width])
                self._cache['splitters']['main'] = [explorer_width, editor_width]
            
            # Применяем настройки сплиттера редактора в зависимости от состояния панели
            if hasattr(self.window, 'editor_splitter'):
                if panel_maximized and output_height > 0:
                    # Максимизируем панель
                    self.window.editor_splitter.setSizes([0, editor_height + output_height])
                    if hasattr(self.window, 'maximize_button'):
                        self.window.maximize_button.setIcon(QIcon("resources/assets/dark/chevron-down.svg"))
                        self.window.maximize_button.setToolTip("Restore Panel")
                elif output_height <= 0:
                    # Панель скрыта
                    self.window.editor_splitter.setSizes([editor_height + output_height, 0])
                    if hasattr(self.window, 'output_button'):
                        self.window.output_button.setIcon(QIcon("resources/assets/dark/output_panel_off.svg"))
                        self.window.output_button.setToolTip("Show Output Panel")
                    if hasattr(self.window, 'maximize_button'):
                        self.window.maximize_button.setVisible(False)
                else:
                    # Нормальное состояние
                    self.window.editor_splitter.setSizes([editor_height, output_height])
                    if hasattr(self.window, 'maximize_button'):
                        self.window.maximize_button.setIcon(QIcon("resources/assets/dark/chevron-up.svg"))
                        self.window.maximize_button.setToolTip("Maximize Panel")
                
                # Обновляем кэш
                self._cache['splitters']['editor'] = [editor_height, output_height]
            
            # Сохраняем состояние панелей
            if hasattr(self.window, 'panel_maximized'):
                self.window.panel_maximized = panel_maximized
                self._cache['panel_states']['panel_maximized'] = panel_maximized
            
            if hasattr(self.window, 'last_output_size'):
                self.window.last_output_size = last_output_size
                self._cache['panel_states']['last_output_size'] = last_output_size
        except Exception as e:
            print(f"Ошибка при восстановлении настроек разделителей: {e}") 