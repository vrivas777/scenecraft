"""Opening, importing, saving and exporting breakdowns (screenplay, Excel, JSON, reports)."""

import os

from scenecraft.compat import QtCore, QtWidgets
from scenecraft.constants import APP_NAME, PROJECT_EXTENSION
from scenecraft.model.project import Project
from scenecraft.script_import import ScriptIO
from scenecraft.workbook import WorkbookIO


class FilesMixin:
    """Opening, importing, saving and exporting breakdowns (screenplay, Excel, JSON, reports)."""

    # -- screenplay import ------------------------------------------------
    def import_script(self) -> None:
        if not self._confirm_discard():
            return
        path, _ = QtWidgets.QFileDialog.getOpenFileName(self, "Import screenplay", "", ScriptIO.FILE_FILTER)
        if path:
            self._import_script_path(path)

    def _import_script_path(self, path: str) -> None:
        QtWidgets.QApplication.setOverrideCursor(QtCore.Qt.CursorShape.WaitCursor)
        try:
            project = ScriptIO.import_script(path)
        except Exception as error:  # noqa: BLE001 - surfaced to the user
            QtWidgets.QApplication.restoreOverrideCursor()
            QtWidgets.QMessageBox.critical(self, APP_NAME, f"Could not import the screenplay:\n{error}")
            return
        QtWidgets.QApplication.restoreOverrideCursor()

        if not project.scenes:
            QtWidgets.QMessageBox.warning(
                self,
                APP_NAME,
                "No scene headings were found in this screenplay.",
            )
            return
        self._set_project(project)
        self.project.dirty = True
        self._update_title()
        summary = ScriptIO.summary(project)
        self.status.showMessage(summary.replace("\n", "  "), 10000)

        message = (
            f"{summary}\n\n"
            "Cast comes from the dialogue and is reliable. Items marked "
            "'Auto - review' were guessed from capitalised words in the "
            "action and are all Pending - confirm or delete them as you go."
        )
        warning = getattr(project, "highlight_warning", "")
        if warning:
            message += f"\n\nHighlights could not be read:\n{warning}"
        QtWidgets.QMessageBox.information(self, APP_NAME, message)

    def import_excel(self) -> None:
        if not self._confirm_discard():
            return
        path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self, "Import breakdown workbook", "", "Excel files (*.xlsx *.xlsm)"
        )
        if path:
            self._import_excel_path(path)

    def _import_excel_path(self, path: str) -> None:
        QtWidgets.QApplication.setOverrideCursor(QtCore.Qt.CursorShape.WaitCursor)
        try:
            project = WorkbookIO.import_xlsx(path)
        except Exception as error:  # noqa: BLE001 - surfaced to the user
            QtWidgets.QApplication.restoreOverrideCursor()
            QtWidgets.QMessageBox.critical(self, APP_NAME, f"Could not import the workbook:\n{error}")
            return
        QtWidgets.QApplication.restoreOverrideCursor()

        if not project.scenes:
            QtWidgets.QMessageBox.warning(self, APP_NAME, "No scene sheets were found in this workbook.")
            return
        self._set_project(project)
        normalized = project.normalized_day_night_count()
        message = f"Imported {len(project.scenes)} scenes and {project.total_elements()} elements."
        if normalized:
            message += f"  Normalized {normalized} Day/Night values."
        self.status.showMessage(message, 8000)

    def open_project(self) -> None:
        if not self._confirm_discard():
            return
        path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self,
            "Open project",
            "",
            f"Breakdown projects (*{PROJECT_EXTENSION} *.json)",
        )
        if path:
            self._open_project_path(path)

    def _open_project_path(self, path: str) -> None:
        try:
            project = Project.load_json(path)
        except Exception as error:  # noqa: BLE001
            QtWidgets.QMessageBox.critical(self, APP_NAME, f"Could not open the project:\n{error}")
            return
        self._set_project(project)

    def save_project(self) -> bool:
        if not self.project:
            return False
        if not self.project.project_path:
            return self.save_project_as()
        try:
            self.project.save_json(self.project.project_path)
        except OSError as error:
            QtWidgets.QMessageBox.critical(self, APP_NAME, f"Could not save:\n{error}")
            return False
        self._update_title()
        self.status.showMessage(f"Project saved to {self.project.project_path}", 5000)
        return True

    def save_project_as(self) -> bool:
        if not self.project:
            return False
        suggested = os.path.splitext(self.project.source_path or self.project.title)[0]
        path, _ = QtWidgets.QFileDialog.getSaveFileName(
            self,
            "Save project",
            suggested + PROJECT_EXTENSION,
            f"Breakdown projects (*{PROJECT_EXTENSION})",
        )
        if not path:
            return False
        if not path.lower().endswith(PROJECT_EXTENSION):
            path += PROJECT_EXTENSION
        try:
            self.project.save_json(path)
        except OSError as error:
            QtWidgets.QMessageBox.critical(self, APP_NAME, f"Could not save:\n{error}")
            return False
        self._update_title()
        self.status.showMessage(f"Project saved to {path}", 5000)
        return True

    # -- exports ----------------------------------------------------------
    def _ask_save_path(self, caption: str, default_name: str, file_filter: str) -> str:
        base = os.path.dirname(self.project.source_path or "") if self.project else ""
        path, _ = QtWidgets.QFileDialog.getSaveFileName(
            self, caption, os.path.join(base, default_name), file_filter
        )
        return path

    def _require_project(self) -> bool:
        if not self.project:
            QtWidgets.QMessageBox.information(self, APP_NAME, "Import a breakdown first.")
            return False
        return True

    def export_department_report(self) -> None:
        if not self._require_project():
            return
        path = self._ask_save_path(
            "Export department report",
            f"{self.project.title}_Department_Report.xlsx",
            "Excel files (*.xlsx)",
        )
        if not path:
            return
        self._run_export(WorkbookIO.export_department_report, path)

    def export_scene_workbook(self) -> None:
        if not self._require_project():
            return
        path = self._ask_save_path(
            "Export scene workbook",
            f"{self.project.title}_Updated.xlsx",
            "Excel files (*.xlsx)",
        )
        if not path:
            return
        self._run_export(WorkbookIO.export_scene_workbook, path)

    def export_flat_csv(self) -> None:
        if not self._require_project():
            return
        path = self._ask_save_path(
            "Export flat breakdown",
            f"{self.project.title}_Flat.csv",
            "CSV files (*.csv)",
        )
        if not path:
            return
        self._run_export(WorkbookIO.export_flat_csv, path)

    def export_html(self, filtered: bool) -> None:
        if not self._require_project():
            return
        scenes = self.scenes_tab.list_panel.visible_scenes() if filtered else None
        if filtered and not scenes:
            QtWidgets.QMessageBox.information(self, APP_NAME, "No scenes match the current filters.")
            return
        suffix = "_Filtered" if filtered else ""
        path = self._ask_save_path(
            "Export printable report",
            f"{self.project.title}{suffix}_Report.html",
            "HTML files (*.html)",
        )
        if not path:
            return

        def export(project, target):
            WorkbookIO.export_html_report(project, target, scenes)

        self._run_export(export, path)

    def _run_export(self, function, path: str) -> None:
        QtWidgets.QApplication.setOverrideCursor(QtCore.Qt.CursorShape.WaitCursor)
        try:
            function(self.project, path)
        except Exception as error:  # noqa: BLE001
            QtWidgets.QApplication.restoreOverrideCursor()
            QtWidgets.QMessageBox.critical(self, APP_NAME, f"Export failed:\n{error}")
            return
        QtWidgets.QApplication.restoreOverrideCursor()
        self.status.showMessage(f"Exported to {path}", 6000)
        QtWidgets.QMessageBox.information(self, APP_NAME, f"Exported to:\n{path}")
