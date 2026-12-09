"""Main window: toolbar, tabs, status bar, drag and drop."""

from scenecraft.compat import QT_BINDING, QtCore, QtGui, QtWidgets
from scenecraft.constants import APP_NAME, APP_VERSION, ORG_NAME, PROJECT_EXTENSION
from scenecraft.model.project import Project
from scenecraft.model.scene import Scene
from scenecraft.script_import import SCRIPT_EXTENSIONS
from scenecraft.tabs.dashboard import DashboardTab
from scenecraft.tabs.element_index import ElementIndexTab
from scenecraft.tabs.scenes import ScenesTab
from scenecraft.window.files import FilesMixin


class MainWindow(FilesMixin, QtWidgets.QMainWindow):
    """Application shell: toolbar, tabs, status bar and file operations."""

    def __init__(self, initial_path: str = ""):
        super().__init__()
        self.project: Project | None = None
        self.setWindowTitle(APP_NAME)
        self.resize(1500, 900)
        self._build_ui()
        self._update_title()
        if initial_path:
            self.load_path(initial_path)

    # -- construction -----------------------------------------------------
    def _build_ui(self) -> None:
        toolbar = QtWidgets.QToolBar("Main")
        toolbar.setMovable(False)
        toolbar.setIconSize(QtCore.QSize(16, 16))
        self.addToolBar(toolbar)

        brand = QtWidgets.QLabel("  SCENECRAFT   ")
        brand.setObjectName("AppTitle")
        toolbar.addWidget(brand)

        self.action_open_xlsx = QtGui.QAction("Import Excel", self)
        self.action_open_xlsx.setShortcut(QtGui.QKeySequence.StandardKey.Open)
        self.action_open_xlsx.triggered.connect(self.import_excel)
        toolbar.addAction(self.action_open_xlsx)

        self.action_open_script = QtGui.QAction("Import Script", self)
        self.action_open_script.setToolTip("Import a screenplay (.fdx, .pdf, .txt) and build the scene list")
        self.action_open_script.triggered.connect(self.import_script)
        toolbar.addAction(self.action_open_script)

        self.action_open_project = QtGui.QAction("Open Project", self)
        self.action_open_project.triggered.connect(self.open_project)
        toolbar.addAction(self.action_open_project)

        self.action_save = QtGui.QAction("Save Project", self)
        self.action_save.setShortcut(QtGui.QKeySequence.StandardKey.Save)
        self.action_save.triggered.connect(self.save_project)
        toolbar.addAction(self.action_save)

        self.action_save_as = QtGui.QAction("Save As", self)
        self.action_save_as.triggered.connect(self.save_project_as)
        toolbar.addAction(self.action_save_as)

        toolbar.addSeparator()

        export_button = QtWidgets.QToolButton()
        export_button.setText("Export")
        export_button.setPopupMode(QtWidgets.QToolButton.ToolButtonPopupMode.InstantPopup)
        export_menu = QtWidgets.QMenu(export_button)
        export_menu.addAction("Department report (.xlsx)", self.export_department_report)
        export_menu.addAction("Scene workbook (.xlsx)", self.export_scene_workbook)
        export_menu.addAction("Flat breakdown (.csv)", self.export_flat_csv)
        export_menu.addSeparator()
        export_menu.addAction("Printable report - all scenes (.html)", lambda: self.export_html(False))
        export_menu.addAction("Printable report - filtered scenes (.html)", lambda: self.export_html(True))
        export_button.setMenu(export_menu)
        toolbar.addWidget(export_button)

        spacer = QtWidgets.QWidget()
        spacer.setSizePolicy(
            QtWidgets.QSizePolicy.Policy.Expanding,
            QtWidgets.QSizePolicy.Policy.Preferred,
        )
        toolbar.addWidget(spacer)

        self.action_about = QtGui.QAction("About", self)
        self.action_about.triggered.connect(self.show_about)
        toolbar.addAction(self.action_about)

        # Tabs.
        self.tabs = QtWidgets.QTabWidget()
        self.scenes_tab = ScenesTab()
        self.index_tab = ElementIndexTab()
        self.dashboard_tab = DashboardTab()
        self.tabs.addTab(self.scenes_tab, "Scenes")
        self.tabs.addTab(self.index_tab, "Element Index")
        self.tabs.addTab(self.dashboard_tab, "Dashboard")
        self.tabs.currentChanged.connect(self._on_tab_changed)
        self.setCentralWidget(self.tabs)

        self.scenes_tab.projectEdited.connect(self._on_project_edited)
        self.index_tab.openSceneRequested.connect(self._open_scene)
        self.dashboard_tab.openSceneRequested.connect(self._open_scene)

        # Status bar.
        self.status = self.statusBar()
        self.status.showMessage("Import a screenplay or an Excel breakdown to begin.")
        self.setAcceptDrops(True)

        # Shortcuts.
        find_shortcut = QtGui.QShortcut(QtGui.QKeySequence.StandardKey.Find, self)
        find_shortcut.activated.connect(self._focus_search)

    # -- helpers ----------------------------------------------------------
    def _update_title(self) -> None:
        if not self.project:
            self.setWindowTitle(f"{APP_NAME} {APP_VERSION}")
            return
        marker = " *" if self.project.dirty else ""
        source = self.project.project_path or self.project.source_path
        self.setWindowTitle(f"{APP_NAME} {APP_VERSION}  \u2014  {self.project.title}{marker}   [{source}]")

    def _update_status(self) -> None:
        if not self.project:
            self.status.showMessage("No project loaded.")
            return
        statuses = self.project.status_counts()
        self.status.showMessage(
            f"{len(self.project.scenes)} scenes  \u00b7  {self.project.total_elements()} elements  \u00b7  "
            f"{sum(s.count('Visual Effects (VFX)') for s in self.project.scenes)} VFX elements  \u00b7  "
            f"{statuses.get('Confirmed', 0)} confirmed / {statuses.get('Pending', 0)} pending  \u00b7  "
            f"binding: {QT_BINDING}"
        )

    def _set_project(self, project: Project) -> None:
        self.project = project
        self.scenes_tab.set_project(project)
        self.index_tab.set_project(project)
        self.dashboard_tab.set_project(project)
        self._update_title()
        self._update_status()

    def _on_project_edited(self) -> None:
        if self.project:
            self.project.dirty = True
        self._update_title()
        self._update_status()

    def _on_tab_changed(self, index: int) -> None:
        widget = self.tabs.widget(index)
        if widget is self.dashboard_tab:
            self.dashboard_tab.refresh()
        elif widget is self.index_tab:
            self.index_tab.reload()

    def _open_scene(self, scene: Scene) -> None:
        self.tabs.setCurrentWidget(self.scenes_tab)
        self.scenes_tab.open_scene(scene)

    def _focus_search(self) -> None:
        self.tabs.setCurrentWidget(self.scenes_tab)
        self.scenes_tab.focus_search()

    def _confirm_discard(self) -> bool:
        if not self.project or not self.project.dirty:
            return True
        answer = QtWidgets.QMessageBox.question(
            self,
            APP_NAME,
            "This project has unsaved changes. Save before continuing?",
            QtWidgets.QMessageBox.StandardButton.Save
            | QtWidgets.QMessageBox.StandardButton.Discard
            | QtWidgets.QMessageBox.StandardButton.Cancel,
        )
        if answer == QtWidgets.QMessageBox.StandardButton.Save:
            return self.save_project()
        return answer == QtWidgets.QMessageBox.StandardButton.Discard

    # -- file operations --------------------------------------------------
    def load_path(self, path: str) -> None:
        lowered = path.lower()
        if lowered.endswith((".xlsx", ".xlsm")):
            self._import_excel_path(path)
        elif lowered.endswith((PROJECT_EXTENSION, ".json")):
            self._open_project_path(path)
        elif lowered.endswith(SCRIPT_EXTENSIONS):
            self._import_script_path(path)

    # -- drag and drop ----------------------------------------------------
    def dragEnterEvent(self, event) -> None:
        urls = event.mimeData().urls() if event.mimeData().hasUrls() else []
        known = (".xlsx", ".xlsm", PROJECT_EXTENSION, ".json") + SCRIPT_EXTENSIONS
        if any(url.toLocalFile().lower().endswith(known) for url in urls):
            event.acceptProposedAction()

    def dropEvent(self, event) -> None:
        for url in event.mimeData().urls():
            path = url.toLocalFile()
            if path and self._confirm_discard():
                self.load_path(path)
                break
        event.acceptProposedAction()

    # -- misc -------------------------------------------------------------
    def show_about(self) -> None:
        QtWidgets.QMessageBox.about(
            self,
            f"About {APP_NAME}",
            f"<b>{APP_NAME}</b> {APP_VERSION}<br>"
            f"{ORG_NAME}<br><br>"
            "Script breakdown browser, editor and reporting tool.<br>"
            "Imports one-sheet-per-scene Excel breakdowns, indexes every element "
            "across scenes and exports department reports.<br><br>"
            f"Qt binding: {QT_BINDING}",
        )

    def closeEvent(self, event) -> None:
        if self._confirm_discard():
            event.accept()
        else:
            event.ignore()
