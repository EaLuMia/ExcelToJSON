from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QListWidget, QListWidgetItem,
    QPushButton, QLabel, QFileDialog, QMessageBox
)
from PySide6.QtCore import Qt
from core.models import Project, ProjectManager


class ProjectDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Excel 转 JSON 工具 — 选择项目")
        self.setMinimumSize(520, 380)
        self._pm = ProjectManager()
        self._selected_project: Project | None = None
        self._setup_ui()
        self._refresh_list()

    def _setup_ui(self):
        layout = QVBoxLayout(self)

        layout.addWidget(QLabel("最近打开的项目（双击可直接打开）："))

        self.list_widget = QListWidget()
        self.list_widget.itemDoubleClicked.connect(self._open_project)
        layout.addWidget(self.list_widget)

        btn_layout = QHBoxLayout()
        self.open_btn = QPushButton("打开文件夹...")
        self.open_btn.clicked.connect(self._new_project)
        self.delete_btn = QPushButton("删除项目")
        self.delete_btn.clicked.connect(self._delete_project)
        btn_layout.addWidget(self.open_btn)
        btn_layout.addWidget(self.delete_btn)
        layout.addLayout(btn_layout)

    def _refresh_list(self):
        self.list_widget.clear()
        projects = self._pm.get_recent_projects()
        for p in projects:
            text = f"{p.name}\n{p.folder_path}"
            item = QListWidgetItem(text)
            item.setData(Qt.UserRole, p)
            self.list_widget.addItem(item)

    def _new_project(self):
        folder = QFileDialog.getExistingDirectory(self, "选择项目文件夹")
        if not folder:
            return
        import os
        name = os.path.basename(folder)
        project = Project(name=name, folder_path=folder)
        self._selected_project = project
        self.accept()

    def _open_project(self):
        item = self.list_widget.currentItem()
        if item:
            self._selected_project = item.data(Qt.UserRole)
            self.accept()
        else:
            self._new_project()

    def _delete_project(self):
        item = self.list_widget.currentItem()
        if not item:
            return
        project = item.data(Qt.UserRole)
        confirm = QMessageBox.question(
            self, "确认删除",
            f"确定要从列表中移除项目 \"{project.name}\" 吗？",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        if confirm == QMessageBox.Yes:
            self._pm.remove_project(project.folder_path)
            self._refresh_list()

    def get_selected_project(self) -> Project | None:
        return self._selected_project

    @staticmethod
    def select_project(parent=None) -> Project | None:
        projects = ProjectManager().get_recent_projects()
        if projects:
            dialog = ProjectDialog(parent)
            if dialog.exec() == QDialog.Accepted:
                return dialog.get_selected_project()
        folder = QFileDialog.getExistingDirectory(parent, "选择项目文件夹")
        if folder:
            import os
            return Project(name=os.path.basename(folder), folder_path=folder)
        return None
