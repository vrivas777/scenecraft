"""Filterable list of scenes."""

from scenecraft.compat import QtCore, QtGui, QtWidgets, Signal
from scenecraft.constants import CATEGORIES, DAY_NIGHT_COLORS
from scenecraft.model.project import Project
from scenecraft.model.scene import Scene
from scenecraft.theme import COLOR_ACCENT, COLOR_TEXT_DIM
from scenecraft.widgets import RowDelegate


class SceneListPanel(QtWidgets.QWidget):
    """Filterable list of every scene in the project."""

    sceneSelected = Signal(object)
    filterChanged = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.project: Project | None = None
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        title = QtWidgets.QLabel("SCENES")
        title.setObjectName("SectionTitle")
        layout.addWidget(title)

        self.search_edit = QtWidgets.QLineEdit()
        self.search_edit.setPlaceholderText("Search scenes, elements, notes...")
        self.search_edit.setClearButtonEnabled(True)
        self.search_edit.textChanged.connect(self.apply_filters)
        layout.addWidget(self.search_edit)

        filter_row = QtWidgets.QHBoxLayout()
        filter_row.setSpacing(6)
        self.daynight_combo = QtWidgets.QComboBox()
        self.location_combo = QtWidgets.QComboBox()
        self.category_combo = QtWidgets.QComboBox()
        for combo, placeholder in (
            (self.daynight_combo, "Any D/N"),
            (self.location_combo, "Any location"),
            (self.category_combo, "Any category"),
        ):
            combo.addItem(placeholder)
            combo.currentIndexChanged.connect(self.apply_filters)
            filter_row.addWidget(combo)
        layout.addLayout(filter_row)

        self.tree = QtWidgets.QTreeWidget()
        self.tree.setHeaderLabels(["#", "Scene Heading", "D/N", "Elem", "VFX"])
        self.tree.setRootIsDecorated(False)
        self.tree.setAlternatingRowColors(True)
        self.tree.setUniformRowHeights(True)
        self.tree.setItemDelegate(RowDelegate(self.tree))
        self.tree.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectionBehavior.SelectRows)
        header = self.tree.header()
        header.setSectionResizeMode(0, QtWidgets.QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(1, QtWidgets.QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(2, QtWidgets.QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(3, QtWidgets.QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(4, QtWidgets.QHeaderView.ResizeMode.Fixed)
        self.tree.setColumnWidth(0, 46)
        self.tree.setColumnWidth(2, 54)
        self.tree.setColumnWidth(3, 50)
        self.tree.setColumnWidth(4, 44)
        self.tree.currentItemChanged.connect(self._on_current_changed)
        layout.addWidget(self.tree, 1)

        self.count_label = QtWidgets.QLabel("")
        self.count_label.setObjectName("Dim")
        layout.addWidget(self.count_label)

    # -- data -------------------------------------------------------------
    def set_project(self, project: Project | None) -> None:
        self.project = project
        self._reload_filter_values()
        self.reload()

    def _reload_filter_values(self) -> None:
        for combo, values, placeholder in (
            (
                self.daynight_combo,
                self.project.day_night_values() if self.project else [],
                "Any D/N",
            ),
            (
                self.location_combo,
                self.project.locations() if self.project else [],
                "Any location",
            ),
            (self.category_combo, CATEGORIES, "Any category"),
        ):
            combo.blockSignals(True)
            combo.clear()
            combo.addItem(placeholder)
            combo.addItems(values)
            combo.setCurrentIndex(0)
            combo.blockSignals(False)

    def reload(self) -> None:
        current = self.current_scene()
        self.tree.clear()
        if not self.project:
            self.count_label.setText("")
            return

        for scene in self.project.scenes:
            vfx = scene.count("Visual Effects (VFX)")
            item = QtWidgets.QTreeWidgetItem(
                [
                    scene.number,
                    scene.heading or "(no heading)",
                    scene.day_night,
                    str(scene.count()),
                    str(vfx) if vfx else "",
                ]
            )
            item.setData(0, QtCore.Qt.ItemDataRole.UserRole, scene)
            item.setForeground(0, QtGui.QBrush(QtGui.QColor(COLOR_ACCENT)))
            item.setForeground(3, QtGui.QBrush(QtGui.QColor(COLOR_TEXT_DIM)))
            if vfx:
                item.setForeground(4, QtGui.QBrush(QtGui.QColor(COLOR_ACCENT)))
            item.setForeground(
                2,
                QtGui.QBrush(QtGui.QColor(DAY_NIGHT_COLORS.get(scene.day_night, COLOR_TEXT_DIM))),
            )
            if scene.day_night_raw and scene.day_night_raw.strip() != scene.day_night:
                item.setToolTip(2, f"Source workbook value: {scene.day_night_raw}")
            item.setTextAlignment(
                3,
                QtCore.Qt.AlignmentFlag.AlignRight | QtCore.Qt.AlignmentFlag.AlignVCenter,
            )
            item.setTextAlignment(
                4,
                QtCore.Qt.AlignmentFlag.AlignRight | QtCore.Qt.AlignmentFlag.AlignVCenter,
            )
            self.tree.addTopLevelItem(item)

        self.apply_filters()
        if current:
            self.select_scene(current)
        elif self.tree.topLevelItemCount():
            self.tree.setCurrentItem(self.tree.topLevelItem(0))

    # -- filtering --------------------------------------------------------
    def apply_filters(self) -> None:
        if not self.project:
            return
        query = self.search_edit.text().strip().lower()
        day_night = self.daynight_combo.currentText() if self.daynight_combo.currentIndex() > 0 else ""
        location = self.location_combo.currentText() if self.location_combo.currentIndex() > 0 else ""
        category = self.category_combo.currentText() if self.category_combo.currentIndex() > 0 else ""

        visible = 0
        for index in range(self.tree.topLevelItemCount()):
            item = self.tree.topLevelItem(index)
            scene = item.data(0, QtCore.Qt.ItemDataRole.UserRole)
            show = True
            if query and query not in scene.searchable_text():
                show = False
            if day_night and scene.day_night != day_night:
                show = False
            if location and scene.location != location:
                show = False
            if category and scene.count(category) == 0:
                show = False
            item.setHidden(not show)
            visible += 1 if show else 0

        total = len(self.project.scenes)
        self.count_label.setText(f"{visible} of {total} scenes shown")
        self.filterChanged.emit()

    def visible_scenes(self) -> list[Scene]:
        scenes = []
        for index in range(self.tree.topLevelItemCount()):
            item = self.tree.topLevelItem(index)
            if not item.isHidden():
                scenes.append(item.data(0, QtCore.Qt.ItemDataRole.UserRole))
        return scenes

    # -- selection --------------------------------------------------------
    def current_scene(self) -> Scene | None:
        item = self.tree.currentItem()
        return item.data(0, QtCore.Qt.ItemDataRole.UserRole) if item else None

    def select_scene(self, scene: Scene) -> None:
        for index in range(self.tree.topLevelItemCount()):
            item = self.tree.topLevelItem(index)
            if item.data(0, QtCore.Qt.ItemDataRole.UserRole) is scene:
                item.setHidden(False)
                self.tree.setCurrentItem(item)
                self.tree.scrollToItem(item)
                return

    def refresh_row(self, scene: Scene) -> None:
        for index in range(self.tree.topLevelItemCount()):
            item = self.tree.topLevelItem(index)
            if item.data(0, QtCore.Qt.ItemDataRole.UserRole) is scene:
                vfx = scene.count("Visual Effects (VFX)")
                item.setText(0, scene.number)
                item.setText(1, scene.heading or "(no heading)")
                item.setText(2, scene.day_night)
                item.setText(3, str(scene.count()))
                item.setText(4, str(vfx) if vfx else "")
                return

    def _on_current_changed(self, current, _previous) -> None:
        scene = current.data(0, QtCore.Qt.ItemDataRole.UserRole) if current else None
        self.sceneSelected.emit(scene)
