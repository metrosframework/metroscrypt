import os
from PyQt6.QtWidgets import *
from PyQt6.QtCore import *
from PyQt6.QtGui import *


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.tree_visible = True
        self.recent_visible = True
        self.recent_files = []
        self.used_files = []
        self.initUI()
        self.create_svg_icons()

    def create_svg_icons(self):
        os.makedirs('res', exist_ok=True)

        with open('res/chevron-down.svg', 'w') as f:
            f.write('''<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" 
            viewBox="0 0 24 24" fill="none" stroke="white" stroke-width="2" 
            stroke-linecap="round" stroke-linejoin="round">
            <polyline points="6 9 12 15 18 9"></polyline></svg>''')

        with open('res/chevron-right.svg', 'w') as f:
            f.write('''<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" 
            viewBox="0 0 24 24" fill="none" stroke="white" stroke-width="2" 
            stroke-linecap="round" stroke-linejoin="round">
            <polyline points="9 18 15 12 9 6"></polyline></svg>''')

    def initUI(self):
        self.setWindowTitle("Metros Software")
        self.setGeometry(300, 300, 1400, 700)

        # --- Menu bar ---
        menubar = self.menuBar()
        file_menu = menubar.addMenu("&File")

        open_action = QAction("&Open File...", self)
        open_action.setShortcut("Ctrl+O")
        open_action.triggered.connect(self.open_file_dialog)
        file_menu.addAction(open_action)

        file_menu.addSeparator()
        exit_action = QAction("E&xit", self)
        exit_action.setShortcut("Ctrl+Q")
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        view_menu = menubar.addMenu("&View")
        toggle_tree_action = QAction("Toggle &Tree", self)
        toggle_tree_action.setShortcut("Ctrl+B")
        toggle_tree_action.triggered.connect(self.toggle_tree)
        view_menu.addAction(toggle_tree_action)

        help_menu = menubar.addMenu("&Help")
        about_action = QAction("&About", self)
        about_action.triggered.connect(self.show_about)
        help_menu.addAction(about_action)

        # --- LEFT: действия шифрования ---
        left_splitter = QSplitter(Qt.Orientation.Vertical, self)
        left_splitter.setHandleWidth(1)
        left_splitter.setChildrenCollapsible(False)

        actions_widget = QWidget()
        actions_widget.setStyleSheet("background:#1f1f1f;")
        vbox = QVBoxLayout(actions_widget)
        vbox.setContentsMargins(10, 10, 10, 10)
        vbox.setSpacing(10)

        form_layout = QFormLayout()
        form_layout.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)
        form_layout.setFormAlignment(Qt.AlignmentFlag.AlignTop)

        # Encryption type
        self.encryption_type = QComboBox()
        self.encryption_type.addItems(["AES", "DES", "RSA"])
        form_layout.addRow(QLabel("Encryption type:"), self.encryption_type)

        # Mode
        self.mode_combo = QComboBox()
        self.mode_combo.addItems(["Encrypt", "Decrypt"])
        self.mode_combo.currentIndexChanged.connect(self.update_mode_fields)
        form_layout.addRow(QLabel("Mode:"), self.mode_combo)

        # Password
        self.password_edit = QLineEdit()
        self.password_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.password_edit.textChanged.connect(self.update_password_strength)
        form_layout.addRow(QLabel("Password:"), self.password_edit)

        # Confirm password
        self.confirm_edit = QLineEdit()
        self.confirm_edit.setEchoMode(QLineEdit.EchoMode.Password)
        form_layout.addRow(QLabel("Confirm password:"), self.confirm_edit)

        # Password strength indicator
        self.strength_bar = QProgressBar()
        self.strength_bar.setRange(0, 100)
        self.strength_bar.setTextVisible(True)
        form_layout.addRow(QLabel("Strength:"), self.strength_bar)

        vbox.addLayout(form_layout)

        bottom_layout = QHBoxLayout()
        self.copy_checkbox = QCheckBox("Create backup copy")
        bottom_layout.addWidget(self.copy_checkbox, alignment=Qt.AlignmentFlag.AlignLeft)

        self.run_btn = QPushButton("Encrypt")
        self.run_btn.setStyleSheet("padding:6px; font-weight:bold;")
        bottom_layout.addWidget(self.run_btn, alignment=Qt.AlignmentFlag.AlignRight)

        vbox.addLayout(bottom_layout)

        left_splitter.addWidget(actions_widget)

        # --- CENTER: просмотр файла + вкладки ---
        center_splitter = QSplitter(Qt.Orientation.Vertical, self)
        center_splitter.setHandleWidth(1)
        center_splitter.setChildrenCollapsible(False)

        self.text_edit = QPlainTextEdit()
        self.text_edit.setStyleSheet("background:#181818; color: #ccc;")

        self.center_tabs = QTabWidget()
        self.center_tabs.setStyleSheet("QTabWidget::pane { border: 0; }")

        self.info_text = QPlainTextEdit()
        self.info_text.setStyleSheet("background:#181818; border:none; color:#ccc")
        self.info_text.setReadOnly(True)
        self.center_tabs.addTab(self.info_text, "Information")

        self.used_files_table = QTableWidget()
        self.used_files_table.setColumnCount(3)
        self.used_files_table.horizontalHeader().setVisible(False)
        self.used_files_table.verticalHeader().setVisible(False)
        self.used_files_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.used_files_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.used_files_table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.used_files_table.horizontalHeader().setStretchLastSection(True)
        header = self.used_files_table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.center_tabs.addTab(self.used_files_table, "Used Files")

        center_splitter.addWidget(self.text_edit)
        center_splitter.addWidget(self.center_tabs)
        center_splitter.setSizes([500, 200])

        # --- RIGHT: проводник (file tree + recent) ---
        right_splitter = QSplitter(Qt.Orientation.Vertical, self)
        right_splitter.setHandleWidth(1)
        right_splitter.setChildrenCollapsible(False)

        # File tree
        tree_container = QWidget()
        tree_layout = QVBoxLayout(tree_container)
        tree_layout.setContentsMargins(0, 0, 0, 0)
        tree_layout.setSpacing(0)

        current_dir = QDir.currentPath()
        folder_name = os.path.basename(current_dir) or current_dir

        header1_widget = QWidget()
        header1_layout = QHBoxLayout(header1_widget)
        header1_layout.setContentsMargins(4, 4, 4, 4)
        header1_layout.setSpacing(8)

        self.chevron_icon1 = QLabel()
        self.chevron_icon1.setPixmap(QIcon('res/chevron-down.svg').pixmap(16, 16))
        header1_layout.addWidget(self.chevron_icon1)

        self.folder_label = QLabel(folder_name.upper())
        self.folder_label.setStyleSheet("font-weight: bold; color: white;")
        header1_layout.addWidget(self.folder_label)
        header1_layout.addStretch()

        header1_widget.setStyleSheet("background: #181818;")
        header1_widget.mousePressEvent = self.toggle_tree
        header1_widget.setCursor(Qt.CursorShape.PointingHandCursor)
        self.header1_widget = header1_widget
        tree_layout.addWidget(header1_widget)

        self.file_model = QFileSystemModel()
        self.file_model.setRootPath(current_dir)
        self.file_model.setFilter(QDir.Filter.AllEntries | QDir.Filter.NoDotAndDotDot)

        self.file_tree = QTreeView()
        self.file_tree.setModel(self.file_model)
        self.file_tree.setRootIndex(self.file_model.index(current_dir))
        self.file_tree.doubleClicked.connect(self.on_file_clicked)
        self.file_tree.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        for i in range(1, 4):
            self.file_tree.hideColumn(i)
        self.file_tree.header().hide()
        tree_layout.addWidget(self.file_tree)
        right_splitter.addWidget(tree_container)

        # Recent files
        recent_container = QWidget()
        recent_container_layout = QVBoxLayout(recent_container)
        recent_container_layout.setContentsMargins(0, 0, 0, 0)
        recent_container_layout.setSpacing(0)

        header2_widget = QWidget()
        header2_layout = QHBoxLayout(header2_widget)
        header2_layout.setContentsMargins(4, 4, 4, 4)
        header2_layout.setSpacing(8)

        self.chevron_icon2 = QLabel()
        self.chevron_icon2.setPixmap(QIcon('res/chevron-down.svg').pixmap(16, 16))
        header2_layout.addWidget(self.chevron_icon2)

        recent_label = QLabel("Recent Files")
        recent_label.setStyleSheet("font-weight: bold; color: white;")
        header2_layout.addWidget(recent_label)
        header2_layout.addStretch()

        header2_widget.setStyleSheet("background: #181818; ")
        header2_widget.mousePressEvent = self.toggle_recent
        header2_widget.setCursor(Qt.CursorShape.PointingHandCursor)
        self.header2_widget = header2_widget
        recent_container_layout.addWidget(header2_widget)

        self.recent_tree = QTreeWidget()
        self.recent_tree.setHeaderHidden(True)
        self.recent_tree.setStyleSheet("background:#181818; color: #ffffff;")
        self.recent_tree.itemDoubleClicked.connect(self.on_recent_file_clicked)
        self.recent_tree.setRootIsDecorated(False)
        self.recent_tree.setIndentation(10)
        recent_container_layout.addWidget(self.recent_tree)

        right_splitter.addWidget(recent_container)
        right_splitter.setSizes([400, 200])

        # --- Main splitter ---
        main_splitter = QSplitter(Qt.Orientation.Horizontal, self)
        main_splitter.setHandleWidth(1)
        main_splitter.setChildrenCollapsible(False)
        main_splitter.addWidget(left_splitter)    # действия
        main_splitter.addWidget(center_splitter)  # просмотр файла + вкладки
        main_splitter.addWidget(right_splitter)   # проводник
        main_splitter.setSizes([250, 700, 300])

        self.setCentralWidget(main_splitter)

        # --- Status bar ---
        self.statusbar = QStatusBar()
        self.setStatusBar(self.statusbar)
        self.statusbar.showMessage("Ready")

        self.update_mode_fields()

    # ==== Methods ====
    def update_mode_fields(self):
        mode = self.mode_combo.currentText()
        if mode == "Encrypt":
            self.confirm_edit.show()
            self.strength_bar.show()
            self.run_btn.setText("Encrypt")
        else:
            self.confirm_edit.hide()
            self.strength_bar.hide()
            self.run_btn.setText("Decrypt")

    def update_password_strength(self):
        pwd = self.password_edit.text()
        score = 0
        if len(pwd) >= 8:
            score += 30
        if any(c.isdigit() for c in pwd):
            score += 20
        if any(c.isupper() for c in pwd):
            score += 20
        if any(not c.isalnum() for c in pwd):
            score += 30
        self.strength_bar.setValue(min(score, 100))

    def toggle_tree(self, event=None):
        self.tree_visible = not self.tree_visible
        self.file_tree.setVisible(self.tree_visible)
        icon = 'res/chevron-down.svg' if self.tree_visible else 'res/chevron-right.svg'
        self.chevron_icon1.setPixmap(QIcon(icon).pixmap(16, 16))

    def toggle_recent(self, event=None):
        self.recent_visible = not self.recent_visible
        self.recent_tree.setVisible(self.recent_visible)
        icon = 'res/chevron-down.svg' if self.recent_visible else 'res/chevron-right.svg'
        self.chevron_icon2.setPixmap(QIcon(icon).pixmap(16, 16))

    def add_to_recent(self, file_path):
        if file_path in self.recent_files:
            self.recent_files.remove(file_path)
        self.recent_files.insert(0, file_path)
        if len(self.recent_files) > 10:
            self.recent_files = self.recent_files[:10]
        self.update_recent_list()

    def update_recent_list(self):
        self.recent_tree.clear()
        icon_provider = QFileIconProvider()
        for file_path in self.recent_files:
            if os.path.exists(file_path):
                file_name = os.path.basename(file_path)
                item = QTreeWidgetItem([file_name])
                item.setToolTip(0, file_path)
                item.setData(0, Qt.ItemDataRole.UserRole, file_path)
                file_icon = icon_provider.icon(QFileInfo(file_path))
                item.setIcon(0, file_icon)
                self.recent_tree.addTopLevelItem(item)

    def add_used_file(self, file_path):
        row = self.used_files_table.rowCount()
        self.used_files_table.insertRow(row)

        checkbox = QCheckBox()
        checkbox.setChecked(True)
        checkbox.setStyleSheet("margin-left:auto; margin-right:auto;")
        self.used_files_table.setCellWidget(row, 0, checkbox)

        number_item = QTableWidgetItem(str(row + 1))
        number_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
        self.used_files_table.setItem(row, 1, number_item)

        path_item = QTableWidgetItem(file_path)
        path_item.setToolTip(file_path)
        self.used_files_table.setItem(row, 2, path_item)

        self.used_files.append(file_path)
        self.used_files_table.resizeColumnsToContents()

    def on_recent_file_clicked(self, item, column):
        file_path = item.data(0, Qt.ItemDataRole.UserRole)
        if os.path.exists(file_path):
            self.open_files([file_path])

    def open_file_dialog(self):
        file_paths, _ = QFileDialog.getOpenFileNames(
            self, "Open File", QDir.currentPath(), "All Files (*.*)"
        )
        if file_paths:
            self.open_files(file_paths)

    def open_files(self, file_paths):
        self.used_files.clear()
        self.used_files_table.setRowCount(0)

        contents = []
        for file_path in file_paths:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
            except UnicodeDecodeError:
                try:
                    with open(file_path, 'r', encoding='cp1251') as f:
                        content = f.read()
                except:
                    content = "Failed to read file (probably a binary file)"
            except Exception as e:
                content = f"Error reading file: {str(e)}"

            contents.append(f"===== {os.path.basename(file_path)} =====\n{content}\n")
            self.add_to_recent(file_path)
            self.add_used_file(file_path)
            self.update_file_info_table(file_path)

        self.text_edit.setPlainText("\n\n".join(contents))
        if file_paths:
            self.update_statusbar(file_paths[-1])

    def update_file_info_table(self, file_path):
        file_info = QFileInfo(file_path)
        info = [
            f"Name: {file_info.fileName()}",
            f"Path: {file_info.absoluteFilePath()}",
            f"Size: {self.format_size(file_info.size())}",
            f"Extension: {file_info.suffix()}",
            f"Modified: {file_info.lastModified().toString('yyyy-MM-dd HH:mm:ss')}"
        ]
        self.info_text.setPlainText("\n".join(info))

    def on_file_clicked(self, index: QModelIndex):
        selected = self.file_tree.selectionModel().selectedIndexes()
        file_paths = []
        for idx in selected:
            path = self.file_model.filePath(idx)
            if not self.file_model.isDir(idx) and path not in file_paths:
                file_paths.append(path)
        if file_paths:
            self.open_files(file_paths)

    def format_size(self, size):
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size < 1024:
                return f"{size:.2f} {unit}"
            size /= 1024
        return f"{size:.2f} TB"

    def update_statusbar(self, file_path):
        self.statusbar.showMessage(file_path)

    def show_about(self):
        QMessageBox.about(
            self, "About Metros Software",
            "Metros Software\n\nExample app built with PyQt6."
        )


if __name__ == '__main__':
    app = QApplication([])
    app.setStyle("Fusion")
    window = MainWindow()
    window.show()
    app.exec()
