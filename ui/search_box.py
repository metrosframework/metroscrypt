import os
import time
from PyQt6.QtWidgets import *
from PyQt6.QtGui import *
from PyQt6.QtCore import *

class SearchBox(QLineEdit):
    """Улучшенный класс поискового поля с выпадающими результатами"""
    
    # Сигнал для сообщения о событиях фокуса поиска
    focusChanged = pyqtSignal(bool)  # True - получили фокус, False - потеряли
    searchStarted = pyqtSignal()
    searchFinished = pyqtSignal(int)  # кол-во результатов
    fileSelected = pyqtSignal(str)  # сигнал выбора файла - путь к файлу
    
    # Класс для выполнения поиска в фоновом потоке
    class SearchWorker(QRunnable):
        # Определяем сигналы для воркера
        class Signals(QObject):
            started = pyqtSignal()
            progress = pyqtSignal(list, bool)  
            finished = pyqtSignal(list)
            error = pyqtSignal(str)
            cancelled = pyqtSignal()
            
        def __init__(self, search_text, root_path):
            super().__init__()
            self.search_text = search_text
            self.root_path = root_path
            self.signals = self.Signals()
            self._cancelled = False
            
            
        def cancel(self):
            """Отменить текущий поиск"""
            self._cancelled = True
            
        @pyqtSlot()
        def run(self):
            
            try:
                self.signals.started.emit()
                search_start = time.time()
                result = []
                search_term = self.search_text.lower()
                
                # Проверка существования директории поиска
                if not os.path.exists(self.root_path) or not os.path.isdir(self.root_path):
                    self.signals.error.emit(f"Path '{self.root_path}' does not exist or is not a directory")
                    return
                
                # Фаза 1: Быстрый поиск в текущей директории
                try:
                    for item in os.listdir(self.root_path):
                        if self._cancelled:
                            self.signals.cancelled.emit()
                            return
                            
                        full_path = os.path.join(self.root_path, item)
                        if os.path.isfile(full_path) and search_term in item.lower():
                            result.append(full_path)
                    
                    # Отправляем первые результаты
                    if result:
                        self.signals.progress.emit(result[:], True)
                except (PermissionError, OSError) as e:
                    self.signals.error.emit(f"Error accessing {self.root_path}: {e}")
                    return
                
                # Фаза 2: Поиск в поддиректориях первого уровня
                first_level_dirs = []
                try:
                    for item in os.listdir(self.root_path):
                        if self._cancelled:
                            self.signals.cancelled.emit()
                            return
                            
                        full_path = os.path.join(self.root_path, item)
                        if os.path.isdir(full_path) and not item.startswith('.'):
                            first_level_dirs.append(full_path)
                except (PermissionError, OSError) as e:
                    # Не критично, продолжаем с тем, что успели собрать
                    pass
                
                # Поиск в директориях первого уровня
                for dir_path in first_level_dirs:
                    if self._cancelled:
                        self.signals.cancelled.emit()
                        return
                        
                    try:
                        for item in os.listdir(dir_path):
                            if self._cancelled:
                                self.signals.cancelled.emit()
                                return
                                
                            if search_term in item.lower():
                                file_path = os.path.join(dir_path, item)
                                if os.path.isfile(file_path):
                                    result.append(file_path)
                    except (PermissionError, OSError):
                        # Пропускаем директории, к которым нет доступа
                        continue
                
                # Отправляем прогресс после второй фазы
                if result:
                    self.signals.progress.emit(result[:], True)

                # Фаза 3: Ограниченный рекурсивный поиск (до 4-го уровня вложенности)
                max_depth = 4
                excluded_dirs = {'.git', '.hg', '.svn', 'node_modules', 'venv', '__pycache__', 'build', 'dist', 'bin', 'obj'}
                
                def is_excluded(path):
                    """Проверяет, исключена ли директория из поиска"""
                    path_parts = path.split(os.sep)
                    return any(part in excluded_dirs or part.startswith('.') for part in path_parts)
                
                for root, dirs, files in os.walk(self.root_path):
                    if self._cancelled:
                        self.signals.cancelled.emit()
                        return
                    
                    # Исключаем директории
                    dirs[:] = [d for d in dirs if d not in excluded_dirs and not d.startswith('.')]
                    
                    # Проверяем уровень вложенности
                    rel_path = os.path.relpath(root, self.root_path)
                    depth = rel_path.count(os.sep)
                    if depth > max_depth or is_excluded(rel_path):
                        continue
                    
                    # Ищем совпадения в именах файлов
                    for file in files:
                        if self._cancelled:
                            self.signals.cancelled.emit()
                            return
                            
                        if search_term in file.lower():
                            result.append(os.path.join(root, file))
                
                # Сортируем результаты по релевантности и имени файла
                result.sort(key=lambda path: (
                    0 if os.path.dirname(path) == self.root_path else 1,  # Сначала файлы в корне
                    os.path.dirname(path),  # Затем по директории
                    0 if search_term == os.path.basename(path).lower() else 1,  # Точное совпадение имени
                    os.path.basename(path).lower()  # По имени файла
                ))
                
                # Обрезаем результаты до разумного количества
                max_results = 50
                if len(result) > max_results:
                    result = result[:max_results]

                search_time = time.time() - search_start
                print(f"Search completed in {search_time:.2f}s, found {len(result)} files")
                
                self.signals.finished.emit(result)
                
            except Exception as e:
                if not self._cancelled:
                    self.signals.error.emit(f"Search error: {e}")
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        # Инициализация переменных
        self._placeholder_center = False
        self._thread_pool = QThreadPool()
        self._current_worker = None
        self._search_id = 0
        self._focus_transition = False  # Флаг для отслеживания перехода фокуса
        self._suppress_focus_out = False  # Флаг для блокировки потери фокуса
        self._focus_in_results = False  # Флаг: находится ли фокус в результатах
        self._results_visible = False  # Флаг для отслеживания видимости результатов
        self._workspace_path = None  # Храним путь к рабочей директории локально
        
        # Set size policy to allow the search box to expand horizontally with the window
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        
        # Set minimum and maximum widths for better appearance
        self.setMinimumWidth(200)  # Minimum width to ensure usability
        self.setMaximumWidth(600)  # Maximum width to avoid excessive stretching
        
        # Always use left alignment instead of center
        self.setAlignment(Qt.AlignmentFlag.AlignLeft)
  
        # Отключаем контекстное меню при клике правой кнопкой мыши
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.NoContextMenu)
        
        # Create search icon
        self.search_icon = QIcon("resources/assets/dark/search.svg")
        
        # Add search icon to the left side of the search box
        self.addAction(self.search_icon, QLineEdit.ActionPosition.LeadingPosition)
        
        # Индикатор загрузки
        self.loading_indicator = QProgressBar(self)
        self.loading_indicator.setRange(0, 0)  # Бесконечная анимация
        self.loading_indicator.setFixedHeight(2)
        self.loading_indicator.setTextVisible(False)
        self.loading_indicator.setStyleSheet("""
            QProgressBar {
                background-color: transparent;
                border: none;
            }
            QProgressBar::chunk {
                background-color: #007acc;
            }
        """)
        self.loading_indicator.hide()
        
        # Применяем базовый стиль
        self.apply_normal_style()
        
        # Создаем результаты поиска как Tool Window
        self.results = QWidget()
        self.results.setWindowFlags(Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint | Qt.WindowType.NoDropShadowWindowHint)
        self.results.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.results.setStyleSheet("""
            QWidget {
                background-color: #303030;
                border: 1px solid #454545;
                border-top: none;
                border-bottom-left-radius: 4px;
                border-bottom-right-radius: 4px;
            }
        """)
        
        # Создаем layout для результатов
        results_layout = QVBoxLayout(self.results)
        results_layout.setContentsMargins(0, 0, 0, 0)
        results_layout.setSpacing(0)
        
        # Список результатов
        self.search_results = CustomSearchResults(self.results)
        self.search_results.itemClicked.connect(self.on_result_clicked)
        self.search_results.itemDoubleClicked.connect(self.on_result_clicked)
        
        # Отключаем полосу прокрутки
        self.search_results.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.search_results.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        
        results_layout.addWidget(self.search_results)
        
        # Устанавливаем атрибуты для правильной работы фокуса
        self.search_results.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.search_results.installEventFilter(self)
        
        # Таймер для задержки поиска при вводе
        self._search_timer = QTimer(self)
        self._search_timer.setSingleShot(True)
        self._search_timer.setInterval(300)
        self._search_timer.timeout.connect(self._delayed_search)
        
        # Таймер для задержки скрытия результатов при потере фокуса
        self._hide_timer = QTimer(self)
        self._hide_timer.setSingleShot(True)
        self._hide_timer.setInterval(150)  # Короткая задержка для обработки переходов фокуса
        self._hide_timer.timeout.connect(self._check_focus_and_hide)
        
        # Таймер для периодического обновления позиции результатов
        self._position_update_timer = QTimer(self)
        self._position_update_timer.setInterval(100)  # Короткий интервал для плавного следования
        self._position_update_timer.timeout.connect(self.update_controls_position)
        
        # Таймер для задержки скрытия индикатора загрузки
        self._loading_hide_timer = QTimer(self)
        self._loading_hide_timer.setSingleShot(True)
        self._loading_hide_timer.setInterval(1000)  # 1.5 секунды задержки перед скрытием
        self._loading_hide_timer.timeout.connect(self._hide_loading_indicator)
        
        # Подключаем сигналы
        self.textChanged.connect(self._on_text_changed)
        
        # Глобальный обработчик событий для кликов вне результатов
        QApplication.instance().installEventFilter(self)

        # Установить обработчик перемещения окна
        if self.window():
            self.window().installEventFilter(self)
        
    def resizeEvent(self, event):
        """Обрабатываем изменение размера самого элемента SearchBox"""
        super().resizeEvent(event)
        # Обновляем положение результатов и индикатора загрузки
        self.update_controls_position()
        
        # Проверяем и исправляем размер для возможной минимальной ширины
        if self.width() < 200:
            # Если ширина слишком маленькая, устанавливаем минимум
            self.setMinimumWidth(200)
        
    def moveEvent(self, event):
        """Обработка перемещения виджета"""
        super().moveEvent(event)
        self.update_controls_position()
        
    def showEvent(self, event):
        super().showEvent(event)
        self.update_controls_position()
        
    def focusInEvent(self, event):
        super().focusInEvent(event)
        self._focus_transition = False
        self._suppress_focus_out = False
        
        # Always use left alignment when focused
        self.setAlignment(Qt.AlignmentFlag.AlignLeft)
        
        # Hide search icon when focused
        if hasattr(self, 'actions') and self.actions():
            self.actions()[0].setVisible(False)
        
        # Показываем результаты поиска, если есть текст и они были ранее скрыты
        search_text = self.text().strip()
        if search_text:
            if not self._results_visible:
                self._show_results()
                self._delayed_search()  # Запускаем новый поиск при возврате фокуса
        
        # Уведомляем о получении фокуса
        self.focusChanged.emit(True)
        
    def focusOutEvent(self, event):
        if self._suppress_focus_out:
            # Игнорируем событие, если оно запрещено
            event.ignore()
            return
        
        super().focusOutEvent(event)
        
        # Keep left alignment even when focus is lost
        self.setAlignment(Qt.AlignmentFlag.AlignLeft)
        
        # Show search icon when focus is lost
        if hasattr(self, 'actions') and self.actions():
            self.actions()[0].setVisible(True)
        
        # Отмечаем, что происходит переход фокуса
        self._focus_transition = True
        
        # Запускаем таймер задержки для проверки, не ушел ли фокус на панель результатов
        self._hide_timer.start()
        
        # Уведомляем о потере фокуса
        self.focusChanged.emit(False)
        
    def _check_focus_and_hide(self):
        """Проверяет, нужно ли скрыть результаты поиска после потери фокуса"""
        # Проверяем, где находится фокус сейчас
        if self.hasFocus() or self._focus_in_results:
            # Фокус либо вернулся, либо находится в результатах
            return
            
        # Завершаем переход фокуса
        self._focus_transition = False
        
        # Скрываем результаты
        self._hide_results()
        
    def update_icon_position(self):
        """Обновление позиции иконки поиска"""
        # This method is no longer needed but kept for compatibility
        pass
        
    def update_controls_position(self):
        """Обновление позиции элементов управления"""
        # Позиционируем результаты поиска под полем ввода с учетом оконных координат
        if self._results_visible:
            # Получаем глобальные координаты нижнего края поля поиска
            pos = QPoint(0, self.height())
            global_pos = self.mapToGlobal(pos)
            
            # Устанавливаем позицию и размеры окна результатов
            self.results.move(global_pos)
            
            # Ensure results width matches search box width
            self.results.setFixedWidth(self.width())
            
            # Set the width for search_results directly
            if hasattr(self, 'search_results') and self.search_results:
                self.search_results.setFixedWidth(self.width())
            
            # Подстраиваем высоту панели результатов под доступное пространство экрана
            screen = QApplication.screenAt(global_pos)
            if screen:
                available_space = screen.geometry().height() - global_pos.y() - 50
                max_height = min(400, available_space)  # Ограничиваем высоту панели
                self.results.setMaximumHeight(max_height)
        
        # Позиционируем индикатор загрузки внизу поля ввода
        self.loading_indicator.setGeometry(0, self.height() - 2, self.width(), 2)
        
    def _on_text_changed(self):
        """Обработчик изменения текста"""
        # Отменяем текущий поиск, если он идет
        self._cancel_current_search()
        
        # Сбрасываем таймер поиска
        self._search_timer.stop()
        
        search_text = self.text().strip()
        if search_text and self.hasFocus():
            # Обновляем видимость результатов и запускаем поиск
            self._show_results()
            
            # Запускаем поиск с первого символа
            self._search_timer.start()
        else:
            # Сбрасываем состояние поиска и останавливаем таймер скрытия индикатора, если он запущен
            self._hide_results()
            self._loading_hide_timer.stop()
            self.loading_indicator.hide()
            
        # Обновляем выравнивание в зависимости от наличия текста и фокуса
        self._update_alignment_on_text_change()
            
    def _update_alignment_on_text_change(self):
        """Обновление выравнивания при изменении текста"""
        # Always use left alignment regardless of focus state
        self.setAlignment(Qt.AlignmentFlag.AlignLeft)
        
    def _show_results(self):
        """Показывает панель результатов с начальным состоянием"""
        # Очищаем список результатов
        self.search_results.clear()
        
        search_text = self.text().strip()
        if not search_text:
            # При пустом запросе показываем подсказку
            self.search_results.add_info_result("Enter text to search")
        else:
            # При любой длине запроса показываем индикатор загрузки
            self.search_results.add_info_result("Searching...")
        
        # Устанавливаем флаг видимости
        self._results_visible = True
        
        # Обновляем позицию и показываем результаты
        self.update_controls_position()
        
        # Показываем результаты
        self.results.show()
        
        # Запускаем таймер обновления позиции
        self._position_update_timer.start()
        
        # Обновляем стиль QLineEdit при отображении результатов
        self.apply_results_style()
    
        
    def _hide_results(self):
        """Скрывает результаты поиска"""
        if self._results_visible:
            self.results.hide()
            self._results_visible = False
            self._position_update_timer.stop()
            
            # Восстанавливаем стандартный стиль QLineEdit
            self.apply_normal_style()
            
            # Обновляем выравнивание после скрытия результатов
            self._update_alignment_on_text_change()
    
    def _delayed_search(self):
        """Запуск отложенного поиска"""
        search_text = self.text().strip()
        if not search_text:
            self._hide_results()
            return
        
        self.update_search_results()
        
    def _cancel_current_search(self):
        """Отмена текущего поиска"""
        if self._current_worker:
            self._current_worker.cancel()
            self._current_worker = None
        
    def set_workspace_path(self, path):
        """Устанавливает путь к рабочей директории для поиска"""
        if os.path.isdir(path):
            self._workspace_path = path
            print(f"SearchBox: Workspace path set to {path}")
        else:
            print(f"SearchBox: Invalid workspace path: {path}")
        
    def update_search_results(self):
        """Запуск поиска файлов"""
        search_text = self.text().strip()
        if not search_text:
            return
            
        # Отменяем предыдущий поиск
        self._cancel_current_search()
        
        # Сообщаем о начале поиска
        self.searchStarted.emit()
        
        # Очищаем и показываем панель результатов
        self.search_results.clear()
        self.search_results.add_info_result("Searching...")
        self._show_results()
        
        # Показываем индикатор загрузки
        self.loading_indicator.show()
        
        # Step 1: Use stored workspace path if it's valid
        search_path = ""
        if self._workspace_path and os.path.isdir(self._workspace_path):
            search_path = self._workspace_path
            print(f"SearchBox: Using stored workspace path: {self._workspace_path}")
        else:
            # Step 2: Try to find workspace path through MainWindow
            main_window = self.get_main_window()
            
            if main_window and hasattr(main_window, 'workspace_path') and main_window.workspace_path:
                search_path = main_window.workspace_path
                if not os.path.isdir(search_path):
                    search_path = ""
                    print(f"SearchBox: Invalid workspace path from MainWindow: {main_window.workspace_path}")
                else:
                    # Store valid path for future use
                    self._workspace_path = search_path
                    print(f"SearchBox: Found valid workspace path from MainWindow: {search_path}")
        
        # Check if we have a valid search path
        if not search_path:
            # No valid workspace path found
            self.search_results.clear()
            self.search_results.add_info_result("No folder opened. Open a folder first for search results.")
            self.loading_indicator.hide()
            print("SearchBox: No valid workspace path found for search")
            return
        
        # Ensure the folder name is displayed in the search results
        folder_name = os.path.basename(search_path)
        print(f"SearchBox: Searching in folder: {folder_name} ({search_path})")
        
        # Create and start the search worker
        worker = self.SearchWorker(search_text, search_path)
        worker.signals.started.connect(self._on_search_started)
        worker.signals.progress.connect(self._on_search_progress)
        worker.signals.finished.connect(self._on_search_finished)
        worker.signals.error.connect(self._on_search_error)
        worker.signals.cancelled.connect(self._on_search_cancelled)
        
        # Save reference to current worker
        self._current_worker = worker
        self._search_id += 1
        
        # Start the search
        self._thread_pool.start(worker)
        
    def _on_search_started(self):
        pass
        
    def _on_search_progress(self, results, has_more):
        """Обработчик прогресса поиска"""
        # Проверяем, что текущий поиск все еще актуален
        search_text = self.text().strip()
        if not search_text:
            self._hide_results()
            return
            
        # Если есть результаты, обновляем список
        self._update_results_list(results, has_more)
        
    def _on_search_finished(self, results):
        """Обработчик завершения поиска"""
        # Запускаем таймер для отложенного скрытия индикатора загрузки
        self._loading_hide_timer.start()
        
        # Проверяем, что текущий поиск все еще актуален
        search_text = self.text().strip()
        if not search_text:
            self._hide_results()
            return
            
        # Обновляем список результатов
        self._update_results_list(results, False)
        
        # Уведомляем о завершении поиска и количестве найденных результатов
        self.searchFinished.emit(len(results))
        
        # Сбрасываем ссылку на воркер
        self._current_worker = None
        
    def _on_search_error(self, error_msg):
        """Обработчик ошибки поиска"""
        # Запускаем таймер для отложенного скрытия индикатора загрузки
        self._loading_hide_timer.start()
        
        # Добавляем сообщение об ошибке
        self.search_results.clear()
        # Удаляем заголовок для согласованности с остальной частью интерфейса
        # self.search_results.add_header("Поиск")
        self.search_results.add_info_result(f"Error: {error_msg}")
        
        # Уведомляем о завершении поиска с ошибкой (0 результатов)
        self.searchFinished.emit(0)
        
        # Сбрасываем ссылку на воркер
        self._current_worker = None
        
    def _on_search_cancelled(self):
        """Обработчик отмены поиска"""
        # Скрываем индикатор загрузки с задержкой, если нет нового поиска
        if not self._current_worker:
            self._loading_hide_timer.start()
    
    def _update_results_list(self, results, has_more):
        """Обновление списка результатов"""
        self.search_results.clear()
        
        # Получаем путь к текущей рабочей директории для относительных путей
        workspace_path = None
        main_window = self.get_main_window()
        
        if main_window and hasattr(main_window, 'workspace_path'):
            workspace_path = main_window.workspace_path
        elif hasattr(self.window(), 'workspace_path'):
            workspace_path = self.window().workspace_path
            
        # Добавляем заголовок с информацией о папке поиска
        if workspace_path:
            folder_name = os.path.basename(workspace_path)
            if len(results) > 0:
                # More concise header format that should fit better
                header_text = f"{len(results)} files found"
                self.search_results.add_header(header_text)
        
        if results:
            # Добавляем результаты в список
            for file_path in results:
                file_name = os.path.basename(file_path)
                relative_path = os.path.dirname(file_path)
                
                # Преобразуем абсолютный путь в относительный, если это проектная директория
                if workspace_path and relative_path.startswith(workspace_path):
                    # Получаем относительный путь от корня проекта
                    relative_path = os.path.relpath(relative_path, workspace_path)
                    if relative_path == '.':
                        relative_path = ''
                    else:
                        # Заменяем слеши на правильные для ОС
                        relative_path = relative_path.replace('\\', '/')
                
                self.search_results.add_file_result(file_name, relative_path, file_path)
            
            # Если есть еще результаты, добавляем информацию
            if has_more:
                self.search_results.add_info_result("Loading...")
        else:
            self.search_results.add_info_result("No results")
    
    def eventFilter(self, obj, event):
        """Обработка событий для корректной работы с фокусом"""
        if obj == self.search_results:
            if event.type() == QEvent.Type.KeyPress:
                # Обработка клавиш в списке результатов
                key = event.key()
                
                if key == Qt.Key.Key_Escape:
                    # Закрываем список результатов по Escape
                    self._hide_results()
                    self.setFocus()
                    return True
                    
                elif key in [Qt.Key.Key_Return, Qt.Key.Key_Enter]:
                    # Открываем выбранный файл по Enter
                    current_item = self.search_results.currentItem()
                    if current_item and current_item.data(Qt.ItemDataRole.UserRole):
                        self.on_result_clicked(current_item)
                        return True
                        
                elif key == Qt.Key.Key_Up and self.search_results.currentRow() == 0:
                    # Возвращаем фокус в поле ввода при нажатии Up в начале списка
                    self._suppress_focus_out = True
                    self.setFocus()
                    self._suppress_focus_out = False
                    return True
                    
                elif key == Qt.Key.Key_Tab:
                    # По Tab возвращаем фокус в поле ввода
                    self._suppress_focus_out = True
                    self.setFocus()
                    self._suppress_focus_out = False
                    return True
                    
            elif event.type() == QEvent.Type.FocusIn:
                # Отмечаем, что фокус находится в результатах
                self._focus_in_results = True
                # Прерываем таймер скрытия, если он запущен
                if self._hide_timer.isActive():
                    self._hide_timer.stop()
                return False
                
            elif event.type() == QEvent.Type.FocusOut:
                # Отмечаем, что фокус покинул результаты
                self._focus_in_results = False
                
                # Только если не происходит переход фокуса на поле поиска, запускаем таймер скрытия
                if not self._focus_transition and not self.hasFocus():
                    self._hide_timer.start()
                return False
                
        # Обработка клика вне результатов
        elif event.type() == QEvent.Type.MouseButtonPress and self._results_visible:
            # Получаем виджет под курсором
            pos = event.globalPosition().toPoint()
            widget_under_cursor = QApplication.widgetAt(pos)
            
            # Если клик не по полю ввода и не по результатам, скрываем результаты
            if widget_under_cursor != self and not self.results.isAncestorOf(widget_under_cursor):
                self._hide_results()
        
        # Обработка перемещения и изменения размера родительского окна
        elif obj == self.window():
            if event.type() == QEvent.Type.Move and self._results_visible:
                self.update_controls_position()
            elif event.type() == QEvent.Type.Resize:
                # Обновляем позицию при изменении размера окна
                self.update_controls_position()
                
                # При изменении размера окна, адаптируем ширину поля поиска
                # Это будет работать благодаря установленной QSizePolicy.Expanding
        
        return super().eventFilter(obj, event)
        
    def keyPressEvent(self, event):
        """Обработка клавиш в поле ввода для навигации"""
        if event.key() == Qt.Key.Key_Escape:
            if self._results_visible:
                # Если открыты результаты, сначала закрываем их
                self._hide_results()
                return
        elif event.key() == Qt.Key.Key_Down and self._results_visible:
            # Переводим фокус на список результатов
            if self.search_results.count() > 0:
                # Временно запрещаем обработку потери фокуса
                self._suppress_focus_out = True
                self.search_results.setFocus()
                self.search_results.setCurrentRow(0)
                self._suppress_focus_out = False
                return
        elif event.key() == Qt.Key.Key_Tab and self._results_visible:
            # Tab также переводит фокус на результаты
            if self.search_results.count() > 0:
                self._suppress_focus_out = True
                self.search_results.setFocus()
                self.search_results.setCurrentRow(0)
                self._suppress_focus_out = False
                return
                
        # Стандартная обработка клавиш
        super().keyPressEvent(event)
        
    def on_result_clicked(self, item):
        """Обработка клика по результату поиска"""
        # Проверяем, что это файловый результат
        if item.data(Qt.ItemDataRole.UserRole):
            file_path = item.data(Qt.ItemDataRole.UserRole)
            # Проверяем, что файл существует
            if os.path.isfile(file_path):
                # Находим главное окно (MainWindow)
                main_window = self.get_main_window()
                
                # Если главное окно найдено и имеет метод для открытия файла
                if main_window is not None and hasattr(main_window, 'open_file_at_position'):
                    main_window.open_file_at_position(file_path, 1, 0, 0)
                    print(f"Opening file: {file_path}")
                else:
                    # В качестве альтернативы эмитим сигнал
                    print(f"Using signal to open: {file_path}")
                    self.fileSelected.emit(file_path)
                
                # Всегда очищаем поле и скрываем результаты
                self.clear()
                self._hide_results()
    
    def get_main_window(self):
        """Найти экземпляр MainWindow"""
        # 1. First check if we have a stored workspace path we could use directly
        if self._workspace_path and os.path.isdir(self._workspace_path):
            # If we have a valid workspace path, we don't necessarily need the MainWindow
            # Just return None but log that we have a valid path
            print(f"SearchBox: Using stored workspace path: {self._workspace_path}")
            return None
        
        # 2. Try to find MainWindow through parent hierarchy
        parent = self.parent()
        while parent is not None:
            if parent.__class__.__name__ == "MainWindow":
                print(f"SearchBox: Found MainWindow via parent hierarchy: {parent.__class__.__name__}")
                return parent
            # Check if parent has contentWidget that might be MainWindow
            if hasattr(parent, 'contentWidget') and parent.contentWidget().__class__.__name__ == "MainWindow":
                print(f"SearchBox: Found MainWindow as contentWidget of {parent.__class__.__name__}")
                return parent.contentWidget()
            parent = parent.parent()
            
        # 3. Try to find through QApplication
        for widget in QApplication.topLevelWidgets():
            if widget.__class__.__name__ == "MainWindow":
                print(f"SearchBox: Found MainWindow via QApplication: {widget.__class__.__name__}")
                return widget
            # Check if widget has contentWidget or centralWidget that might be MainWindow
            if hasattr(widget, 'contentWidget') and widget.contentWidget().__class__.__name__ == "MainWindow":
                print(f"SearchBox: Found MainWindow as contentWidget in top-level widget")
                return widget.contentWidget()
            if hasattr(widget, 'centralWidget') and widget.centralWidget().__class__.__name__ == "MainWindow":
                print(f"SearchBox: Found MainWindow as centralWidget in top-level widget")
                return widget.centralWidget()
                
        # 4. Not found
        print("SearchBox: Failed to find MainWindow - no valid path available for search")
        return None

    def setPlaceholderText(self, text):
        """Override the placeholder text setting to ensure proper alignment"""
        super().setPlaceholderText(text)
        
        # Always use left alignment
        self.setAlignment(Qt.AlignmentFlag.AlignLeft)

    def apply_normal_style(self):
        """Применяем базовый стиль с полными границами"""
        self.setStyleSheet("""
            QLineEdit {
                background-color: #2a2a2a;
                border: 1px solid #454545;
                color: #cccccc;
                padding: 1px 8px;
                selection-background-color: #264f78;
                border-radius: 6px;
            }
            
            QLineEdit:focus {
                border-color: #454545;
                background-color: #303030;
            }
        """)
        
    def apply_results_style(self):
        """Применяем стиль для отображения результатов поиска без нижней границы"""
        self.setStyleSheet("""
            QLineEdit {
                background-color: #303030;
                border: 1px solid #454545;
                border-bottom: none;
                color: #e0e0e0;
                padding: 1px 8px;
                selection-background-color: #264f78;
                border-top-left-radius: 6px;
                border-top-right-radius: 6px;
                border-bottom-left-radius: 0px;
                border-bottom-right-radius: 0px;
            }
            
            QLineEdit:focus {
                border-color: #454545;
                background-color: #303030;
            }
        """)

    def _hide_loading_indicator(self):
        """Скрывает индикатор загрузки с задержкой"""
        self.loading_indicator.hide()

    def paintEvent(self, event):
        """Override paintEvent to properly display text with left alignment"""
        # Use default paintEvent behavior (respects left alignment)
        super().paintEvent(event)

