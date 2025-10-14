import os
import sys
from PyQt6.QtWidgets import *
from PyQt6.QtCore import *
from PyQt6.QtGui import *
from PyQt6.QtGui import QMouseEvent  # Explicitly import QMouseEvent

# Import the StyleMenu
from ui.style_menu import StyleMenu

# Shared tree view style with VS Code-like arrows and spacing
VS_CODE_TREE_STYLE = """
    QTreeWidget {
                background-color: #1e1e1e;
                border: none;
                outline: none;
                color: #cccccc;
            }
            QTreeWidget::item {
                height: 22px;
                padding-left: 2px;
            }
            QTreeWidget::item:hover {
                background-color: #2a2d2e;
            }
            QTreeWidget::item:selected {
                background-color: #37373d;
                color: #ffffff;
            }
"""

class CustomFileSystemModel(QStandardItemModel):
    """Custom file system model that mimics VS Code's explorer behavior"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.root_path = ""
        self.icon_provider = QFileIconProvider()
        self.filter_text = ""
        self.excluded_patterns = [""]
        self.setHorizontalHeaderLabels(["Name"])
        
        # Создаем файловый наблюдатель для автоматического обновления
        self.file_watcher = QFileSystemWatcher(self)
        self.file_watcher.directoryChanged.connect(self.handle_directory_changed)
        self.watched_dirs = set()
        
    def set_root_path(self, path):
        """Set the root path and refresh the model"""
        self.root_path = path
        self.refresh()
        
        # Настраиваем наблюдение за корневой директорией
        self.setup_watchers(path)
        
    def setup_watchers(self, root_path):
        """Настройка наблюдателей для корневой директории и поддиректорий"""
        # Очистим все предыдущие наблюдатели
        if self.watched_dirs:
            self.file_watcher.removePaths(list(self.watched_dirs))
            self.watched_dirs.clear()
            
        # Добавляем наблюдение за корневой директорией
        if os.path.exists(root_path) and os.path.isdir(root_path):
            self.file_watcher.addPath(root_path)
            self.watched_dirs.add(root_path)
            
            # Добавляем наблюдение за поддиректориями (первый уровень)
            # Не загружаем все поддиректории, а только основные для снижения нагрузки
            try:
                for entry in os.listdir(root_path):
                    full_path = os.path.join(root_path, entry)
                    if os.path.isdir(full_path) and not self._is_excluded(entry):
                        # Не наблюдаем за слишком большим количеством директорий сразу
                        # Только за корневой и первым уровнем
                        self.file_watcher.addPath(full_path)
                        self.watched_dirs.add(full_path)
            except (PermissionError, FileNotFoundError) as e:
                print(f"Error setting up watchers: {e}")
                
    def remove_watchers(self):
        """Remove all file watchers to free resources"""
        if self.watched_dirs:
            try:
                self.file_watcher.removePaths(list(self.watched_dirs))
            except Exception as e:
                print(f"Error removing watchers: {e}")
            self.watched_dirs.clear()
            
    def handle_directory_changed(self, path):
        """Обработка изменений в директории"""
     
        
        # Если изменена корневая директория, обновляем всю модель
        if path == self.root_path:
            self.refresh()
            return
            
        # Если директория была удалена, прекращаем ее отслеживание
        if not os.path.exists(path):
            if path in self.watched_dirs:
                try:
                    self.file_watcher.removePath(path)
                    self.watched_dirs.remove(path)
                except Exception as e:
                    print(f"Error removing watcher for {path}: {e}")
            
            # Обновляем родительскую директорию
            parent_dir = os.path.dirname(path)
            if parent_dir in self.watched_dirs:
                # Находим индекс родительской директории
                parent_index = self.get_index_for_path(parent_dir)
                if parent_index.isValid():
                    parent_item = self.itemFromIndex(parent_index)
                    if parent_item:
                        parent_item.removeRows(0, parent_item.rowCount())
                        self._populate_directory(parent_dir, parent_item)
                else:
                    self.refresh()  # Если не нашли родителя, обновляем всё
            return
            
        # Ищем индекс соответствующей директории
        dir_index = self.get_index_for_path(path)
        if dir_index.isValid():
            # Получаем элемент для обновления
            dir_item = self.itemFromIndex(dir_index)
            if dir_item:
                # Сохраняем состояние развернутости поддиректорий
                expanded_paths = []
                self._save_expanded_state(dir_index, expanded_paths)
                
                # Очищаем и перезагружаем содержимое только этой директории
                dir_item.removeRows(0, dir_item.rowCount())
                self._populate_directory(path, dir_item)
                
                # Восстанавливаем состояние развернутости
                self._restore_expanded_state(expanded_paths)
        else:
            # Если не нашли индекс, обновляем родительскую директорию
            parent_dir = os.path.dirname(path)
            if parent_dir == path:  # Избегаем рекурсии для корня
                self.refresh()
                return
                
            parent_index = self.get_index_for_path(parent_dir)
            if parent_index.isValid():
                parent_item = self.itemFromIndex(parent_index)
                if parent_item:
                    parent_item.removeRows(0, parent_item.rowCount())
                    self._populate_directory(parent_dir, parent_item)
            else:
                # Если не нашли родителя, обновляем всю модель
                self.refresh()
                
    def _save_expanded_state(self, parent_index, expanded_paths):
        """Сохраняет пути к развернутым директориям"""
        tree_view = None
        
        # Находим дерево, к которому привязана модель
        for widget in QApplication.topLevelWidgets():
            for child in widget.findChildren(QTreeView):
                if child.model() == self:
                    tree_view = child
                    break
            if tree_view:
                break
                
        if not tree_view:
            return
            
        # Проходим по всем потомкам и сохраняем пути развернутых директорий
        for row in range(self.rowCount(parent_index)):
            child_index = self.index(row, 0, parent_index)
            if child_index.isValid():
                child_path = self.filePath(child_index)
                if tree_view.isExpanded(child_index):
                    expanded_paths.append(child_path)
                    # Рекурсивно обрабатываем поддиректории
                    self._save_expanded_state(child_index, expanded_paths)
                    
    def _restore_expanded_state(self, expanded_paths):
        """Восстанавливает развернутое состояние директорий"""
        if not expanded_paths:
            return
            
        tree_view = None
        
        # Находим дерево, к которому привязана модель
        for widget in QApplication.topLevelWidgets():
            for child in widget.findChildren(QTreeView):
                if child.model() == self:
                    tree_view = child
                    break
            if tree_view:
                break
                
        if not tree_view:
            return
            
        # Разворачиваем сохраненные директории
        for path in expanded_paths:
            index = self.get_index_for_path(path)
            if index.isValid():
                tree_view.expand(index)
        
    def add_watcher_for_directory(self, path):
        """Добавляет слежение за новой директорией"""
        # Ограничиваем количество отслеживаемых директорий,
        # чтобы не создавать слишком много наблюдателей
        if path not in self.watched_dirs and os.path.isdir(path):
            # Проверяем, не превышено ли разумное количество наблюдателей
            if len(self.watched_dirs) < 100:  # Ограничиваем количество наблюдателей
                try:
                    self.file_watcher.addPath(path)
                    self.watched_dirs.add(path)
                except Exception as e:
                    print(f"Error adding watcher for {path}: {e}")
            
    def _populate_directory(self, path, parent_item):
        """Populate the model with items from the directory"""
        dir_items = []
        file_items = []
        
        try:
            entries = os.listdir(path)
            for entry in sorted(entries):
                # Skip excluded patterns
                if self._is_excluded(entry):
                    continue
                    
                full_path = os.path.join(path, entry)
                
                # Skip if filtered
                if self.filter_text and self.filter_text.lower() not in entry.lower():
                    continue
                    
                # Create item
                item = QStandardItem(entry)
                item.setData(full_path, Qt.ItemDataRole.UserRole)
                
                # Separate items based on whether they are directories or files
                if os.path.isdir(full_path):
                    # No icon for folders
                    dir_items.append(item)
                    
                    # Добавляем новую директорию в наблюдатель
                    self.add_watcher_for_directory(full_path)
                else:
                    # Set system icon for files only
                    file_info = QFileInfo(full_path)
                    icon = self.icon_provider.icon(file_info)
                    item.setIcon(icon)
                    file_items.append(item)
                    
            # Add directories first, then files (VS Code style)
            for item in dir_items:
                parent_item.appendRow(item)
                
                # Add a dummy child item to show the expand arrow
                try:
                    full_path = item.data(Qt.ItemDataRole.UserRole)
                    if os.path.isdir(full_path) and len(os.listdir(full_path)) > 0:
                        dummy = QStandardItem("Loading...")
                        item.appendRow(dummy)
                except:
                    pass
                
            # Then add files
            for item in file_items:
                parent_item.appendRow(item)
                
        except (PermissionError, FileNotFoundError) as e:
            print(f"Error accessing {path}: {e}")
        
    def refresh(self):
        """Refresh the model content"""
        self.clear()
        self.setHorizontalHeaderLabels(["Name"])
        
        if not self.root_path or not os.path.exists(self.root_path):
            return
            
        root_item = self.invisibleRootItem()
        
        # Only load the top-level directories and files
        try:
            entries = os.listdir(self.root_path)
            
            # First, add directories
            for entry in sorted(entries):
                # Skip excluded patterns
                if self._is_excluded(entry):
                    continue
                    
                full_path = os.path.join(self.root_path, entry)
                
                # Skip if filtered
                if self.filter_text and self.filter_text.lower() not in entry.lower():
                    continue
                    
                # Create item
                item = QStandardItem(entry)
                item.setData(full_path, Qt.ItemDataRole.UserRole)
                
                if os.path.isdir(full_path):
                    # For directories, add to the model directly
                    root_item.appendRow(item)
                    
                    # Add a dummy child item to show the expand arrow
                    try:
                        if os.path.exists(full_path) and len(os.listdir(full_path)) > 0:
                            dummy = QStandardItem("Loading...")
                            item.appendRow(dummy)
                    except (PermissionError, FileNotFoundError, OSError) as e:
                        print(f"Error checking directory {full_path}: {e}")
            
            # Then add files
            for entry in sorted(entries):
                # Skip excluded patterns
                if self._is_excluded(entry):
                    continue
                    
                full_path = os.path.join(self.root_path, entry)
                
                # Skip if filtered
                if self.filter_text and self.filter_text.lower() not in entry.lower():
                    continue
                    
                # Only process files in this second pass
                if not os.path.isdir(full_path):
                    # Create item
                    item = QStandardItem(entry)
                    item.setData(full_path, Qt.ItemDataRole.UserRole)
                    
                    # Set system icon for files
                    file_info = QFileInfo(full_path)
                    icon = self.icon_provider.icon(file_info)
                    item.setIcon(icon)
                    
                    # Add to model
                    root_item.appendRow(item)
                
        except (PermissionError, FileNotFoundError, OSError) as e:
            print(f"Error accessing {self.root_path}: {e}")
            
    def _is_excluded(self, name):
        """Check if a file/directory should be excluded"""
        for pattern in self.excluded_patterns:
            if pattern.startswith("*"):
                # Handle wildcard patterns
                if name.endswith(pattern[1:]):
                    return True
            elif pattern == name:
                return True
        return False
        
    def set_filter(self, text):
        """Set filter text and refresh"""
        self.filter_text = text
        self.refresh()
        
    def filePath(self, index):
        """Get the full file path for the given index"""
        if not index.isValid():
            return ""
            
        item = self.itemFromIndex(index)
        if item:
            return item.data(Qt.ItemDataRole.UserRole)
        return ""
        
    def fileIcon(self, index):
        """Get the icon for the given index"""
        if not index.isValid():
            return QIcon()
            
        item = self.itemFromIndex(index)
        if item:
            return item.icon()
        return QIcon()
        
    def rootPath(self):
        """Get the root path"""
        return self.root_path
        
    def get_index_for_path(self, path):
        """Find the index for a given path"""
        if not path or not self.root_path:
            return QModelIndex()
            
        # Recursively search for the path
        def find_path(parent_index, remaining_path):
            for row in range(self.rowCount(parent_index)):
                # Use the parent class's index method explicitly with all required parameters
                # to avoid confusion with our overridden method
                idx = QStandardItemModel.index(self, row, 0, parent_index)
                item_path = self.filePath(idx)
                
                if item_path == remaining_path:
                    return idx
                    
                if os.path.isdir(item_path) and remaining_path.startswith(item_path):
                    result = find_path(idx, remaining_path)
                    if result.isValid():
                        return result
                        
            return QModelIndex()
            
        return find_path(QModelIndex(), path)

class OpenEditorsModel(QStandardItemModel):
    """Model for tracking open editors"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setHorizontalHeaderLabels(["Open Editors"])
        self.icon_provider = QFileIconProvider()
        
    def add_editor(self, file_path, is_modified=False):
        """Add an editor to the model"""
        # Check if already exists
        for row in range(self.rowCount()):
            item = self.item(row, 0)
            if item and item.data(Qt.ItemDataRole.UserRole) == file_path:
                # Update modified status
                self._set_item_modified(item, is_modified)
                return
                
        # Create new item
        if file_path.startswith("untitled:"):
            # Handle untitled files
            name = file_path.split(":", 1)[1]  # Extract "Untitled-X" part
            item = QStandardItem(name)
            item.setData(file_path, Qt.ItemDataRole.UserRole)
            # Use document icon for untitled files
            item.setIcon(QIcon("resources/assets/dark/document.svg"))
        else:
            # Regular files
            name = os.path.basename(file_path)
            item = QStandardItem(name)
            item.setData(file_path, Qt.ItemDataRole.UserRole)
        
        # Set system icon only for files, not for folders
        if file_path and os.path.isfile(file_path):
            file_info = QFileInfo(file_path)
            icon = self.icon_provider.icon(file_info)
            item.setIcon(icon)
            
        # Mark as modified if needed
        self._set_item_modified(item, is_modified)
        
        # Add to model
        self.appendRow(item)
        
    def remove_editor(self, file_path):
        """Remove an editor from the model"""
        for row in range(self.rowCount()):
            item = self.item(row, 0)
            if item and item.data(Qt.ItemDataRole.UserRole) == file_path:
                self.removeRow(row)
                break
                
    def update_editor_status(self, file_path, is_modified):
        """Update the modified status of an editor"""
        for row in range(self.rowCount()):
            item = self.item(row, 0)
            if item and item.data(Qt.ItemDataRole.UserRole) == file_path:
                self._set_item_modified(item, is_modified)
                break
                
    def _set_item_modified(self, item, is_modified):
        """Set the modified indicator for an item"""
        file_path = item.data(Qt.ItemDataRole.UserRole)
        if file_path.startswith("untitled:"):
            # For untitled files, use the name directly from the virtual path
            name = file_path.split(":", 1)[1]
        else:
            # For regular files, get the basename
            name = os.path.basename(file_path)
            
        if is_modified:
            item.setText(name + " •")
            item.setForeground(QColor("#CCCCCC"))  # Brighter text for modified files
        else:
            item.setText(name)
            item.setForeground(QColor("#BBBBBB"))  # Normal text

