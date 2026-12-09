"""Element index: every element in the film and the scenes it appears in."""

import csv

from scenecraft.compat import QtCore, QtGui, QtWidgets, Signal
from scenecraft.constants import APP_NAME, CATEGORIES
from scenecraft.model.project import Project
from scenecraft.theme import COLOR_ACCENT, COLOR_TEXT_DIM
from scenecraft.widgets import RowDelegate, category_brush, make_card


class ElementIndexTab(QtWidgets.QWidget):
    """Cross-scene index: every unique element and the scenes that need it."""

    openSceneRequested = Signal(object)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.project: Project | None = None
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)

        card = make_card("Element index")
        card_layout = card.layout()

        toolbar = QtWidgets.QHBoxLayout()
        toolbar.setSpacing(6)
        self.category_combo = QtWidgets.QComboBox()
        self.category_combo.addItem("All categories")
        self.category_combo.addItems(CATEGORIES)
        self.category_combo.currentIndexChanged.connect(self.reload)
        self.search_edit = QtWidgets.QLineEdit()
        self.search_edit.setPlaceholderText("Filter elements...")
        self.search_edit.setClearButtonEnabled(True)
        self.search_edit.textChanged.connect(self.reload)
        self.recurring_check = QtWidgets.QCheckBox("Recurring only (2+ scenes)")
        self.recurring_check.stateChanged.connect(self.reload)
        self.sort_combo = QtWidgets.QComboBox()
        self.sort_combo.addItems(["Sort by scene count", "Sort alphabetically", "Sort by category"])
        self.sort_combo.currentIndexChanged.connect(self.reload)
        self.export_button = QtWidgets.QPushButton("Export view to CSV")
        self.export_button.clicked.connect(self.export_csv)

        toolbar.addWidget(self.category_combo)
        toolbar.addWidget(self.search_edit, 1)
        toolbar.addWidget(self.recurring_check)
        toolbar.addWidget(self.sort_combo)
        toolbar.addWidget(self.export_button)
        card_layout.addLayout(toolbar)

        self.tree = QtWidgets.QTreeWidget()
        self.tree.setHeaderLabels(["Element", "Category", "Scenes", "Scene numbers"])
        self.tree.setAlternatingRowColors(True)
        self.tree.setUniformRowHeights(True)
        self.tree.setItemDelegate(RowDelegate(self.tree))
        header = self.tree.header()
        header.setSectionResizeMode(0, QtWidgets.QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(1, QtWidgets.QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(2, QtWidgets.QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(3, QtWidgets.QHeaderView.ResizeMode.Interactive)
        self.tree.setColumnWidth(1, 170)
        self.tree.setColumnWidth(2, 64)
        self.tree.setColumnWidth(3, 300)
        self.tree.itemDoubleClicked.connect(self._on_double_click)
        card_layout.addWidget(self.tree, 1)

        self.summary_label = QtWidgets.QLabel("")
        self.summary_label.setObjectName("Dim")
        card_layout.addWidget(self.summary_label)

        layout.addWidget(card)

    def set_project(self, project: Project | None) -> None:
        self.project = project
        self.reload()

    def reload(self) -> None:
        self.tree.clear()
        if not self.project:
            self.summary_label.setText("")
            return

        selected_category = (
            self.category_combo.currentText() if self.category_combo.currentIndex() > 0 else ""
        )
        query = self.search_edit.text().strip().lower()
        recurring_only = self.recurring_check.isChecked()
        index = self.project.element_index()

        rows = []
        for category, bucket in index.items():
            if selected_category and category != selected_category:
                continue
            for text, scenes in bucket.items():
                if query and query not in text.lower():
                    continue
                if recurring_only and len(scenes) < 2:
                    continue
                rows.append((text, category, scenes))

        sort_mode = self.sort_combo.currentIndex()
        if sort_mode == 0:
            rows.sort(key=lambda r: (-len(r[2]), r[0].lower()))
        elif sort_mode == 1:
            rows.sort(key=lambda r: r[0].lower())
        else:
            rows.sort(
                key=lambda r: (
                    CATEGORIES.index(r[1]) if r[1] in CATEGORIES else 99,
                    -len(r[2]),
                )
            )

        for text, category, scenes in rows:
            numbers = ", ".join(scene.number for scene in scenes)
            item = QtWidgets.QTreeWidgetItem([text, category, str(len(scenes)), numbers])
            item.setForeground(1, category_brush(category))
            item.setTextAlignment(
                2,
                QtCore.Qt.AlignmentFlag.AlignRight | QtCore.Qt.AlignmentFlag.AlignVCenter,
            )
            if len(scenes) > 1:
                item.setForeground(2, QtGui.QBrush(QtGui.QColor(COLOR_ACCENT)))
            for scene in scenes:
                child = QtWidgets.QTreeWidgetItem(
                    [
                        f"Scene {scene.number} \u2014 {scene.heading}",
                        scene.day_night,
                        "",
                        scene.location,
                    ]
                )
                child.setData(0, QtCore.Qt.ItemDataRole.UserRole, scene)
                child.setForeground(0, QtGui.QBrush(QtGui.QColor(COLOR_TEXT_DIM)))
                item.addChild(child)
            self.tree.addTopLevelItem(item)

        total_scenes = sum(len(r[2]) for r in rows)
        self.summary_label.setText(
            f"{len(rows)} unique elements \u00b7 {total_scenes} scene assignments \u00b7 "
            "double-click a scene row to open it"
        )

    def _on_double_click(self, item, _column) -> None:
        scene = item.data(0, QtCore.Qt.ItemDataRole.UserRole)
        if scene is not None:
            self.openSceneRequested.emit(scene)

    def export_csv(self) -> None:
        if not self.project or self.tree.topLevelItemCount() == 0:
            return
        path, _ = QtWidgets.QFileDialog.getSaveFileName(
            self, "Export element index", "element_index.csv", "CSV files (*.csv)"
        )
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8-sig", newline="") as handle:
                writer = csv.writer(handle)
                writer.writerow(["Element", "Category", "Scene Count", "Scenes"])
                for index in range(self.tree.topLevelItemCount()):
                    item = self.tree.topLevelItem(index)
                    writer.writerow([item.text(0), item.text(1), item.text(2), item.text(3)])
        except OSError as error:
            QtWidgets.QMessageBox.critical(self, APP_NAME, f"Could not write file:\n{error}")
            return
        QtWidgets.QMessageBox.information(self, APP_NAME, f"Element index exported to:\n{path}")
