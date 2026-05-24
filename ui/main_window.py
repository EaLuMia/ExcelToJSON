import os
import time

from PySide6.QtWidgets import (
    QMainWindow, QSplitter, QMenuBar, QStatusBar, QToolBar,
    QMessageBox, QFileDialog
)
from PySide6.QtGui import QAction, QIcon
from PySide6.QtCore import Qt

from core.models import Project, ProjectManager
from core.exporter import export_all, export_selected
from ui.file_tree import FileTreeWidget
from ui.preview_panel import PreviewPanel
from ui.settings_dialog import SettingsDialog
from ui.project_dialog import ProjectDialog


class MainWindow(QMainWindow):
    def __init__(self, project: Project):
        super().__init__()
        self._project = project
        self._pm = ProjectManager()
        self._setup_ui()
        self._connect_signals()
        self._load_project()

    def _setup_ui(self):
        self.setWindowTitle(f"Excel 转 JSON 工具 — {self._project.name}")
        self.setMinimumSize(960, 640)
        self.resize(1200, 750)

        self._setup_menu_bar()
        self._setup_tool_bar()

        splitter = QSplitter(Qt.Horizontal)
        self.file_tree = FileTreeWidget()
        self.preview_panel = PreviewPanel()
        splitter.addWidget(self.file_tree)
        splitter.addWidget(self.preview_panel)
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 3)
        splitter.setSizes([300, 900])
        self.setCentralWidget(splitter)

        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_label = ""
        self.status_label_output = ""
        self.status_bar.showMessage("就绪")

    def _setup_menu_bar(self):
        menu_bar = self.menuBar()

        file_menu = menu_bar.addMenu("文件(&F)")

        open_action = QAction("打开文件夹(&O)...", self)
        open_action.setShortcut("Ctrl+O")
        open_action.triggered.connect(self._open_folder)
        file_menu.addAction(open_action)

        settings_action = QAction("设置(&S)...", self)
        settings_action.triggered.connect(self._open_settings)
        file_menu.addAction(settings_action)

        file_menu.addSeparator()

        exit_action = QAction("退出(&Q)", self)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        help_menu = menu_bar.addMenu("帮助(&H)")
        about_action = QAction("关于(&A)", self)
        about_action.triggered.connect(self._show_about)
        help_menu.addAction(about_action)

    def _setup_tool_bar(self):
        toolbar = QToolBar("工具栏")
        self.addToolBar(toolbar)

        open_action = toolbar.addAction("打开文件夹")
        open_action.triggered.connect(self._open_folder)

        toolbar.addSeparator()

        settings_action = toolbar.addAction("设置")
        settings_action.triggered.connect(self._open_settings)

    def _connect_signals(self):
        self.file_tree.file_selected.connect(self.preview_panel.show_preview)
        self.file_tree.export_all_requested.connect(self._do_export_all)
        self.file_tree.export_selected_requested.connect(self._do_export_selected)

    def _load_project(self):
        self._pm.touch_project(self._project.folder_path)
        self.file_tree.set_root_folder(self._project.folder_path)
        self._update_status()

    def _update_status(self):
        parts = [f"当前文件夹：{self._project.folder_path}"]
        if self._project.output_path:
            parts.append(f"导出路径：{self._project.output_path}")
        self.status_bar.showMessage("  |  ".join(parts))

    def _open_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "选择文件夹")
        if not folder:
            return
        import os as _os
        self._project = Project(
            name=_os.path.basename(folder), folder_path=folder
        )
        self._load_project()
        self.setWindowTitle(f"Excel 转 JSON 工具 — {self._project.name}")

    def _open_settings(self):
        dialog = SettingsDialog(self._project, self)
        if dialog.exec() == SettingsDialog.Accepted:
            self._update_status()

    def _do_export_all(self):
        if not self._project.output_path:
            reply = QMessageBox.question(
                self, "未设置输出路径",
                "尚未配置输出路径，是否现在设置？",
                QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes
            )
            if reply == QMessageBox.Yes:
                self._open_settings()
                if not self._project.output_path:
                    return
            else:
                return

        self.status_bar.showMessage("正在全部导出...")
        errors = export_all(self._project.folder_path, self._project.output_path)
        self._show_export_result(errors)
        self._update_status()

    def _do_export_selected(self, files: list[str]):
        if not self._project.output_path:
            reply = QMessageBox.question(
                self, "未设置输出路径",
                "尚未配置输出路径，是否现在设置？",
                QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes
            )
            if reply == QMessageBox.Yes:
                self._open_settings()
                if not self._project.output_path:
                    return
            else:
                return

        self.status_bar.showMessage(f"正在导出 {len(files)} 个文件...")
        errors = export_selected(files, self._project.folder_path, self._project.output_path)
        self._show_export_result(errors)
        self._update_status()

    def _show_export_result(self, errors: list[tuple[str, str]]):
        if not errors:
            QMessageBox.information(self, "导出完成", "所有文件导出成功。")
            self.status_bar.showMessage("导出完成")
        else:
            msg = f"导出完成，{len(errors)} 个文件失败：\n\n"
            for path, err in errors[:10]:
                msg += f"• {os.path.basename(path)}: {err}\n"
            if len(errors) > 10:
                msg += f"\n... 及其他 {len(errors) - 10} 个错误"
            QMessageBox.warning(self, "导出结果", msg)
            self.status_bar.showMessage(f"导出完成，{len(errors)} 个失败")

    def _show_about(self):
        QMessageBox.about(
            self, "关于",
            "Excel 转 JSON 工具 v1.0\n\n"
            "将 Excel 族文件 (csv/xls/xlsx/xlsm)\n"
            "按指定规则转换为 JSON 格式。\n\n"
            "© 2026"
        )