class SectionHeader(QWidget):
    """VS Code-like section header"""
    
    clicked = pyqtSignal()
    buttons_visibility_changed = pyqtSignal(bool)  # Signal when buttons visibility changes
    
    def __init__(self, title, parent=None, with_buttons=False, expanded=True):
        super().__init__(parent)
        self.expanded = expanded
        self.setMinimumHeight(22)
        self.setMaximumHeight(22)
        
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 4, 0)  # Уменьшаем левый отступ до 0
        layout.setSpacing(2)
        
        # Добавляем небольшой отступ слева перед иконкой
        spacer_left = QSpacerItem(4, 1, QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Minimum)
        layout.addItem(spacer_left)
        
        # Expand/collapse icon
        self.expand_btn = QPushButton()
        self.expand_btn.setIcon(QIcon("resources/assets/dark/chevron-down.svg" if self.expanded 
            else "resources/assets/dark/chevron-right.svg"))
        self.expand_btn.setFlat(True)
        self.expand_btn.setFixedSize(16, 16)
        self.expand_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.expand_btn.clicked.connect(self.toggle_expanded)
        layout.addWidget(self.expand_btn)
        
        # Title
        self.title_label = QLabel(title)
        font = QFont()
        font.setPointSize(8)  # Smaller font size like in VS Code
        self.title_label.setFont(font)
        self.title_label.setStyleSheet("color: #cccccc; font-weight: bold; text-transform: uppercase;  ")
        layout.addWidget(self.title_label)
        
        # Add stretch to push buttons to the right
        layout.addStretch(1)
        
        # Create action buttons (but they might be hidden initially)
        self.action_buttons = []
        
        # Optional action buttons
        if with_buttons:
            # New file button
            self.new_file_btn = QPushButton()
            self.new_file_btn.setIcon(QIcon("resources/assets/dark/new-file.svg"))
            self.new_file_btn.setFlat(True)
            self.new_file_btn.setFixedSize(16, 16)
            self.new_file_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            self.new_file_btn.setToolTip("New File")
            layout.addWidget(self.new_file_btn)
            self.action_buttons.append(self.new_file_btn)
            
            # New folder button
            self.new_folder_btn = QPushButton()
            self.new_folder_btn.setIcon(QIcon("resources/assets/dark/new-folder.svg"))
            self.new_folder_btn.setFlat(True)
            self.new_folder_btn.setFixedSize(16, 16)
            self.new_folder_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            self.new_folder_btn.setToolTip("New Folder")
            layout.addWidget(self.new_folder_btn)
            self.action_buttons.append(self.new_folder_btn)
            
            # Refresh button
            self.refresh_btn = QPushButton()
            self.refresh_btn.setIcon(QIcon("resources/assets/dark/refresh.svg"))
            self.refresh_btn.setFlat(True)
            self.refresh_btn.setFixedSize(16, 16)
            self.refresh_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            self.refresh_btn.setToolTip("Refresh Explorer")
            layout.addWidget(self.refresh_btn)
            self.action_buttons.append(self.refresh_btn)
            
            # Collapse button
            self.collapse_btn = QPushButton()
            self.collapse_btn.setIcon(QIcon("resources/assets/dark/collapse-all.svg"))
            self.collapse_btn.setFlat(True)
            self.collapse_btn.setFixedSize(16, 16)
            self.collapse_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            self.collapse_btn.setToolTip("Collapse All")
            layout.addWidget(self.collapse_btn)
            self.action_buttons.append(self.collapse_btn)
            
            # Explicitly hide all buttons immediately after creating them
            for button in self.action_buttons:
                button.setVisible(False)
        
        # Style
        self.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                border: none;
            }
            QPushButton:hover {
                background-color: rgba(90, 93, 94, 0.31);
                border-radius: 3px;
            }
            SectionHeader {
                background-color: #1e1e1e;
            }
        """)
        
        # Enable mouse tracking and make the whole header clickable
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        
    def set_buttons_visible(self, visible):
        """Show or hide the action buttons"""
        current_visibility = self.action_buttons and self.action_buttons[0].isVisible()
        
        # Only update if visibility changes
        if current_visibility != visible:
            for button in self.action_buttons:
                button.setVisible(visible)
            
            # Emit signal that buttons visibility has changed
            self.buttons_visibility_changed.emit(visible)
            
    # Обрабатываем клик по всей области заголовка
    def mousePressEvent(self, event):
        """Handle click on the header area"""
        if event.button() == Qt.MouseButton.LeftButton:
            # При клике по любой части заголовка (кроме кнопок) вызываем сворачивание/разворачивание
            # Проверяем, не происходит ли клик на кнопке действий
            for button in self.action_buttons:
                if button.isVisible() and button.geometry().contains(event.pos()):
                    # Если клик на кнопке, не обрабатываем его здесь
                    return super().mousePressEvent(event)
                    
            # Также пропускаем клик на кнопке сворачивания, так как она обрабатывается отдельно
            if self.expand_btn.geometry().contains(event.pos()):
                return super().mousePressEvent(event)
                
            # Для всех остальных случаев - вызываем переключение
            self.toggle_expanded()
            
        return super().mousePressEvent(event)
        
    def toggle_expanded(self):
        """Toggle the expanded state and emit signal"""
        self.expanded = not self.expanded
        self.expand_btn.setIcon(QIcon(
            "resources/assets/dark/chevron-down.svg" if self.expanded 
            else "resources/assets/dark/chevron-right.svg"
        ))
        self.clicked.emit()
        
    def set_expanded(self, expanded):
        """Directly set the expanded state without emitting signal"""
        if self.expanded != expanded:
            self.expanded = expanded
            self.expand_btn.setIcon(QIcon(
                "resources/assets/dark/chevron-down.svg" if self.expanded 
                else "resources/assets/dark/chevron-right.svg"
            ))
            
    def is_expanded(self):
        """Get the current expanded state"""
        return self.expanded

class TreeItemDelegate(QStyledItemDelegate):
    """Custom delegate to draw tree indicators and vertical lines manually"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.chevron_right = None
        self.chevron_down = None
        self.load_icons()
        self.indent_size = 24  # Should match indentation of the tree view
        self.line_color = QColor(63, 63, 70)  # VS Code style line color
        
    def load_icons(self):
        """Load icon images from resources"""
        try:
            # Try to load directly
            self.chevron_right = QIcon("resources/assets/dark/chevron-right.svg")
            self.chevron_down = QIcon("resources/assets/dark/chevron-down.svg")
            
            # If icons weren't loaded successfully, use fallback
            if self.chevron_right.isNull() or self.chevron_down.isNull():
                # Use system standard icons as fallback
                self.chevron_right = self.style().standardIcon(QStyle.StandardPixmap.SP_ArrowRight)
                self.chevron_down = self.style().standardIcon(QStyle.StandardPixmap.SP_ArrowDown)
        except:
            # Use Qt standard icons as fallback
            self.chevron_right = QApplication.style().standardIcon(QStyle.StandardPixmap.SP_ArrowRight)
            self.chevron_down = QApplication.style().standardIcon(QStyle.StandardPixmap.SP_ArrowDown)
            
    def paint(self, painter, option, index):
        """Custom paint method to draw branch indicators and vertical lines"""
        # Get the model
        model = index.model()
        
        # Calculate indicator rect for chevron (positioned before the item)
        indicator_rect = QRect(option.rect.x() - 16, option.rect.y() + 3, 16, 16)
        
        # First, draw the vertical guide lines for expanded folders
        if index.parent().isValid():
            self.draw_guides(painter, option, index, indicator_rect)
            
        # Then check if this item has children
        has_children = model.rowCount(index) > 0
        
        if has_children:
            # Determine if the branch is expanded
            is_expanded = option.widget.isExpanded(index) if hasattr(option.widget, 'isExpanded') else False
            
            # Draw the appropriate indicator
            if is_expanded:
                self.chevron_down.paint(painter, indicator_rect)
            else:
                self.chevron_right.paint(painter, indicator_rect)
        
        # Call the base class paint method to draw the item itself
        super().paint(painter, option, index)
    
    def draw_guides(self, painter, option, index, indicator_rect):
        """Draw vertical guide lines similar to VS Code"""
        # This method is now empty to remove all guide lines
        return
        
    def draw_ancestor_guides(self, painter, option, index, current_indent_level):
        """Draw guide lines for ancestor folders that have non-last children"""
        # This method is now empty to remove all guide lines
        return

