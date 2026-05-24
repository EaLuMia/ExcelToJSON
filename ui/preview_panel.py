import json
import os

from PySide6.QtWidgets import QWidget, QVBoxLayout, QTabWidget, QPlainTextEdit, QLabel
from PySide6.QtGui import QFont, QFontDatabase
from PySide6.QtCore import Qt, QTimer

from core.parser import ExcelParser


class PreviewPanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._current_file = ""
        self._debounce_timer = QTimer(self)
        self._debounce_timer.setSingleShot(True)
        self._debounce_timer.setInterval(300)
        self._debounce_timer.timeout.connect(self._do_show_preview)
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self.tab_widget = QTabWidget()
        layout.addWidget(self.tab_widget)

        self._show_placeholder()

    def _show_placeholder(self):
        self.tab_widget.clear()
        placeholder = QLabel("请在左侧选择一个 Excel 文件以预览转换结果")
        placeholder.setAlignment(Qt.AlignCenter)
        self.tab_widget.addTab(placeholder, "预览")

    def show_preview(self, file_path: str):
        if not file_path or not os.path.isfile(file_path):
            return
        self._current_file = file_path
        self._debounce_timer.start()

    def _do_show_preview(self):
        file_path = self._current_file
        if not file_path:
            return

        self.tab_widget.clear()

        try:
            parser = ExcelParser(file_path)
            data = parser.parse()
        except Exception as e:
            error_widget = QPlainTextEdit()
            error_widget.setReadOnly(True)
            error_widget.setPlainText(f"解析失败：{e}")
            error_widget.setStyleSheet("color: red;")
            self.tab_widget.addTab(error_widget, "错误")
            return

        if not data:
            empty_widget = QPlainTextEdit()
            empty_widget.setReadOnly(True)
            empty_widget.setPlainText("此文件无有效数据")
            self.tab_widget.addTab(empty_widget, "提示")
            return

        fixed_font = QFontDatabase.systemFont(QFontDatabase.FixedFont)
        fixed_font.setPointSize(10)

        for sheet_name, rows in data.items():
            text_widget = QPlainTextEdit()
            text_widget.setReadOnly(True)
            text_widget.setFont(fixed_font)
            text_widget.setLineWrapMode(QPlainTextEdit.NoWrap)
            json_str = json.dumps(rows, indent=2, ensure_ascii=False)
            text_widget.setPlainText(json_str)
            self.tab_widget.addTab(text_widget, sheet_name)

        self.tab_widget.setCurrentIndex(0)

    def clear_preview(self):
        self.tab_widget.clear()
        self._show_placeholder()
