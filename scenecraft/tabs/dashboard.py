"""Dashboard: totals, department load and the heaviest scenes."""

from collections import Counter

from scenecraft.compat import QtCore, QtGui, QtWidgets, Signal
from scenecraft.constants import CATEGORY_COLORS
from scenecraft.model.project import Project
from scenecraft.theme import COLOR_ACCENT, COLOR_PANEL_ALT
from scenecraft.widgets import StatCard, category_brush, make_card


class DashboardTab(QtWidgets.QWidget):
    """Production overview: totals, department load and heaviest scenes."""

    openSceneRequested = Signal(object)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.project: Project | None = None
        self._build_ui()

    def _build_ui(self) -> None:
        outer = QtWidgets.QVBoxLayout(self)
        outer.setContentsMargins(12, 12, 12, 12)
        outer.setSpacing(10)

        stats_row = QtWidgets.QHBoxLayout()
        stats_row.setSpacing(10)
        self.stat_scenes = StatCard("Scenes")
        self.stat_elements = StatCard("Elements")
        self.stat_vfx = StatCard("VFX scenes")
        self.stat_vfx_elements = StatCard("VFX elements")
        self.stat_locations = StatCard("Locations")
        self.stat_night = StatCard("Night scenes")
        self.stat_confirmed = StatCard("Confirmed")
        for card in (
            self.stat_scenes,
            self.stat_elements,
            self.stat_vfx,
            self.stat_vfx_elements,
            self.stat_locations,
            self.stat_night,
            self.stat_confirmed,
        ):
            stats_row.addWidget(card)
        outer.addLayout(stats_row)

        body = QtWidgets.QHBoxLayout()
        body.setSpacing(10)

        # Department load.
        dept_card = make_card("Department load")
        self.dept_table = QtWidgets.QTableWidget(0, 3)
        self.dept_table.setHorizontalHeaderLabels(["Department", "Elements", "Coverage"])
        self.dept_table.verticalHeader().setVisible(False)
        self.dept_table.setEditTriggers(QtWidgets.QAbstractItemView.EditTrigger.NoEditTriggers)
        self.dept_table.setSelectionMode(QtWidgets.QAbstractItemView.SelectionMode.NoSelection)
        self.dept_table.setAlternatingRowColors(True)
        dept_header = self.dept_table.horizontalHeader()
        dept_header.setSectionResizeMode(0, QtWidgets.QHeaderView.ResizeMode.Stretch)
        dept_header.setSectionResizeMode(1, QtWidgets.QHeaderView.ResizeMode.Fixed)
        dept_header.setSectionResizeMode(2, QtWidgets.QHeaderView.ResizeMode.Fixed)
        self.dept_table.setColumnWidth(1, 80)
        self.dept_table.setColumnWidth(2, 150)
        dept_card.layout().addWidget(self.dept_table)
        body.addWidget(dept_card, 3)

        # Locations.
        loc_card = make_card("Locations")
        self.location_table = QtWidgets.QTableWidget(0, 2)
        self.location_table.setHorizontalHeaderLabels(["Location", "Scenes"])
        self.location_table.verticalHeader().setVisible(False)
        self.location_table.setEditTriggers(QtWidgets.QAbstractItemView.EditTrigger.NoEditTriggers)
        self.location_table.setAlternatingRowColors(True)
        loc_header = self.location_table.horizontalHeader()
        loc_header.setSectionResizeMode(0, QtWidgets.QHeaderView.ResizeMode.Stretch)
        loc_header.setSectionResizeMode(1, QtWidgets.QHeaderView.ResizeMode.Fixed)
        self.location_table.setColumnWidth(1, 70)
        loc_card.layout().addWidget(self.location_table)
        body.addWidget(loc_card, 2)

        # Heaviest scenes.
        heavy_card = make_card("Heaviest scenes")
        self.heavy_table = QtWidgets.QTableWidget(0, 4)
        self.heavy_table.setHorizontalHeaderLabels(["#", "Heading", "Elem", "VFX"])
        self.heavy_table.verticalHeader().setVisible(False)
        self.heavy_table.setEditTriggers(QtWidgets.QAbstractItemView.EditTrigger.NoEditTriggers)
        self.heavy_table.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectionBehavior.SelectRows)
        self.heavy_table.setAlternatingRowColors(True)
        heavy_header = self.heavy_table.horizontalHeader()
        heavy_header.setSectionResizeMode(0, QtWidgets.QHeaderView.ResizeMode.Fixed)
        heavy_header.setSectionResizeMode(1, QtWidgets.QHeaderView.ResizeMode.Stretch)
        heavy_header.setSectionResizeMode(2, QtWidgets.QHeaderView.ResizeMode.Fixed)
        heavy_header.setSectionResizeMode(3, QtWidgets.QHeaderView.ResizeMode.Fixed)
        self.heavy_table.setColumnWidth(0, 44)
        self.heavy_table.setColumnWidth(2, 56)
        self.heavy_table.setColumnWidth(3, 50)
        self.heavy_table.cellDoubleClicked.connect(self._on_heavy_double_click)
        heavy_card.layout().addWidget(self.heavy_table)
        hint = QtWidgets.QLabel("Double-click a scene to open it in the Scenes tab.")
        hint.setObjectName("Dim")
        heavy_card.layout().addWidget(hint)
        body.addWidget(heavy_card, 3)

        outer.addLayout(body, 1)

    def set_project(self, project: Project | None) -> None:
        self.project = project
        self.refresh()

    def refresh(self) -> None:
        project = self.project
        if not project:
            for card in (
                self.stat_scenes,
                self.stat_elements,
                self.stat_vfx,
                self.stat_vfx_elements,
                self.stat_locations,
                self.stat_night,
                self.stat_confirmed,
            ):
                card.set_value(0)
            self.dept_table.setRowCount(0)
            self.location_table.setRowCount(0)
            self.heavy_table.setRowCount(0)
            return

        vfx_scenes = project.scenes_with_category("Visual Effects (VFX)")
        vfx_elements = sum(s.count("Visual Effects (VFX)") for s in project.scenes)
        night = sum(1 for s in project.scenes if s.day_night == "Night")
        statuses = project.status_counts()

        self.stat_scenes.set_value(len(project.scenes))
        self.stat_elements.set_value(project.total_elements())
        self.stat_vfx.set_value(len(vfx_scenes))
        self.stat_vfx_elements.set_value(vfx_elements)
        self.stat_locations.set_value(len(project.locations()))
        self.stat_night.set_value(night)
        self.stat_confirmed.set_value(statuses.get("Confirmed", 0))

        # Department load.
        totals = project.category_totals()
        maximum = max([v for k, v in totals.items() if k != "Notes"] or [1]) or 1
        rows = [(k, v) for k, v in totals.items() if k != "Notes"]
        rows.sort(key=lambda r: -r[1])
        self.dept_table.setRowCount(len(rows))
        for row, (category, total) in enumerate(rows):
            name_item = QtWidgets.QTableWidgetItem(category)
            name_item.setForeground(category_brush(category))
            self.dept_table.setItem(row, 0, name_item)

            count_item = QtWidgets.QTableWidgetItem(str(total))
            count_item.setTextAlignment(
                QtCore.Qt.AlignmentFlag.AlignRight | QtCore.Qt.AlignmentFlag.AlignVCenter
            )
            self.dept_table.setItem(row, 1, count_item)

            bar = QtWidgets.QProgressBar()
            bar.setRange(0, maximum)
            bar.setValue(total)
            bar.setTextVisible(False)
            bar.setFixedHeight(10)
            color = CATEGORY_COLORS.get(category, COLOR_ACCENT)
            bar.setStyleSheet(
                f"QProgressBar {{ background-color: {COLOR_PANEL_ALT}; border-radius: 4px; }}"
                f"QProgressBar::chunk {{ background-color: {color}; border-radius: 4px; }}"
            )
            container = QtWidgets.QWidget()
            container_layout = QtWidgets.QHBoxLayout(container)
            container_layout.setContentsMargins(6, 0, 6, 0)
            container_layout.addWidget(bar)
            self.dept_table.setCellWidget(row, 2, container)
        self.dept_table.resizeRowsToContents()

        # Locations.
        location_counter = Counter(s.location or "(unassigned)" for s in project.scenes)
        location_rows = location_counter.most_common()
        self.location_table.setRowCount(len(location_rows))
        for row, (location, count) in enumerate(location_rows):
            self.location_table.setItem(row, 0, QtWidgets.QTableWidgetItem(location))
            count_item = QtWidgets.QTableWidgetItem(str(count))
            count_item.setTextAlignment(
                QtCore.Qt.AlignmentFlag.AlignRight | QtCore.Qt.AlignmentFlag.AlignVCenter
            )
            self.location_table.setItem(row, 1, count_item)

        # Heaviest scenes.
        heavy = sorted(project.scenes, key=lambda s: -s.count())[:25]
        self.heavy_table.setRowCount(len(heavy))
        for row, scene in enumerate(heavy):
            number_item = QtWidgets.QTableWidgetItem(scene.number)
            number_item.setForeground(QtGui.QBrush(QtGui.QColor(COLOR_ACCENT)))
            number_item.setData(QtCore.Qt.ItemDataRole.UserRole, scene)
            self.heavy_table.setItem(row, 0, number_item)
            self.heavy_table.setItem(row, 1, QtWidgets.QTableWidgetItem(scene.heading))
            elem_item = QtWidgets.QTableWidgetItem(str(scene.count()))
            elem_item.setTextAlignment(
                QtCore.Qt.AlignmentFlag.AlignRight | QtCore.Qt.AlignmentFlag.AlignVCenter
            )
            self.heavy_table.setItem(row, 2, elem_item)
            vfx_item = QtWidgets.QTableWidgetItem(str(scene.count("Visual Effects (VFX)")))
            vfx_item.setTextAlignment(
                QtCore.Qt.AlignmentFlag.AlignRight | QtCore.Qt.AlignmentFlag.AlignVCenter
            )
            self.heavy_table.setItem(row, 3, vfx_item)

    def _on_heavy_double_click(self, row, _column) -> None:
        item = self.heavy_table.item(row, 0)
        if item is None:
            return
        scene = item.data(QtCore.Qt.ItemDataRole.UserRole)
        if scene is not None:
            self.openSceneRequested.emit(scene)