class TreeStyle(QProxyStyle):
    """Custom style for trees that provides branch indicators"""
    
    def __init__(self, right_icon, down_icon):
        super().__init__()
        self.right_icon = right_icon
        self.down_icon = down_icon
        
    def drawPrimitive(self, element, option, painter, widget=None):
        """Draw custom branch indicators"""
        if element == QStyle.PrimitiveElement.PE_IndicatorBranch:
            # Check if this is a branch with children
            if (option.state & QStyle.StateFlag.State_Children):
                # Determine if expanded
                is_expanded = option.state & QStyle.StateFlag.State_Open
                
                # Define the rectangle for the indicator
                rect = option.rect
                
                # Draw the appropriate icon
                if is_expanded:
                    self.down_icon.paint(painter, rect)
                else:
                    self.right_icon.paint(painter, rect)
                return
                
        # For other elements, use the base style
        super().drawPrimitive(element, option, painter, widget)

class FolderContainer(QWidget):
    """Custom widget for folder container that shows/hides buttons on hover"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.header = None
        self.has_folder = False
        self.setMouseTracking(True)  # Enable mouse tracking
        
    def setHeader(self, header):
        """Set the header with buttons to control"""
        self.header = header
        # Ensure buttons are hidden when setting header
        if self.header and hasattr(self.header, 'set_buttons_visible'):
            self.header.set_buttons_visible(False)
        
    def setHasFolder(self, has_folder):
        """Set whether a folder is currently opened"""
        self.has_folder = has_folder
        
    def enterEvent(self, event):
        """Show buttons when mouse enters the container"""
        if self.has_folder and self.header and hasattr(self.header, 'set_buttons_visible'):
            self.header.set_buttons_visible(True)
        super().enterEvent(event)
        
    def leaveEvent(self, event):
        """Hide buttons when mouse leaves the container"""
        if self.header and hasattr(self.header, 'set_buttons_visible'):
            self.header.set_buttons_visible(False)
        super().leaveEvent(event)
        
    def mouseMoveEvent(self, event):
        """Track mouse movement to handle showing/hiding buttons"""
        # If mouse is over the container and a folder is open, show buttons
        if self.has_folder and self.header and hasattr(self.header, 'set_buttons_visible'):
            self.header.set_buttons_visible(True)
        super().mouseMoveEvent(event)

class EditorsContainer(QWidget):
    """Custom widget for editors container that shows/hides buttons on hover"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.header = None
        self.setMouseTracking(True)  # Enable mouse tracking
        
    def setHeader(self, header):
        """Set the header with buttons to control"""
        self.header = header
        # Ensure buttons are hidden when setting header
        if self.header and hasattr(self.header, 'set_buttons_visible'):
            self.header.set_buttons_visible(False)
        
    def enterEvent(self, event):
        """Show buttons when mouse enters the container"""
        if self.header and hasattr(self.header, 'set_buttons_visible'):
            self.header.set_buttons_visible(True)
        super().enterEvent(event)
        
    def leaveEvent(self, event):
        """Hide buttons when mouse leaves the container"""
        if self.header and hasattr(self.header, 'set_buttons_visible'):
            self.header.set_buttons_visible(False)
        super().leaveEvent(event)
        
    def mouseMoveEvent(self, event):
        """Track mouse movement to handle showing/hiding buttons"""
        if self.header and hasattr(self.header, 'set_buttons_visible'):
            self.header.set_buttons_visible(True)
        super().mouseMoveEvent(event)

