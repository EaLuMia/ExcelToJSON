import sys
import os

from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QIcon

from core.models import ProjectManager, Project
from ui.project_dialog import ProjectDialog
from ui.main_window import MainWindow


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Excel2Json")
    app.setApplicationDisplayName("Excel 转 JSON 工具")

    icon_path = os.path.join(os.path.dirname(__file__), "resources", "icon.ico")
    if os.path.exists(icon_path):
        app.setWindowIcon(QIcon(icon_path))

    pm = ProjectManager()
    projects = pm.get_recent_projects()

    if projects:
        dialog = ProjectDialog()
        if dialog.exec() == ProjectDialog.Accepted:
            project = dialog.get_selected_project()
            if project is None:
                sys.exit(0)
        else:
            sys.exit(0)
    else:
        from PySide6.QtWidgets import QFileDialog
        folder = QFileDialog.getExistingDirectory(None, "选择项目文件夹")
        if not folder:
            sys.exit(0)
        project = Project(name=os.path.basename(folder), folder_path=folder)

    pm.touch_project(project.folder_path)
    pm.add_project(project)

    window = MainWindow(project)
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
