import os
from pathlib import Path

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QTreeView, QPushButton, QMenu, QMessageBox,
    QAbstractItemView
)
from PySide6.QtGui import QStandardItemModel, QStandardItem, QIcon, QAction
from PySide6.QtCore import Qt, Signal

EXCEL_EXTS = {".csv", ".xls", ".xlsx", ".xlsm"}


class FileTreeWidget(QWidget):
    file_selected = Signal(str)
    export_all_requested = Signal()
    export_selected_requested = Signal(list)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._root_path = ""
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self.tree = QTreeView()
        self.model = QStandardItemModel()
        self.model.setHorizontalHeaderLabels(["名称"])
        self.tree.setModel(self.model)
        self.tree.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.tree.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.tree.setContextMenuPolicy(Qt.CustomContextMenu)
        self.tree.clicked.connect(self._on_clicked)
        self.tree.customContextMenuRequested.connect(self._on_context_menu)

        layout.addWidget(self.tree)

        self.export_all_btn = QPushButton("全部导出")
        self.export_all_btn.clicked.connect(self._on_export_all)
        layout.addWidget(self.export_all_btn)

    def set_root_folder(self, path: str):
        self._root_path = path
        self.model.clear()
        self.model.setHorizontalHeaderLabels(["名称"])
        if not path or not os.path.isdir(path):
            return
        root_item = self.model.invisibleRootItem()
        self._scan_directory(path, root_item)
        self.tree.expandToDepth(0)

    def _scan_directory(self, dir_path: str, parent_item: QStandardItem):
        try:
            entries = sorted(os.listdir(dir_path), key=lambda x: (not os.path.isdir(os.path.join(dir_path, x)), x.lower()))
        except PermissionError:
            return

        for entry in entries:
            full_path = os.path.join(dir_path, entry)
            if os.path.isdir(full_path):
                dir_item = QStandardItem(entry)
                dir_item.setEditable(False)
                self._scan_directory(full_path, dir_item)
                if dir_item.rowCount() > 0:
                    parent_item.appendRow(dir_item)
            else:
                if entry.startswith("~$"):
                    continue
                ext = Path(entry).suffix.lower()
                if ext in EXCEL_EXTS:
                    file_item = QStandardItem(entry)
                    file_item.setEditable(False)
                    file_item.setData(full_path, Qt.UserRole)
                    parent_item.appendRow(file_item)

    def _on_clicked(self, index):
        item = self.model.itemFromIndex(index)
        if not item:
            return
        path = item.data(Qt.UserRole)
        if path:
            self.file_selected.emit(path)

    def _on_context_menu(self, pos):
        indexes = self.tree.selectedIndexes()
        selected_files = []
        seen = set()
        for idx in indexes:
            item = self.model.itemFromIndex(idx)
            if item:
                path = item.data(Qt.UserRole)
                if path and path not in seen:
                    seen.add(path)
                    selected_files.append(path)

        if not selected_files:
            return

        menu = QMenu(self)
        action = QAction("部分导出", self)
        action.triggered.connect(lambda: self._on_export_selected(selected_files))
        menu.addAction(action)
        menu.exec(self.tree.viewport().mapToGlobal(pos))

    def _on_export_all(self):
        self.export_all_requested.emit()

    def _on_export_selected(self, files: list[str]):
        self.export_selected_requested.emit(files)

    def get_all_files(self) -> list[str]:
        result = []
        def walk(item):
            for i in range(item.rowCount()):
                child = item.child(i)
                path = child.data(Qt.UserRole)
                if path:
                    result.append(path)
                else:
                    walk(child)
        walk(self.model.invisibleRootItem())
        return result
