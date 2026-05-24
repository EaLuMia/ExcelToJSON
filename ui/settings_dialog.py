from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGroupBox,
    QLineEdit, QPushButton, QLabel, QFileDialog, QMessageBox
)
from core.models import Project, ProjectManager


class SettingsDialog(QDialog):
    def __init__(self, project: Project, parent=None):
        super().__init__(parent)
        self.setWindowTitle("设置")
        self.setMinimumSize(480, 220)
        self._project = project
        self._pm = ProjectManager()
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)

        info_group = QGroupBox("当前项目")
        info_layout = QVBoxLayout(info_group)
        info_layout.addWidget(QLabel(f"名称：{self._project.name}"))
        info_layout.addWidget(QLabel(f"文件夹：{self._project.folder_path}"))
        layout.addWidget(info_group)

        path_group = QGroupBox("导出路径")
        path_layout = QHBoxLayout(path_group)
        self.path_edit = QLineEdit()
        self.path_edit.setText(self._project.output_path)
        self.path_edit.setPlaceholderText("选择 JSON 文件输出目录...")
        browse_btn = QPushButton("浏览...")
        browse_btn.clicked.connect(self._browse)
        path_layout.addWidget(self.path_edit)
        path_layout.addWidget(browse_btn)
        layout.addWidget(path_group)

        btn_layout = QHBoxLayout()
        save_btn = QPushButton("保存")
        save_btn.clicked.connect(self._save)
        cancel_btn = QPushButton("取消")
        cancel_btn.clicked.connect(self.reject)
        btn_layout.addStretch()
        btn_layout.addWidget(save_btn)
        btn_layout.addWidget(cancel_btn)
        layout.addLayout(btn_layout)

    def _browse(self):
        folder = QFileDialog.getExistingDirectory(self, "选择输出目录")
        if folder:
            self.path_edit.setText(folder)

    def _save(self):
        path = self.path_edit.text().strip()
        self._project.output_path = path
        self._pm.add_project(self._project)
        self.accept()