class CustomSearchResults(QListWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        
        # Устанавливаем меньший размер иконки для всего списка
        self.setIconSize(QSize(16, 16))
        
        # Enable double-click handling
        self.setMouseTracking(True)
        
        # Настройки внешнего вида
        self.setStyleSheet("""
            QListWidget {
                background-color: #303030;
                color: #cccccc;
                selection-background-color: #04648c;
                selection-color: #ffffff;
                outline: none;
                padding: 2px 0px;
                border: 1px solid #454545;
                border-top: none;
                border-bottom-left-radius: 6px;
                border-bottom-right-radius: 6px;
                font-size: 12px;
            }
            QListWidget::item {
                padding: 4px 8px;
                border: none;
                min-height: 20px;
                margin: 2px 4px;
                border-radius: 3px;
            }
            QListWidget::item:first {
                margin-top: 4px;
            }
            QListWidget::item:last {
                margin-bottom: 4px;
            }
            QListWidget::item:hover {
                background-color: #04395e;
                border-radius: 3px;
            }
            QListWidget::item:selected {
                background-color: #04648c;
                border-radius: 3px;
            }
            
            /* Стили для вертикальной полосы прокрутки без границ */
            QScrollBar:vertical {
                background-color: transparent;
                width: 6px;
                margin: 4px 2px;
                border: none;
                border-radius: 3px;
            }
            
            QScrollBar::handle:vertical {
                background-color: #4a4a4a;
                min-height: 30px;
                border-radius: 3px;
                border: none;
            }
            
            QScrollBar::handle:vertical:hover {
                background-color: #5a5a5a;
                border: none;
            }
            
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0px;
                width: 0px;
                border: none;
                background: transparent;
            }
            
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
                background: transparent;
                border: none;
            }
            
            /* Стили для горизонтальной полосы прокрутки без границ */
            QScrollBar:horizontal {
                background-color: transparent;
                height: 6px;
                margin: 2px 4px;
                border: none;
                border-radius: 3px;
            }
            
            QScrollBar::handle:horizontal {
                background-color: #4a4a4a;
                min-width: 30px;
                border-radius: 3px;
                border: none;
            }
            
            QScrollBar::handle:horizontal:hover {
                background-color: #5a5a5a;
                border: none;
            }
            
            QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
                height: 0px;
                width: 0px;
                border: none;
                background: transparent;
            }
            
            QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {
                background: transparent;
                border: none;
            }
        """)
        
        # Настройки размеров
        self.setMaximumHeight(400)
        self.setMinimumWidth(200)
        self.setUniformItemSizes(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        # Включаем вертикальную полосу прокрутки только при необходимости
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        
    def add_header(self, title):
        """Добавление заголовка в список результатов"""
        item = QListWidgetItem(title)
        item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEnabled)  # Неактивный элемент
        item.setBackground(QColor("#2d2d2d"))
        font = self.font()
        font.setBold(True)
        item.setFont(font)
        
        # Enable text wrapping and adjust sizing
        item.setTextAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        # Make sure the item takes the full width and has proper height
        item.setSizeHint(QSize(self.width() - 20, 30))
        
        # Set data for tooltip to show full text on hover
        item.setToolTip(title)
        
        self.addItem(item)
        
    def add_file_result(self, file_name, relative_path, full_path):
        """Добавление результата поиска файла"""
        # Если есть относительный путь, добавляем его к имени файла с явными пробелами
        display_text = file_name
        if relative_path:
            display_text = f"{file_name} — {relative_path}"
            
        item = QListWidgetItem(display_text)
        
        # Хранение полного пути в данных элемента
        item.setData(Qt.ItemDataRole.UserRole, full_path)
        item.setToolTip(full_path)
        
        # Храним имя файла отдельно для поиска
        item.setData(Qt.ItemDataRole.UserRole + 2, file_name)
            
        # Значок файла в зависимости от расширения
        try:
            file_info = QFileInfo(full_path)
            icon = QFileIconProvider().icon(file_info)
            item.setIcon(icon)
        except:
            # Используем стандартный значок файла
            item.setIcon(QFileIconProvider().icon(QFileIconProvider.IconType.File))
        
        self.addItem(item)
        
    def add_info_result(self, text):
        """Добавление информационного сообщения"""
        item = QListWidgetItem(text)
        item.setForeground(QColor("#888888"))
        item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsSelectable)
        self.addItem(item)
        
    def paintEvent(self, event):
        super().paintEvent(event)
        
    def keyPressEvent(self, event):
        """Переопределяем обработку клавиш для навигации"""
        # Базовая обработка для других клавиш
        super().keyPressEvent(event)
        
    def mousePressEvent(self, event):
        """Обработка клика мышью по элементам списка"""
        super().mousePressEvent(event)
        
        # Получаем индекс элемента под курсором
        item = self.itemAt(event.position().toPoint())
        if item and item.data(Qt.ItemDataRole.UserRole) and event.button() == Qt.MouseButton.LeftButton:
            # Выбираем элемент
            self.setCurrentItem(item)
                
            # Эмитим сигнал клика для обработки немедленно, не ожидая двойного клика
            self.itemClicked.emit(item)
        
    def mouseDoubleClickEvent(self, event):
        """Обработка двойного клика мыши"""
        super().mouseDoubleClickEvent(event)
                
        # Получаем элемент под курсором при двойном клике
        item = self.itemAt(event.position().toPoint())
        if item and item.data(Qt.ItemDataRole.UserRole) and event.button() == Qt.MouseButton.LeftButton:
            # Эмитим сигнал двойного клика
            self.itemDoubleClicked.emit(item)
            
            # Для уверенности что обработка происходит, также эмитим обычный клик
            self.itemClicked.emit(item) 