class Explorer(QWidget):
    """VS Code-style explorer with multiple sections"""
    
    # Signals
    file_open_requested = pyqtSignal(str, int, int, int)  # file_path, line, column_start, column_end
    folder_set = pyqtSignal(str, str)  # folder_path, folder_name
    close_editor_requested = pyqtSignal(str)  # file_path to close
    new_untitled_requested = pyqtSignal()  # Signal to request a new untitled file
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.update_tree_styles()
        self.initUI()
        
        # Set up tree indicators after UI is initialized
        self.configure_tree_indicators()
        
        # Инициализация начального состояния и размеров секций
        self.initialize_section_states()
        
        # Store current folder path for dynamic title updates
        self.current_folder_path = ""
        
        # Flag to track if compact mode is active (when only Folders is visible)
        self.compact_mode = False
        
        # Store references to the folder buttons in compact mode
        self.compact_folder_buttons = []
    
    def save_all_editors(self):
        """Save all open editors"""
        # Find parent window
        main_window = self.window()
        
        # Check if the main window has a save_all method
        if hasattr(main_window, 'save_all') and callable(getattr(main_window, 'save_all')):
            main_window.save_all()
        else:
            print("Save all functionality not implemented in main window")
    
    def close_all_editors(self):
        """Close all open editors"""
        # Get all open editors from the model
        for row in range(self.editors_model.rowCount()):
            item = self.editors_model.item(row, 0)
            if item:
                file_path = item.data(Qt.ItemDataRole.UserRole)
                if file_path:
                    # Emit signal to close each file
                    self.close_editor_requested.emit(file_path)
        
        # Clear the model
        self.editors_model.removeRows(0, self.editors_model.rowCount())
        
    def initialize_section_states(self):
        """Устанавливает начальное состояние и размеры секций"""
        # Отключаем минимальную высоту для всех контейнеров
        section_containers = [
            self.editors_container,
            self.folder_container,
            self.outline_container,
            self.timeline_container
        ]
        
        section_headers = [
            self.editors_header,
            self.folder_header,
            self.outline_header,
            self.timeline_header
        ]
        
        # Сбрасываем ограничения высоты
        for container in section_containers:
            container.setMinimumHeight(0)
            container.setMaximumHeight(16777215)  # QWIDGETSIZE_MAX
        
        # Установить начальные размеры секций - пропорциональное распределение
        sizes = []
        for i, header in enumerate(section_headers):
            if header.is_expanded():
                # Для папок больше места
                if i == 1:  # Folders
                    sizes.append(300)
                else:
                    sizes.append(100)
            else:
                sizes.append(22)  # Свернутые секции - только заголовок
                # Set fixed height for collapsed sections
                section_containers[i].setFixedHeight(22)
                
        # Применяем размеры
        self.main_container.setSizes(sizes)
        
        # Устанавливаем корректное состояние видимости содержимого
        self.editors_tree.setVisible(self.editors_header.is_expanded())
        
        # Для папок особая логика
        has_folder = self.folder_container.has_folder if hasattr(self.folder_container, 'has_folder') else False
        if has_folder:
            self.folder_tree.setVisible(self.folder_header.is_expanded())
            self.no_folder_widget.setVisible(False)
        else:
            self.folder_tree.setVisible(False)
            self.no_folder_widget.setVisible(self.folder_header.is_expanded())
            
        # Для секции Outline
        if hasattr(self, 'outline_widget'):
            expanded = self.outline_header.is_expanded()
            self.outline_widget.setVisible(expanded)
            if expanded:
                self.outline_container.setMinimumHeight(100)
            else:
                self.outline_container.setFixedHeight(22)
                
            # Убедимся, что виджет имеет содержимое для отображения
            if self.outline_widget.layout() is None:
                layout = QVBoxLayout(self.outline_widget)
                layout.setContentsMargins(8, 8, 8, 8)
                placeholder = QLabel("No outline available for the current file.")
                placeholder.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
                placeholder.setStyleSheet("color: #888888;")
                layout.addWidget(placeholder)
                layout.addStretch(1)
            
        # Для секции Timeline
        if hasattr(self, 'timeline_widget'):
            expanded = self.timeline_header.is_expanded()
            self.timeline_widget.setVisible(expanded)
            if expanded:
                self.timeline_container.setMinimumHeight(100)
            else:
                self.timeline_container.setFixedHeight(22)
                
            # Убедимся, что виджет имеет содержимое для отображения
            if self.timeline_widget.layout() is None:
                layout = QVBoxLayout(self.timeline_widget)
                layout.setContentsMargins(8, 8, 8, 8)
                placeholder = QLabel("No timeline available for the current file.")
                placeholder.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
                placeholder.setStyleSheet("color: #888888;")
                layout.addWidget(placeholder)
                layout.addStretch(1)
        
    def configure_tree_indicators(self):
        """Explicitly configure tree branch indicators"""
        try:
            # Try to load icons
            right_icon = QIcon("resources/assets/dark/chevron-right.svg")
            down_icon = QIcon("resources/assets/dark/chevron-down.svg")
            
            # Check if icons loaded successfully
            if right_icon.isNull() or down_icon.isNull():
                print("Warning: Could not load chevron icons from resources")
                # Try with absolute path
                base_dir = os.path.dirname(os.path.abspath(__file__))
                right_path = os.path.join(base_dir, "resources/assets/dark/chevron-right.svg")
                down_path = os.path.join(base_dir, "resources/assets/dark/chevron-down.svg")
                right_icon = QIcon(right_path)
                down_icon = QIcon(down_path)
                
                # Check again
                if right_icon.isNull() or down_icon.isNull():
                    print(f"Still could not load icons from: {right_path}")
                    # Use system icons as fallback
                    style = QApplication.style()
                    right_icon = style.standardIcon(QStyle.StandardPixmap.SP_ArrowRight)
                    down_icon = style.standardIcon(QStyle.StandardPixmap.SP_ArrowDown)
            
            # Create a custom style with our icons
            tree_style = TreeStyle(right_icon, down_icon)
            
            # Apply the style to both trees
            self.folder_tree.setStyle(tree_style)
            self.editors_tree.setStyle(tree_style)
            
        except Exception as e:
            print(f"Error setting tree indicators: {e}")
            
    def update_tree_styles(self):
        """Updates the tree styles with absolute paths to resources"""
        global VS_CODE_TREE_STYLE
        
        # Get the application directory
        app_dir = os.path.dirname(os.path.abspath(__file__))
        
        # Replace relative paths with absolute paths
        chevron_right = os.path.join(app_dir, "resources/assets/dark/chevron-right.svg").replace("\\", "/")
        chevron_down = os.path.join(app_dir, "resources/assets/dark/chevron-down.svg").replace("\\", "/")
        
        # Update the global tree style with absolute paths
        VS_CODE_TREE_STYLE = VS_CODE_TREE_STYLE.replace(
            "url(:resources/assets/dark/chevron-right.svg), url(resources/assets/dark/chevron-right.svg)",
            f"url({chevron_right})"
        )
        VS_CODE_TREE_STYLE = VS_CODE_TREE_STYLE.replace(
            "url(:resources/assets/dark/chevron-down.svg), url(resources/assets/dark/chevron-down.svg)",
            f"url({chevron_down})"
        )
        
    def initUI(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        # === EXPLORER HEADER ===
        explorer_header = QWidget()
        explorer_header.setFixedHeight(30)
        self.explorer_header_layout = QHBoxLayout(explorer_header)
        self.explorer_header_layout.setContentsMargins(16, 0, 8, 0)
        self.explorer_header_layout.setSpacing(4)
        
        # Explorer title
        explorer_label = QLabel("EXPLORER")
        explorer_label.setStyleSheet("color: #cccccc;")
        font = QFont()
        font.setPointSize(8)
        explorer_label.setFont(font)
        self.explorer_header_layout.addWidget(explorer_label)
        
        # Add stretch to push the more button to the right
        self.explorer_header_layout.addStretch(1)
        
        # More options button
        more_btn = QPushButton()
        more_btn.setIcon(QIcon("resources/assets/dark/more.svg"))
        more_btn.setFlat(True)
        more_btn.setFixedSize(22, 22)
        more_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        more_btn.setToolTip("More Actions...")
        more_btn.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                border: none;
            }
            QPushButton:hover {
                background-color: rgba(90, 93, 94, 0.31);
                border-radius: 3px;
            }
        """)
        more_btn.clicked.connect(self.show_explorer_menu)
        self.more_btn = more_btn
        
        self.explorer_header_layout.addWidget(more_btn)
        main_layout.addWidget(explorer_header)
        
        # Main container - установим правильный отступ слева от всех виджетов в Explorer
        main_container_widget = QWidget()
        main_container_layout = QVBoxLayout(main_container_widget)
        main_container_layout.setContentsMargins(0, 0, 0, 0)
        main_container_layout.setSpacing(0)
        
        # QSplitter для разделения секций
        self.main_container = QSplitter(Qt.Orientation.Vertical)
        self.main_container.setChildrenCollapsible(False)  # Не позволяет полностью сжимать секции
        main_container_layout.addWidget(self.main_container)
        
        main_layout.addWidget(main_container_widget)
        
        # === OPEN EDITORS SECTION ===
        self.editors_container = EditorsContainer()
        editors_layout = QVBoxLayout(self.editors_container)
        editors_layout.setContentsMargins(0, 0, 0, 0)
        editors_layout.setSpacing(0)
        
        # Header - set to collapsed by default
        self.editors_header = SectionHeader("OPEN EDITORS", expanded=False, with_buttons=True)
        self.editors_header.clicked.connect(self.toggle_editors_visibility)
        
        # Configure specific buttons for editors header
        if hasattr(self.editors_header, 'action_buttons'):
            # Clear existing buttons that might have been added by with_buttons=True
            for btn in self.editors_header.action_buttons:
                self.editors_header.layout().removeWidget(btn)
                btn.deleteLater()
            self.editors_header.action_buttons.clear()
            
            # Add new file button
            self.editors_header.new_file_btn = QPushButton()
            self.editors_header.new_file_btn.setIcon(QIcon("resources/assets/dark/new-file.svg"))
            self.editors_header.new_file_btn.setFlat(True)
            self.editors_header.new_file_btn.setFixedSize(16, 16)
            self.editors_header.new_file_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            self.editors_header.new_file_btn.setToolTip("New File")
            # Connect to create_untitled_file method
            self.editors_header.new_file_btn.clicked.connect(self.create_untitled_file)
            self.editors_header.layout().addWidget(self.editors_header.new_file_btn)
            self.editors_header.action_buttons.append(self.editors_header.new_file_btn)
            
            # Add save all button
            self.editors_header.save_all_btn = QPushButton()
            self.editors_header.save_all_btn.setIcon(QIcon("resources/assets/dark/save-all.svg"))
            self.editors_header.save_all_btn.setFlat(True)
            self.editors_header.save_all_btn.setFixedSize(16, 16)
            self.editors_header.save_all_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            self.editors_header.save_all_btn.setToolTip("Save All")
            self.editors_header.save_all_btn.clicked.connect(self.save_all_editors)
            self.editors_header.layout().addWidget(self.editors_header.save_all_btn)
            self.editors_header.action_buttons.append(self.editors_header.save_all_btn)
            
            # Add close all button
            self.editors_header.close_all_btn = QPushButton()
            self.editors_header.close_all_btn.setIcon(QIcon("resources/assets/dark/close-all.svg"))
            self.editors_header.close_all_btn.setFlat(True)
            self.editors_header.close_all_btn.setFixedSize(16, 16)
            self.editors_header.close_all_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            self.editors_header.close_all_btn.setToolTip("Close All")
            self.editors_header.close_all_btn.clicked.connect(self.close_all_editors)
            self.editors_header.layout().addWidget(self.editors_header.close_all_btn)
            self.editors_header.action_buttons.append(self.editors_header.close_all_btn)
            
            # Initially hide the buttons
            for button in self.editors_header.action_buttons:
                button.setVisible(False)
        
        # Set the header for the container to control button visibility
        self.editors_container.setHeader(self.editors_header)
        
        editors_layout.addWidget(self.editors_header)
        
        # Open editors tree
        self.editors_tree = QTreeView()
        self.editors_tree.setHeaderHidden(True)
        self.editors_tree.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.editors_tree.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectItems)
        self.editors_tree.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.editors_tree.setIndentation(24)  # Increase indentation for better spacing
        self.editors_tree.setRootIsDecorated(False)
        self.editors_tree.setUniformRowHeights(True)
        self.editors_tree.setAnimated(True)
        self.editors_tree.setStyleSheet(VS_CODE_TREE_STYLE)
        
        # Apply custom editor delegate for drawing indicators and close buttons
        editor_delegate = EditorItemDelegate(self.editors_tree)
        editor_delegate.close_clicked.connect(self.close_editor)
        self.editors_tree.setItemDelegate(editor_delegate)
        
        # Set up model for open editors
        self.editors_model = OpenEditorsModel()
        self.editors_tree.setModel(self.editors_model)
        
        # Connect to single click instead of double click for opening files
        self.editors_tree.clicked.connect(self.open_editor_item)
        
        editors_layout.addWidget(self.editors_tree)
        
        # === FOLDER SECTION ===
        self.folder_container = FolderContainer()  # Use custom container instead of QWidget
        folder_layout = QVBoxLayout(self.folder_container)
        folder_layout.setContentsMargins(0, 0, 0, 0)
        folder_layout.setSpacing(0)
        
        # Header with buttons - keep expanded by default
        self.folder_header = SectionHeader("NO FOLDER OPENED", with_buttons=True, expanded=True)
        self.folder_header.clicked.connect(self.toggle_folder_visibility)
        
        # Connect buttons visibility changed signal
        self.folder_header.buttons_visibility_changed.connect(self.on_folder_buttons_visibility_changed)
        
        # Connect folder action buttons
        if hasattr(self.folder_header, 'new_file_btn'):
            self.folder_header.new_file_btn.clicked.connect(self.create_untitled_file)
        if hasattr(self.folder_header, 'new_folder_btn'):
            self.folder_header.new_folder_btn.clicked.connect(self.create_new_folder)
        if hasattr(self.folder_header, 'refresh_btn'):
            self.folder_header.refresh_btn.clicked.connect(self.refresh_explorer)
        if hasattr(self.folder_header, 'collapse_btn'):
            self.folder_header.collapse_btn.clicked.connect(self.collapse_explorer)
            
        # Explicitly hide all folder header buttons
        if hasattr(self.folder_header, 'action_buttons'):
            for button in self.folder_header.action_buttons:
                button.setVisible(False)
            
        # Set the header for the container to control button visibility
        self.folder_container.setHeader(self.folder_header)
            
        folder_layout.addWidget(self.folder_header)
        
        # Create no folder opened message widget
        self.no_folder_widget = QWidget()
        no_folder_layout = QVBoxLayout(self.no_folder_widget)
        no_folder_layout.setContentsMargins(16, 16, 16, 16)
        no_folder_layout.setSpacing(8)
        
        # Message label
        no_folder_msg = QLabel("You have not yet opened a folder.")
        no_folder_msg.setWordWrap(True)
        no_folder_msg.setStyleSheet("color: #bbbbbb;")
        no_folder_layout.addWidget(no_folder_msg)
        
        # Open folder button
        self.open_folder_btn = QPushButton("Open Folder")
        self.open_folder_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.open_folder_btn.setStyleSheet("""
            QPushButton {
                background-color: #0078d4;
                color: white;
                border: none;
                padding: 6px 14px;
                border-radius: 2px;
            }
            QPushButton:hover {
                background-color: #026ec1;
            }
            QPushButton:pressed {
                background-color: #0e5384;
            }
        """)
        self.open_folder_btn.clicked.connect(self.on_open_folder_clicked)
        no_folder_layout.addWidget(self.open_folder_btn)
        
        # Additional note
        note_label = QLabel("Opening a folder will close all currently open editors.")
        note_label.setWordWrap(True)
        note_label.setStyleSheet("color: #888888; font-size: 11px;")
        no_folder_layout.addWidget(note_label)
        
        # Add stretch to push everything to the top
        no_folder_layout.addStretch(1)
        
        # Folder tree
        self.folder_tree = QTreeView()
        self.folder_tree.setHeaderHidden(True)
        self.folder_tree.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.folder_tree.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectItems)
        self.folder_tree.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.folder_tree.setIndentation(24)  # Increase indentation for better spacing
        self.folder_tree.setAnimated(True)
        self.folder_tree.setUniformRowHeights(True)
        self.folder_tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.folder_tree.customContextMenuRequested.connect(self.show_context_menu)
        
        # Connect to single click instead of double click for opening files
        self.folder_tree.clicked.connect(self.open_folder_item)
        self.folder_tree.setStyleSheet(VS_CODE_TREE_STYLE)
        
        # Enable mouse tracking for the tree
        self.folder_tree.setMouseTracking(True)
        
        # Install event filter to track mouse movements in the tree
        self.folder_tree.installEventFilter(self)
        
        # Connect to expanded signal to dynamically load content
        self.folder_tree.expanded.connect(self.on_item_expanded)
        
        # Apply custom delegate for drawing indicators
        folder_tree_delegate = TreeItemDelegate(self.folder_tree)
        self.folder_tree.setItemDelegate(folder_tree_delegate)
        
        # Set up model for folder view
        self.folder_model = CustomFileSystemModel()
        self.folder_tree.setModel(self.folder_model)
        
        # Add both widgets to the layout, we'll control visibility based on folder state
        folder_layout.addWidget(self.no_folder_widget)
        folder_layout.addWidget(self.folder_tree)
        
        # Initially hide the folder tree and show the no folder message
        self.folder_tree.hide()
        self.no_folder_widget.show()
        
        # === OUTLINE SECTION ===
        self.outline_container = QWidget()
        outline_layout = QVBoxLayout(self.outline_container)
        outline_layout.setContentsMargins(0, 0, 0, 0)
        outline_layout.setSpacing(0)
        
        # Header - set to collapsed by default
        self.outline_header = SectionHeader("OUTLINE", expanded=False)
        self.outline_header.clicked.connect(self.toggle_outline_visibility)
        outline_layout.addWidget(self.outline_header)
        
        # Placeholder for outline
        self.outline_widget = QWidget()
        self.outline_widget.setStyleSheet("background-color: transparent;")
        outline_layout.addWidget(self.outline_widget)
        
        # === TIMELINE SECTION ===
        self.timeline_container = QWidget()
        timeline_layout = QVBoxLayout(self.timeline_container)
        timeline_layout.setContentsMargins(0, 0, 0, 0)
        timeline_layout.setSpacing(0)
        
        # Header - set to collapsed by default
        self.timeline_header = SectionHeader("TIMELINE", expanded=False)
        self.timeline_header.clicked.connect(self.toggle_timeline_visibility)
        timeline_layout.addWidget(self.timeline_header)
        
        # Placeholder for timeline
        self.timeline_widget = QWidget()
        self.timeline_widget.setStyleSheet("background-color: transparent;")
        timeline_layout.addWidget(self.timeline_widget)
        
        # Add sections to main container
        self.main_container.addWidget(self.editors_container)
        self.main_container.addWidget(self.folder_container)
        self.main_container.addWidget(self.outline_container)
        self.main_container.addWidget(self.timeline_container)
        
        main_layout.addWidget(self.main_container)
        
        # Set minimum width for explorer
        self.setMinimumWidth(220)
        
        # Final check to ensure all action buttons are hidden initially
        if hasattr(self.editors_header, 'action_buttons'):
            for button in self.editors_header.action_buttons:
                button.setVisible(False)
                
        if hasattr(self.folder_header, 'action_buttons'):
            for button in self.folder_header.action_buttons:
                button.setVisible(False)
        
    def toggle_editors_visibility(self):
        """Toggle visibility of the editors tree"""
        visible = self.editors_header.is_expanded()
        
        # Если в секции есть содержимое, меняем его видимость
        if hasattr(self, 'editors_tree'):
            self.editors_tree.setVisible(visible)
            
        # Обновляем высоту контейнера без изменения других секций
        current_height = self.editors_container.height()
        if visible:
            # Развернут - восстанавливаем нормальную высоту
            self.editors_container.setMinimumHeight(100)
            self.editors_container.setMaximumHeight(16777215)  # QWIDGETSIZE_MAX
        else:
            # Свернут - устанавливаем минимальную высоту для заголовка
            self.editors_container.setFixedHeight(22)
            
    def toggle_folder_visibility(self):
        """Toggle visibility of the folder tree"""
        visible = self.folder_header.is_expanded()
        
        # In compact mode, clicking should still work but header remains hidden
        if self.compact_mode:
            # Just toggle the tree visibility directly
            has_folder = self.folder_container.has_folder if hasattr(self.folder_container, 'has_folder') else False
            if has_folder:
                self.folder_tree.setVisible(visible)
                self.no_folder_widget.setVisible(False)
            else:
                self.no_folder_widget.setVisible(visible)
                self.folder_tree.setVisible(False)
            return
            
        # Показываем соответствующий виджет в зависимости от наличия открытой папки
        has_folder = self.folder_container.has_folder if hasattr(self.folder_container, 'has_folder') else False
        
        if has_folder:
            # Если есть открытая папка
            self.folder_tree.setVisible(visible)
            self.no_folder_widget.setVisible(False)
        else:
            # Если папка не открыта
            self.no_folder_widget.setVisible(visible)
            self.folder_tree.setVisible(False)
            
        # Обновляем высоту контейнера без изменения других секций
        if visible:
            # Развернут - восстанавливаем нормальную высоту
            self.folder_container.setMinimumHeight(100)
            self.folder_container.setMaximumHeight(16777215)  # QWIDGETSIZE_MAX
        else:
            # Свернут - устанавливаем минимальную высоту для заголовка
            self.folder_container.setFixedHeight(22)
            
    def toggle_outline_visibility(self):
        """Toggle visibility of the outline widget"""
        visible = self.outline_header.is_expanded()
        
        if hasattr(self, 'outline_widget'):
            self.outline_widget.setVisible(visible)
            
        # Обновляем высоту контейнера без изменения других секций
        if visible:
            # Развернут - восстанавливаем нормальную высоту
            self.outline_container.setMinimumHeight(100)
            self.outline_container.setMaximumHeight(16777215)  # QWIDGETSIZE_MAX
            
            # Убедимся, что виджет имеет содержимое для отображения
            if self.outline_widget.layout() is None:
                layout = QVBoxLayout(self.outline_widget)
                layout.setContentsMargins(8, 8, 8, 8)
                placeholder = QLabel("No outline available for the current file.")
                placeholder.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
                placeholder.setStyleSheet("color: #888888;")
                layout.addWidget(placeholder)
                layout.addStretch(1)
        else:
            # Свернут - устанавливаем минимальную высоту для заголовка
            self.outline_container.setFixedHeight(22)
            
    def toggle_timeline_visibility(self):
        """Toggle visibility of the timeline widget"""
        visible = self.timeline_header.is_expanded()
        
        if hasattr(self, 'timeline_widget'):
            self.timeline_widget.setVisible(visible)
            
        # Обновляем высоту контейнера без изменения других секций
        if visible:
            # Развернут - восстанавливаем нормальную высоту
            self.timeline_container.setMinimumHeight(100)
            self.timeline_container.setMaximumHeight(16777215)  # QWIDGETSIZE_MAX
            
            # Убедимся, что виджет имеет содержимое для отображения
            if self.timeline_widget.layout() is None:
                layout = QVBoxLayout(self.timeline_widget)
                layout.setContentsMargins(8, 8, 8, 8)
                placeholder = QLabel("No timeline available for the current file.")
                placeholder.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
                placeholder.setStyleSheet("color: #888888;")
                layout.addWidget(placeholder)
                layout.addStretch(1)
        else:
            # Свернут - устанавливаем минимальную высоту для заголовка
            self.timeline_container.setFixedHeight(22)
        
    def set_folder(self, folder_path):
        """Set the root folder for the explorer"""
        if not folder_path or not os.path.isdir(folder_path):
            # If invalid folder path, show no folder state
            self.folder_header.title_label.setText("NO FOLDER OPENED")
            self.no_folder_widget.show()
            self.folder_tree.hide()
            
            # Update folder state
            self.folder_container.setHasFolder(False)
            
            # Hide the action buttons
            if hasattr(self.folder_header, 'set_buttons_visible'):
                self.folder_header.set_buttons_visible(False)
                
            # Clear current folder path
            self.current_folder_path = ""
            
            # Update compact mode if active
            if self.compact_mode:
                self.update_explorer_header("EXPLORER")
                self.hide_compact_folder_buttons()
                
            return
            
        # Valid folder, update UI
        self.no_folder_widget.hide()
        self.folder_tree.show()
        
        # Update folder state
        self.folder_container.setHasFolder(True)
            
        # Set root path in folder model - always use the full path
        self.folder_model.set_root_path(folder_path)
        
        # Store the current folder path - always store the full path
        self.current_folder_path = folder_path
        
        # Update the folder title with dynamic width calculation
        # This only affects the visual display in the header
        self.update_folder_title(folder_path)
        
        # Update compact mode if active
        if self.compact_mode:
            folder_name = os.path.basename(folder_path)
            self.update_explorer_header(f"EXPLORER: {folder_name}")
            self.create_compact_folder_buttons()
        
        # Emit folder set signal for other components
        # Always send the full path and full folder name to other components
        folder_name = os.path.basename(folder_path)
        self.folder_set.emit(folder_path, folder_name)
        
    def filter_view(self, filter_text):
        """Filter the folder view based on text"""
        self.folder_model.set_filter(filter_text)
        
            
    def create_new_folder(self):
        """Create a new folder at the selected location"""
        index = self.folder_tree.currentIndex()
        
        # Determine target directory
        target_dir = ""
        if index.isValid():
            path = self.folder_model.filePath(index)
            if os.path.isdir(path):
                target_dir = path
            else:
                target_dir = os.path.dirname(path)
        else:
            target_dir = self.folder_model.rootPath()
            
        if not target_dir:
            QMessageBox.warning(self, "Error", "Please select a folder first")
            return
            
        # Create folder using parent window method if available
        parent = self.window()
        if hasattr(parent, 'create_new_item'):
            parent.create_new_item(target_dir, is_file=False)
            
    def refresh_explorer(self):
        """Refresh the folder view"""
        self.folder_model.refresh()
        
    def collapse_explorer(self):
        """Collapse all items in the folder view"""
        self.folder_tree.collapseAll()
        # Don't expand the root automatically
        # self.folder_tree.expandToDepth(0)
        
    def show_context_menu(self, position):
        """Show context menu for the folder view"""
        index = self.folder_tree.indexAt(position)
        
        menu = QMenu(self)
        
        # Add actions
        new_file_action = menu.addAction(QIcon("resources/assets/dark/new-file.svg"), "New File")
        new_folder_action = menu.addAction(QIcon("resources/assets/dark/new-folder.svg"), "New Folder")
        
        menu.addSeparator()
        
        # Enable delete/rename only if an item is selected
        delete_action = menu.addAction(QIcon("resources/assets/dark/trash.svg"), "Delete")
        rename_action = menu.addAction(QIcon("resources/assets/dark/edit.svg"), "Rename")
        
        # Add action to release file lock
        menu.addSeparator()
        release_lock_action = menu.addAction(QIcon("resources/assets/dark/refresh.svg"), "Release File Lock")
        
        if not index.isValid():
            delete_action.setEnabled(False)
            rename_action.setEnabled(False)
            release_lock_action.setEnabled(False)
            
        # Show menu and handle action
        action = menu.exec(self.folder_tree.mapToGlobal(position))
        
        # Handle action
        if action == new_file_action:
            self.create_untitled_file()
        elif action == new_folder_action:
            self.create_new_folder()
        elif action == delete_action and index.isValid():
            self.delete_item(index)
        elif action == rename_action and index.isValid():
            self.rename_item(index)
        elif action == release_lock_action and index.isValid():
            self.release_file_lock(index)
            
    def release_file_lock(self, index):
        """Release the file system watcher for this file or directory to allow moving/deleting"""
        if not index.isValid():
            return
            
        path = self.folder_model.filePath(index)
        if not path:
            return
            
        # Remove the path from file watcher
        try:
            # If the path is a directory and it's being watched
            if os.path.isdir(path) and path in self.folder_model.watched_dirs:
                self.folder_model.file_watcher.removePath(path)
                self.folder_model.watched_dirs.remove(path)
                
                # Also remove all child directories
                to_remove = []
                for watched_path in self.folder_model.watched_dirs:
                    if watched_path.startswith(path + os.path.sep):
                        to_remove.append(watched_path)
                
                if to_remove:
                    try:
                        self.folder_model.file_watcher.removePaths(to_remove)
                        for p in to_remove:
                            self.folder_model.watched_dirs.remove(p)
                    except Exception as e:
                        print(f"Error removing child watchers: {e}")
                        
                QMessageBox.information(self, "Lock Released", 
                                       f"File lock for directory '{os.path.basename(path)}' has been released.\n"
                                       "You can now move or delete it.")
            else:
                # For individual files, remove parent directory from watcher
                parent_dir = os.path.dirname(path)
                if parent_dir in self.folder_model.watched_dirs:
                    self.folder_model.file_watcher.removePath(parent_dir)
                    self.folder_model.watched_dirs.remove(parent_dir)
                    QMessageBox.information(self, "Lock Released", 
                                          f"File lock for '{os.path.basename(path)}' has been released.\n"
                                          "You can now move or delete it.")
                else:
                    QMessageBox.information(self, "No Lock Found", 
                                          f"No active lock found for '{os.path.basename(path)}'.")
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Could not release file lock: {str(e)}")
            
        # Refresh to show the current state
        self.refresh_explorer()
        
    def delete_item(self, index):
        """Delete the selected item"""
        if not index.isValid():
            return
            
        path = self.folder_model.filePath(index)
        if not path:
            return
            
        name = os.path.basename(path)
        
        # Confirm deletion
        msg_box = QMessageBox()
        msg_box.setIcon(QMessageBox.Icon.Warning)
        msg_box.setWindowTitle("Confirm Delete")
        
        if os.path.isdir(path):
            msg_box.setText(f"Are you sure you want to delete the folder '{name}' and all its contents?")
        else:
            msg_box.setText(f"Are you sure you want to delete '{name}'?")
            
        msg_box.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        msg_box.setDefaultButton(QMessageBox.StandardButton.No)
        
        if msg_box.exec() == QMessageBox.StandardButton.Yes:
            try:
                if os.path.isdir(path):
                    import shutil
                    shutil.rmtree(path)
                else:
                    os.remove(path)
                    
                # Refresh the view
                self.refresh_explorer()
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Could not delete: {str(e)}")
                
    def rename_item(self, index):
        """Rename the selected item"""
        if not index.isValid():
            return
            
        path = self.folder_model.filePath(index)
        if not path:
            return
            
        name = os.path.basename(path)
        parent_dir = os.path.dirname(path)
        
        # Get new name
        from PyQt6.QtWidgets import QInputDialog
        new_name, ok = QInputDialog.getText(
            self, "Rename", "Enter new name:", text=name
        )
        
        if ok and new_name and new_name != name:
            new_path = os.path.join(parent_dir, new_name)
            
            # Check if target already exists
            if os.path.exists(new_path):
                QMessageBox.warning(
                    self, "Error", f"A file or folder named '{new_name}' already exists."
                )
                return
                
            try:
                os.rename(path, new_path)
                
                # Refresh the view
                self.refresh_explorer()
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Could not rename: {str(e)}")
                
    def open_editor_item(self, index):
        """Open a file from the open editors list"""
        if not index.isValid():
            return
            
        # Get the file path
        item = self.editors_model.itemFromIndex(index)
        if not item:
            return
            
        file_path = item.data(Qt.ItemDataRole.UserRole)
        if not file_path or not os.path.isfile(file_path):
            return
            
        # Emit signal to open the file
        self.file_open_requested.emit(file_path, 1, 0, 0)
        
    def open_folder_item(self, index):
        """Open a file from the folder tree"""
        if not index.isValid():
            return
            
        # Get the file path
        file_path = self.folder_model.filePath(index)
        if not file_path:
            return
            
        # Only open files, not directories
        if not os.path.isfile(file_path):
            return
            
        # Emit signal to open the file
        self.file_open_requested.emit(file_path, 1, 0, 0)
        
    def add_open_editor(self, file_path, is_modified=False):
        """Add an editor to the open editors list"""
        if not file_path:
            return
            
        # Handle untitled files specially (they have virtual paths like "untitled:Untitled-1")
        self.editors_model.add_editor(file_path, is_modified)
        
    def remove_open_editor(self, file_path):
        """Remove an editor from the open editors list"""
        if not file_path:
            return
            
        self.editors_model.remove_editor(file_path)
        
    def update_editor_modified(self, file_path, is_modified):
        """Update the modified status of an open editor"""
        if not file_path:
            return
            
        self.editors_model.update_editor_status(file_path, is_modified)
        
    def close_editor(self, index):
        """Close an editor from the OPEN EDITORS list"""
        if not index.isValid():
            return
            
        # Get the file path
        item = self.editors_model.itemFromIndex(index)
        if not item:
            return
            
        file_path = item.data(Qt.ItemDataRole.UserRole)
        if not file_path:
            return
            
        # Emit signal to close the file
        self.close_editor_requested.emit(file_path)
        
        # Remove from our model
        self.remove_open_editor(file_path)

    def show_explorer_menu(self):
        """Show the explorer options menu with checkboxes to control section visibility"""
        menu = StyleMenu(self)
        
        section_containers = [
            self.editors_container,
            self.folder_container,
            self.outline_container,
            self.timeline_container
        ]
        
        section_headers = [
            self.editors_header,
            self.folder_header,
            self.outline_header,
            self.timeline_header
        ]
        
        section_names = [
            "Open Editors", 
            "Folders", 
            "Outline", 
            "Timeline"
        ]
        
        # Определяем, сколько секций уже видимо
        visible_sections = [i for i, container in enumerate(section_containers) if container.isVisible()]
        visible_count = len(visible_sections)
        
        # Создаем действия меню
        actions = []
        
        for i, name in enumerate(section_names):
            action = QAction(name, self)
            action.setCheckable(True)
            action.setChecked(section_containers[i].isVisible())
            
            # Если секция единственная видимая, делаем действие неактивным
            if visible_count == 1 and section_containers[i].isVisible():
                action.setEnabled(False)
            
            # Если это папка и она открыта, запрещаем её скрывать
            if i == 1 and hasattr(self.folder_container, 'has_folder') and self.folder_container.has_folder:
                if action.isChecked():  # Если папка видима
                    action.setEnabled(False)  # Запрещаем скрывать
                
            # Сохраняем индекс секции как свойство действия
            action.setProperty("section_index", i)
            
            # Подключаем обработчик
            action.triggered.connect(lambda checked, idx=i: self._handle_section_visibility(idx, checked))
            
            actions.append(action)
            menu.addAction(action)
            
        # Показываем меню у кнопки
        pos = self.more_btn.mapToGlobal(QPoint(0, self.more_btn.height()))
        menu.exec(pos)
        
    def _handle_section_visibility(self, section_index, visible):
        """Обработчик переключения видимости секции из меню"""
        # Вызываем основной метод переключения видимости
        success = self.toggle_section_visibility(section_index, visible)
        
        # Если не удалось выполнить действие (например, нельзя скрыть последний элемент),
        # нужно вернуть состояние галочки, но мы не можем это сделать напрямую.
        # Вместо этого просто запускаем show_explorer_menu снова, чтобы обновить состояние.
        if not success:
            QTimer.singleShot(100, self.show_explorer_menu)

    def toggle_section_visibility(self, section_index, visible):
        """Toggle the visibility of a section based on checkbox state"""
        section_containers = [
            self.editors_container,
            self.folder_container,
            self.outline_container,
            self.timeline_container
        ]
        
        section_headers = [
            self.editors_header,
            self.folder_header,
            self.outline_header,
            self.timeline_header
        ]
        
        # Если пытаемся скрыть секцию файлов и в ней открыта папка, запрещаем это
        if section_index == 1 and not visible:
            if hasattr(self.folder_container, 'has_folder') and self.folder_container.has_folder:
                return False
        
        # Проверка - нельзя скрыть последний видимый элемент
        if not visible:
            visible_count = 0
            for i, container in enumerate(section_containers):
                if container.isVisible() and i != section_index:
                    visible_count += 1
            
            # Если это последний видимый элемент, не позволяем скрыть его
            if visible_count == 0:
                # Возвращаем состояние галочки, поскольку мы не позволяем скрыть элемент
                return False
        
        # Set the visibility of the container
        if 0 <= section_index < len(section_containers):
            section_containers[section_index].setVisible(visible)
            
            # Получаем сохраненное состояние заголовка (свернут/развернут)
            current_expanded_state = section_headers[section_index].is_expanded()
            
            # Обновляем содержимое в соответствии с видимостью и сохраненным состоянием
            if section_index == 0:
                self.editors_tree.setVisible(visible and current_expanded_state)
            elif section_index == 1:
                has_folder = self.folder_container.has_folder if hasattr(self.folder_container, 'has_folder') else False
                if has_folder:
                    self.folder_tree.setVisible(visible and current_expanded_state)
                    self.no_folder_widget.setVisible(False)
                else:
                    self.no_folder_widget.setVisible(visible and current_expanded_state)
                    self.folder_tree.setVisible(False)
            elif section_index == 2 and hasattr(self, 'outline_widget'):
                self.outline_widget.setVisible(visible and current_expanded_state)
            elif section_index == 3 and hasattr(self, 'timeline_widget'):
                self.timeline_widget.setVisible(visible and current_expanded_state)
                
            # Обновляем высоту контейнера в зависимости от его состояния и видимости
            if visible:
                if current_expanded_state:
                    # Если секция развернута и видима - обычная высота
                    section_containers[section_index].setMinimumHeight(100)
                    section_containers[section_index].setMaximumHeight(16777215)  # QWIDGETSIZE_MAX
                else:
                    # Если секция свернута но видима - высота только заголовка
                    section_containers[section_index].setFixedHeight(22)
        
        # Check if only Folders section is visible, and update UI accordingly
        self.update_compact_mode()
        
        # Проверяем, остался ли только один видимый виджет
        # Если да, то автоматически разворачиваем его
        visible_count = 0
        last_visible_index = -1
        for i, container in enumerate(section_containers):
            if container.isVisible():
                visible_count += 1
                last_visible_index = i
                
        # Если остался только один видимый виджет и он свёрнут, то разворачиваем его
        if visible_count == 1 and not section_headers[last_visible_index].is_expanded():
            # Устанавливаем заголовок в развернутое состояние
            section_headers[last_visible_index].set_expanded(True)
            
            # Вызываем соответствующий метод для обновления содержимого
            if last_visible_index == 0:
                self.toggle_editors_visibility()
            elif last_visible_index == 1:
                self.toggle_folder_visibility()
            elif last_visible_index == 2:
                self.toggle_outline_visibility()
            elif last_visible_index == 3:
                self.toggle_timeline_visibility()
                
            # Обновляем размеры секций
            self.update_section_sizes()
                
        return True

    def update_compact_mode(self):
        """Check if only Folders section is visible and update UI for compact mode"""
        section_containers = [
            self.editors_container,
            self.folder_container,
            self.outline_container,
            self.timeline_container
        ]
        
        # Count visible sections
        visible_sections = [i for i, container in enumerate(section_containers) if container.isVisible()]
        
        # Check if only Folders section is visible (regardless of whether a folder is open)
        is_compact_mode = len(visible_sections) == 1 and visible_sections[0] == 1
        
        # Check if we're changing modes
        if is_compact_mode != self.compact_mode:
            self.compact_mode = is_compact_mode
            
            if is_compact_mode:
                # Enable compact mode
                self.enable_compact_mode()
            else:
                # Disable compact mode
                self.disable_compact_mode()
                
    def enable_compact_mode(self):
        """Set UI to compact mode when only Folders is visible"""
        # Hide the entire folder header
        if hasattr(self, 'folder_header'):
            self.folder_header.setVisible(False)
            
        # Check if we have a folder open
        has_folder = self.folder_container.has_folder if hasattr(self.folder_container, 'has_folder') else False
        
        # Configure UI based on whether a folder is open or not
        if has_folder and self.current_folder_path and os.path.isdir(self.current_folder_path):
            # With folder open: show tree and folder name in header
            if hasattr(self, 'folder_tree'):
                self.folder_tree.setVisible(True)
                self.no_folder_widget.setVisible(False)
                
            # Update explorer header to show folder name
            folder_name = os.path.basename(self.current_folder_path)
            self.update_explorer_header(f"EXPLORER: {folder_name}")
            
            # Create compact folder buttons if they don't exist
            if not self.compact_folder_buttons and hasattr(self.folder_header, 'action_buttons'):
                self.create_compact_folder_buttons()
        else:
            # Without folder open: show "NO FOLDER OPENED" message
            if hasattr(self, 'folder_tree'):
                self.folder_tree.setVisible(False)
                self.no_folder_widget.setVisible(True)
            
            # Update explorer header to show no folder state
            self.update_explorer_header("EXPLORER: NO FOLDER OPENED")
            
            # Don't show folder buttons when no folder is open
            self.hide_compact_folder_buttons()
            
        # Ensure UI elements take appropriate space
        if hasattr(self, 'folder_container'):
            # Adjust container to fill space
            self.folder_container.setContentsMargins(0, 0, 0, 0)
            folder_layout = self.folder_container.layout()
            if folder_layout:
                folder_layout.setContentsMargins(0, 0, 0, 0)
                folder_layout.setSpacing(0)
            
            # Make sure container expands properly
            self.folder_container.setMinimumHeight(100)
            self.folder_container.setMaximumHeight(16777215)  # QWIDGETSIZE_MAX
            
        # Update section sizes to ensure proper layout
        self.update_section_sizes()
    
    def disable_compact_mode(self):
        """Restore normal UI when multiple sections are visible"""
        # Restore the folder header
        if hasattr(self, 'folder_header'):
            self.folder_header.setVisible(True)
            
            # Reset container margins if needed
            if hasattr(self, 'folder_container'):
                self.folder_container.setContentsMargins(0, 0, 0, 0)
                folder_layout = self.folder_container.layout()
                if folder_layout:
                    folder_layout.setContentsMargins(0, 0, 0, 0)
                    folder_layout.setSpacing(0)
            
        # Restore explorer header
        self.update_explorer_header("EXPLORER")
        
        # Hide compact folder buttons
        self.hide_compact_folder_buttons()
    
    def update_explorer_header(self, text):
        """Update explorer header text"""
        # Find the explorer label in the header
        for i in range(self.explorer_header_layout.count()):
            item = self.explorer_header_layout.itemAt(i)
            if item and item.widget() and isinstance(item.widget(), QLabel):
                item.widget().setText(text)
                break
    
    def create_compact_folder_buttons(self):
        """Create compact mode folder action buttons in explorer header"""
        # Clear existing buttons
        self.hide_compact_folder_buttons()
        self.compact_folder_buttons = []
        
        # Create new buttons based on folder header buttons
        if hasattr(self.folder_header, 'action_buttons'):
            # Create buttons before the more button
            more_btn_index = -1
            for i in range(self.explorer_header_layout.count()):
                if self.explorer_header_layout.itemAt(i).widget() == self.more_btn:
                    more_btn_index = i
                    break
            
            # Reverse the buttons order
            for btn in reversed(self.folder_header.action_buttons):
                # Create similar button
                new_btn = QPushButton()
                new_btn.setIcon(btn.icon())
                new_btn.setFlat(True)
                new_btn.setFixedSize(22, 22)
                new_btn.setCursor(Qt.CursorShape.PointingHandCursor)
                new_btn.setToolTip(btn.toolTip())
                new_btn.setStyleSheet("""
                    QPushButton {
                        background-color: transparent;
                        border: none;
                    }
                    QPushButton:hover {
                        background-color: rgba(90, 93, 94, 0.31);
                        border-radius: 3px;
                    }
                """)
                
                # Connect to the same slot
                if btn == self.folder_header.new_file_btn:
                    new_btn.clicked.connect(self.create_untitled_file)
                elif btn == self.folder_header.new_folder_btn:
                    new_btn.clicked.connect(self.create_new_folder)
                elif btn == self.folder_header.refresh_btn:
                    new_btn.clicked.connect(self.refresh_explorer)
                elif btn == self.folder_header.collapse_btn:
                    new_btn.clicked.connect(self.collapse_explorer)
                
                # Insert before the more button
                if more_btn_index >= 0:
                    self.explorer_header_layout.insertWidget(more_btn_index, new_btn)
                else:
                    # Fallback: add before stretch
                    self.explorer_header_layout.insertWidget(1, new_btn)
                
                self.compact_folder_buttons.append(new_btn)
    
    def hide_compact_folder_buttons(self):
        """Hide and remove compact folder buttons"""
        for btn in self.compact_folder_buttons:
            btn.setVisible(False)
            self.explorer_header_layout.removeWidget(btn)
            btn.deleteLater()
        self.compact_folder_buttons = []

    def on_open_folder_clicked(self):
        """Handle open folder button click"""
        # Get main window reference
        main_window = self.window()
        
        # Call the open_folder_dialog method on the main window if it exists
        if hasattr(main_window, 'open_folder_dialog') and callable(getattr(main_window, 'open_folder_dialog')):
            main_window.open_folder_dialog()
            return
            
        # Fallback implementation if main window method is not available
        folder_path = QFileDialog.getExistingDirectory(
            self, 
            "Open Folder",
            "",
            QFileDialog.Option.ShowDirsOnly
        )
        
        if folder_path:
            # If folder was selected, update explorer
            self.set_folder(folder_path)
            
            # Emit folder_set signal in case other components need to know
            folder_name = os.path.basename(folder_path)
            self.folder_set.emit(folder_path, folder_name)

    def on_item_expanded(self, index):
        """Handle when an item is expanded to load its children"""
        if not index.isValid():
            return
            
        # Get the model item
        model = index.model()
        if not isinstance(model, CustomFileSystemModel):
            return
            
        # Get the path of the expanded item
        path = model.filePath(index)
        if not path or not os.path.isdir(path):
            return
            
        # Get the item from the model
        item = model.itemFromIndex(index)
        if not item:
            return
            
        # Check if the item already has children
        if item.hasChildren() and item.child(0, 0) is not None:
            # First child exists, check if it's a dummy item or real
            first_child = item.child(0, 0)
            if first_child.text() == "Loading...":
                # Remove the dummy item
                item.removeRow(0)
                # Populate with real content
                model._populate_directory(path, item)
        else:
            # Populate the directory
            model._populate_directory(path, item)
            
        # При разворачивании директории добавляем наблюдение только за текущей директорией,
        # а не за всеми поддиректориями, чтобы уменьшить количество файловых дескрипторов
        model.add_watcher_for_directory(path)
        
    # Cleanup method to be called when closing the application
    def cleanup(self):
        """Clean up resources and remove file watchers"""
        if hasattr(self, 'folder_model') and self.folder_model:
            self.folder_model.remove_watchers()

    def eventFilter(self, obj, event):
        """Filter events for mouse tracking"""
        if obj == self.folder_tree:
            if event.type() == QEvent.Type.Enter or event.type() == QEvent.Type.Leave or event.type() == QEvent.Type.MouseMove:
                # Forward mouse events to the container
                if self.folder_container.has_folder:
                    if event.type() == QEvent.Type.Enter or event.type() == QEvent.Type.MouseMove:
                        if hasattr(self.folder_header, 'set_buttons_visible'):
                            self.folder_header.set_buttons_visible(True)
                    elif event.type() == QEvent.Type.Leave:
                        # Only hide if mouse is actually leaving the entire container area
                        if not self.folder_container.rect().contains(self.folder_container.mapFromGlobal(QCursor.pos())):
                            if hasattr(self.folder_header, 'set_buttons_visible'):
                                self.folder_header.set_buttons_visible(False)
                                
        # Let the event continue to be processed
        return super().eventFilter(obj, event)

    def update_widgets_after_reordering(self):
        """Обновляет виджеты после переупорядочивания секций"""
        # После переупорядочивания нужно обновить индексы виджетов в QSplitter
        # Находим новые индексы наших контейнеров
        editors_idx = -1
        folder_idx = -1
        outline_idx = -1
        timeline_idx = -1
        
        for i in range(self.main_container.count()):
            widget = self.main_container.widget(i)
            if widget == self.editors_container:
                editors_idx = i
            elif widget == self.folder_container:
                folder_idx = i
            elif widget == self.outline_container:
                outline_idx = i
            elif widget == self.timeline_container:
                timeline_idx = i
                
        # Обновляем размеры с учетом новых индексов
        sizes = [0] * self.main_container.count()
        
        # Обновляем размеры для каждого контейнера
        if editors_idx >= 0:
            sizes[editors_idx] = 22 if not self.editors_header.is_expanded() else 100
            
        if folder_idx >= 0:
            sizes[folder_idx] = 22 if not self.folder_header.is_expanded() else 300
            
        if outline_idx >= 0:
            sizes[outline_idx] = 22 if not self.outline_header.is_expanded() else 100
            
        if timeline_idx >= 0:
            sizes[timeline_idx] = 22 if not self.timeline_header.is_expanded() else 100
            
        # Применяем новые размеры
        self.main_container.setSizes(sizes)
        
        # Обновляем видимость содержимого в соответствии с состоянием заголовков
        if hasattr(self, 'editors_tree'):
            self.editors_tree.setVisible(self.editors_header.is_expanded())
            
        has_folder = self.folder_container.has_folder
        if has_folder:
            self.folder_tree.setVisible(self.folder_header.is_expanded())
            self.no_folder_widget.setVisible(False)
        else:
            self.no_folder_widget.setVisible(self.folder_header.is_expanded())
            self.folder_tree.setVisible(False)
            
        if hasattr(self, 'outline_widget'):
            self.outline_widget.setVisible(self.outline_header.is_expanded())
            
        if hasattr(self, 'timeline_widget'):
            self.timeline_widget.setVisible(self.timeline_header.is_expanded())
            
        # Принудительно обновляем отображение
        self.main_container.update()

    def reorder_sections(self, collapsed_sections, expanded_sections, hidden_sections):
        """Переупорядочивает секции так, чтобы свернутые были вверху"""
        # Получаем текущий порядок видимых секций
        current_order = collapsed_sections + expanded_sections
        
        # Если текущий порядок уже соответствует желаемому (свернутые вверху), выходим
        is_already_ordered = True
        for i, section_idx in enumerate(current_order):
            if i < len(collapsed_sections) and section_idx not in collapsed_sections:
                is_already_ordered = False
                break
            if i >= len(collapsed_sections) and section_idx not in expanded_sections:
                is_already_ordered = False
                break
                
        if is_already_ordered:
            return
            
        # Запоминаем секции и их состояние
        section_containers = [
            self.editors_container,
            self.folder_container, 
            self.outline_container, 
            self.timeline_container
        ]
        
        # Обновляем z-order и позицию каждой секции
        # Свернутые секции наверх
        for i in collapsed_sections:
            section_containers[i].raise_()
            
        # Обновляем положение и размеры для секций
        # Это заставит свернутые секции быть визуально выше в QSplitter
        current_sizes = self.main_container.sizes()
        sizes = [0] * len(section_containers)
        
        # Свернутым секциям минимальный размер
        for i in collapsed_sections:
            sizes[i] = 22
            
        # Развернутым секциям дополнительное пространство
        for i in expanded_sections:
            if i == 1 and self.folder_container.has_folder:
                # Файлам даем больше места
                sizes[i] = 300
            else:
                sizes[i] = 100
                
        # Устанавливаем новые размеры
        self.main_container.setSizes(sizes)
        
        # Устанавливаем FlexLayout для свернутых секций
        for i in collapsed_sections:
            section_containers[i].setLayout(section_containers[i].layout())
            
        # Обновляем видимость и порядок секций
        self.update_widgets_after_reordering()

    def adjust_position_to_top(self):
        """Корректирует позицию элементов, чтобы сдвинуть их к самому верху"""
        # Дополнительная корректировка после обновления интерфейса
        # Ищем родительский контейнер проводника
        parent_widget = self.parent()
        if parent_widget:
            # Устанавливаем выравнивание по верхнему краю
            if isinstance(parent_widget.layout(), QVBoxLayout):
                parent_widget.layout().setAlignment(self, Qt.AlignmentFlag.AlignTop)
            elif isinstance(parent_widget.layout(), QBoxLayout):
                parent_widget.layout().setAlignment(self, Qt.AlignmentFlag.AlignTop)
                
        # Устанавливаем минимальную высоту для самого Explorer
        section_containers = [
            self.editors_container,
            self.folder_container,
            self.outline_container,
            self.timeline_container
        ]
        
        section_headers = [
            self.editors_header,
            self.folder_header,
            self.outline_header,
            self.timeline_header
        ]
        
        # Получаем текущее состояние всех секций
        visible_sections = [
            i for i, container in enumerate(section_containers) 
            if container.isVisible()
        ]
        
        expanded_sections = [
            i for i, (container, header) in enumerate(zip(section_containers, section_headers)) 
            if container.isVisible() and header.is_expanded()
        ]
        
        # Если есть развернутые секции, сбрасываем ограничения высоты
        if expanded_sections:
            self.setMinimumHeight(0)
            self.setMaximumHeight(16777215)  # Стандартное QWIDGETSIZE_MAX
        else:
            # Если все свернуты, устанавливаем точную высоту
            total_height = len(visible_sections) * 22
            self.setFixedHeight(total_height)

    def update_section_sizes(self):
        """Update the splitter sizes to distribute space among visible sections"""
        section_containers = [
            self.editors_container,
            self.folder_container,
            self.outline_container,
            self.timeline_container
        ]
        
        section_headers = [
            self.editors_header,
            self.folder_header,
            self.outline_header,
            self.timeline_header
        ]
        
        # Получаем текущее состояние всех секций
        expanded_sections = [
            i for i, (container, header) in enumerate(zip(section_containers, section_headers)) 
            if container.isVisible() and header.is_expanded()
        ]
        
        collapsed_sections = [
            i for i, (container, header) in enumerate(zip(section_containers, section_headers)) 
            if container.isVisible() and not header.is_expanded()
        ]
        
        # Special handling for compact mode
        if self.compact_mode and self.folder_container.isVisible():
            # Check if we have a folder open
            has_folder = self.folder_container.has_folder if hasattr(self.folder_container, 'has_folder') else False
            
            # Make container take full height whether folder is open or not
            self.folder_container.setMinimumHeight(100)
            self.folder_container.setMaximumHeight(16777215)  # QWIDGETSIZE_MAX
            
            # Show the appropriate content based on folder state
            if has_folder:
                # Folder is open: show tree
                self.folder_tree.setVisible(True)
                self.no_folder_widget.setVisible(False)
            else:
                # No folder: show message
                self.folder_tree.setVisible(False)
                self.no_folder_widget.setVisible(True)
            
            # Apply sizes immediately for the folders section
            sizes = self.main_container.sizes()
            if len(sizes) > 1:
                # Give the folder container all available space
                sizes[1] = max(300, sum(sizes))  # Folder container is at index 1
                self.main_container.setSizes(sizes)
            
            # Force update
            self.update()
            self.main_container.update()
            return
        
        # Распределяем размеры между секциями
        if expanded_sections:
            sizes = []
            for i in range(len(section_containers)):
                if i in collapsed_sections:
                    # Для свернутых секций только заголовок
                    sizes.append(22)
                elif i in expanded_sections:
                    # Для развернутых - нормальный размер
                    if i == 1 and self.folder_container.has_folder:  # Folders
                        sizes.append(300)  # Больше места для папок
                    else:
                        sizes.append(150)  # Стандартный размер для других секций
                else:
                    # Скрытые секции
                    sizes.append(0)
            
            # Применяем размеры к сплиттеру
            self.main_container.setSizes(sizes)
        
        # Обновляем высоту для каждой секции в зависимости от её состояния
        for i, (container, header) in enumerate(zip(section_containers, section_headers)):
            if container.isVisible():
                if header.is_expanded():
                    # Для развернутых секций устанавливаем минимальную высоту
                    if i == 1 and self.folder_container.has_folder:  # Folders
                        container.setMinimumHeight(150)
                    else:
                        container.setMinimumHeight(100)
                    container.setMaximumHeight(16777215)  # QWIDGETSIZE_MAX
                    
                    # Убедимся, что содержимое видимо
                    if i == 0 and hasattr(self, 'editors_tree'):
                        self.editors_tree.setVisible(True)
                    elif i == 1:
                        has_folder = self.folder_container.has_folder if hasattr(self.folder_container, 'has_folder') else False
                        if has_folder:
                            self.folder_tree.setVisible(True)
                            self.no_folder_widget.setVisible(False)
                        else:
                            self.folder_tree.setVisible(False)
                            self.no_folder_widget.setVisible(True)
                    elif i == 2 and hasattr(self, 'outline_widget'):
                        self.outline_widget.setVisible(True)
                    elif i == 3 and hasattr(self, 'timeline_widget'):
                        self.timeline_widget.setVisible(True)
                else:
                    # Для свернутых секций
                    container.setFixedHeight(22)
                    
                    # Скрываем содержимое
                    if i == 0 and hasattr(self, 'editors_tree'):
                        self.editors_tree.setVisible(False)
                    elif i == 1:
                        self.folder_tree.setVisible(False)
                        self.no_folder_widget.setVisible(False)
                    elif i == 2 and hasattr(self, 'outline_widget'):
                        self.outline_widget.setVisible(False)
                    elif i == 3 and hasattr(self, 'timeline_widget'):
                        self.timeline_widget.setVisible(False)
            else:
                # Для скрытых секций
                container.setMinimumHeight(0)
                container.setMaximumHeight(0)
                
        # Принудительно обновляем отображение
        self.update()
        self.main_container.update()

    def create_untitled_file(self):
        """Create a new untitled file tab in the editor"""
        # Emit signal to main window to create a new untitled file
        self.new_untitled_requested.emit()

    def resizeEvent(self, event):
        """Handle resize events to update dynamic elements"""
        super().resizeEvent(event)
        
        # Update folder header title on resize if a folder is open
        if self.current_folder_path and os.path.isdir(self.current_folder_path):
            self.update_folder_title(self.current_folder_path)
            
    def update_folder_title(self, folder_path):
        """Update the folder title based on available width - only affects visual display"""
        if not folder_path or not os.path.isdir(folder_path):
            return
            
        # Get the full folder name - this original name is preserved for all other uses
        folder_name = os.path.basename(folder_path)
        
        # Get font metrics to calculate text width
        font_metrics = QFontMetrics(self.folder_header.title_label.font())
        
        # Calculate available width by getting the width of the header
        header_width = self.folder_header.width()
        
        if header_width <= 0:
            # Header not fully initialized yet, use parent width as fallback
            header_width = self.folder_container.width() if self.folder_container.width() > 0 else 200
        
        # Reserve space for: expand button (16px + margins), spacing and some padding
        reserved_space = 40  # Base reserved space
        
        # Account for action buttons if visible
        if hasattr(self.folder_header, 'action_buttons'):
            visible_buttons = sum(1 for btn in self.folder_header.action_buttons if btn.isVisible())
            if visible_buttons > 0:
                # Each button takes ~20px including margins
                reserved_space += visible_buttons * 20
        
        # Calculate maximum available width for the title, ensure minimum width
        available_width = max(50, header_width - reserved_space)
        
        # Get width of the full folder name
        full_text_width = font_metrics.horizontalAdvance(folder_name.upper())
        
        # Only use ellipsis if the text is too long for available space
        # This truncation only affects the visual display in the folder header
        if full_text_width > available_width:
            elided_text = font_metrics.elidedText(folder_name.upper(), Qt.TextElideMode.ElideMiddle, available_width)
            self.folder_header.title_label.setText(elided_text)
        else:
            # If there's enough space, show the full name
            self.folder_header.title_label.setText(folder_name.upper())
        
        # Set tooltip to show full name on hover
        self.folder_header.title_label.setToolTip(folder_name)
        
    def on_folder_buttons_visibility_changed(self, visible):
        """Update folder title when action buttons visibility changes"""
        if self.current_folder_path and os.path.isdir(self.current_folder_path):
            self.update_folder_title(self.current_folder_path)

class EditorItemDelegate(TreeItemDelegate):
    """Custom delegate for editor items with close button"""
    
    # Signal when a close button is clicked
    close_clicked = pyqtSignal(QModelIndex)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.close_icon = QIcon("resources/assets/dark/close.svg")
        self.close_hover_icon = QIcon("resources/assets/dark/close.svg")  # Could use a different hover icon if available
        self.hover_index = QModelIndex()
        self.hover_pos = QPoint()
        
        # Install event filter on the tree view
        if parent:
            parent.setMouseTracking(True)
            parent.viewport().installEventFilter(self)
    
    def paint(self, painter, option, index):
        """Paint the item with a close button when hovered"""
        # Draw the base item using the parent class
        super().paint(painter, option, index)
        
        # Only show close button when this item is hovered
        if index == self.hover_index:
            # Calculate position for close button (right side)
            close_rect = self.get_close_button_rect(option.rect)
            
            # Check if mouse is over the close button
            if close_rect.contains(self.hover_pos):
                # Use hover icon
                self.close_hover_icon.paint(painter, close_rect)
            else:
                # Use normal icon
                self.close_icon.paint(painter, close_rect)
    
    def get_close_button_rect(self, item_rect):
        """Calculate the rectangle for the close button"""
        button_size = 16
        return QRect(
            item_rect.right() - button_size - 4,  # 4px margin from right
            item_rect.top() + (item_rect.height() - button_size) // 2,
            button_size,
            button_size
        )
    
    def eventFilter(self, obj, event):
        """Handle mouse events for close button interaction"""
        if isinstance(event, QEvent):
            if event.type() == QEvent.Type.MouseMove:
                # Store the current mouse position for painting
                view = self.parent()
                index = view.indexAt(event.pos())
                self.hover_index = index
                self.hover_pos = event.pos()
                
                # Force repaint of the hovered item
                if index.isValid():
                    view.viewport().update(view.visualRect(index))
                    
            elif event.type() == QEvent.Type.MouseButtonPress and event.button() == Qt.MouseButton.LeftButton:
                # Check if click was on a close button
                view = self.parent()
                index = view.indexAt(event.pos())
                
                if index.isValid():
                    # Check if click was within close button rectangle
                    item_rect = view.visualRect(index)
                    close_rect = self.get_close_button_rect(item_rect)
                    
                    if close_rect.contains(event.pos()):
                        # Emit signal with the clicked index
                        self.close_clicked.emit(index)
                        # Prevent further processing of this event
                        return True
                
            elif event.type() == QEvent.Type.Leave:
                # Clear hover state when mouse leaves the view
                self.hover_index = QModelIndex()
                view = self.parent()
                view.viewport().update()
                
        return super().eventFilter(obj, event)


