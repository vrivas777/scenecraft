"""Editable detail view of one scene and its elements."""

from scenecraft.compat import QtCore, QtGui, QtWidgets, Signal
from scenecraft.constants import (
    APP_NAME,
    CATEGORIES,
    DAY_NIGHT_VALUES,
    STATUS_COLORS,
    STATUS_VALUES,
)
from scenecraft.model.scene import Element, Scene
from scenecraft.model.text import normalize_day_night
from scenecraft.theme import COLOR_TEXT_DIM
from scenecraft.widgets import RowDelegate, StatusDelegate, category_brush, make_card


class SceneDetailPanel(QtWidgets.QWidget):
    """Editable detail view of a single scene."""

    sceneEdited = Signal(object)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.scene: Scene | None = None
        self._loading = False
        self._build_ui()
        self.set_scene(None)

    def _build_ui(self) -> None:
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        # Header card with scene metadata.
        header_card = make_card()
        header_layout = header_card.layout()

        self.heading_label = QtWidgets.QLabel("No scene selected")
        self.heading_label.setObjectName("SceneHeading")
        self.heading_label.setWordWrap(True)
        header_layout.addWidget(self.heading_label)

        self.meta_label = QtWidgets.QLabel("")
        self.meta_label.setObjectName("Dim")
        header_layout.addWidget(self.meta_label)

        form = QtWidgets.QGridLayout()
        form.setHorizontalSpacing(10)
        form.setVerticalSpacing(6)

        self.heading_edit = QtWidgets.QLineEdit()
        self.daynight_edit = QtWidgets.QComboBox()
        self.daynight_edit.setEditable(True)
        self.daynight_edit.addItems(DAY_NIGHT_VALUES)
        self.location_edit = QtWidgets.QLineEdit()
        self.pages_edit = QtWidgets.QLineEdit()
        self.description_edit = QtWidgets.QPlainTextEdit()
        self.description_edit.setFixedHeight(64)

        form.addWidget(QtWidgets.QLabel("Heading"), 0, 0)
        form.addWidget(self.heading_edit, 0, 1, 1, 3)
        form.addWidget(QtWidgets.QLabel("Location"), 1, 0)
        form.addWidget(self.location_edit, 1, 1)
        form.addWidget(QtWidgets.QLabel("Day/Night"), 1, 2)
        form.addWidget(self.daynight_edit, 1, 3)
        form.addWidget(QtWidgets.QLabel("Pages"), 2, 0)
        form.addWidget(self.pages_edit, 2, 1)
        form.addWidget(QtWidgets.QLabel("Description"), 3, 0, QtCore.Qt.AlignmentFlag.AlignTop)
        form.addWidget(self.description_edit, 3, 1, 1, 3)
        form.setColumnStretch(1, 3)
        form.setColumnStretch(3, 2)
        header_layout.addLayout(form)

        for widget in (self.heading_edit, self.location_edit, self.pages_edit):
            widget.textChanged.connect(self._on_field_changed)
        self.daynight_edit.currentTextChanged.connect(self._on_field_changed)
        self.daynight_edit.lineEdit().editingFinished.connect(self._normalize_day_night)
        self.daynight_edit.activated.connect(lambda _index: self._normalize_day_night())
        self.description_edit.textChanged.connect(self._on_field_changed)

        layout.addWidget(header_card)

        # Elements card.
        elements_card = make_card("Breakdown elements")
        elements_layout = elements_card.layout()

        toolbar = QtWidgets.QHBoxLayout()
        toolbar.setSpacing(6)
        self.add_button = QtWidgets.QPushButton("Add element")
        self.delete_button = QtWidgets.QPushButton("Delete")
        self.up_button = QtWidgets.QPushButton("Move up")
        self.down_button = QtWidgets.QPushButton("Move down")
        self.hide_empty_check = QtWidgets.QCheckBox("Hide empty categories")
        self.hide_empty_check.setChecked(True)
        self.expand_button = QtWidgets.QPushButton("Expand all")
        self.collapse_button = QtWidgets.QPushButton("Collapse all")

        for button in (
            self.add_button,
            self.delete_button,
            self.up_button,
            self.down_button,
        ):
            toolbar.addWidget(button)
        toolbar.addStretch(1)
        toolbar.addWidget(self.hide_empty_check)
        toolbar.addWidget(self.expand_button)
        toolbar.addWidget(self.collapse_button)
        elements_layout.addLayout(toolbar)

        self.add_button.clicked.connect(self.add_element)
        self.delete_button.clicked.connect(self.delete_element)
        self.up_button.clicked.connect(lambda: self.move_element(-1))
        self.down_button.clicked.connect(lambda: self.move_element(1))
        self.hide_empty_check.stateChanged.connect(self._refresh_visibility)
        self.expand_button.clicked.connect(lambda: self.tree.expandAll())
        self.collapse_button.clicked.connect(lambda: self.tree.collapseAll())

        self.tree = QtWidgets.QTreeWidget()
        self.tree.setHeaderLabels(["Element", "Status", "Note"])
        self.tree.setAlternatingRowColors(True)
        self.tree.setEditTriggers(
            QtWidgets.QAbstractItemView.EditTrigger.DoubleClicked
            | QtWidgets.QAbstractItemView.EditTrigger.SelectedClicked
            | QtWidgets.QAbstractItemView.EditTrigger.EditKeyPressed
        )
        self.tree.setItemDelegate(RowDelegate(self.tree))
        self.tree.setItemDelegateForColumn(1, StatusDelegate(self.tree))
        header = self.tree.header()
        header.setSectionResizeMode(0, QtWidgets.QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(1, QtWidgets.QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(2, QtWidgets.QHeaderView.ResizeMode.Interactive)
        self.tree.setColumnWidth(1, 96)
        self.tree.setColumnWidth(2, 220)
        self.tree.itemChanged.connect(self._on_item_changed)
        elements_layout.addWidget(self.tree, 1)

        layout.addWidget(elements_card, 1)

    # -- population -------------------------------------------------------
    def set_scene(self, scene: Scene | None) -> None:
        self.scene = scene
        self._loading = True

        enabled = scene is not None
        for widget in (
            self.heading_edit,
            self.location_edit,
            self.pages_edit,
            self.daynight_edit,
            self.description_edit,
            self.tree,
            self.add_button,
            self.delete_button,
            self.up_button,
            self.down_button,
        ):
            widget.setEnabled(enabled)

        if scene is None:
            self.heading_label.setText("No scene selected")
            self.meta_label.setText("Open a breakdown workbook to begin.")
            self.heading_edit.clear()
            self.location_edit.clear()
            self.pages_edit.clear()
            self.daynight_edit.setCurrentText("")
            self.description_edit.setPlainText("")
            self.tree.clear()
            self._loading = False
            return

        self.heading_label.setText(f"Scene {scene.number}  \u2014  {scene.heading}")
        self.heading_edit.setText(scene.heading)
        self.location_edit.setText(scene.location)
        self.pages_edit.setText(scene.page_count)
        self.daynight_edit.setCurrentText(scene.day_night)
        self.description_edit.setPlainText(scene.description)
        self._populate_tree()
        self._update_meta()
        self._loading = False

    def _populate_tree(self) -> None:
        self.tree.clear()
        if not self.scene:
            return
        for category in CATEGORIES:
            items = self.scene.elements.get(category, [])
            parent = QtWidgets.QTreeWidgetItem([f"{category}  ({len(items)})", "", ""])
            parent.setData(0, QtCore.Qt.ItemDataRole.UserRole, category)
            parent.setData(1, QtCore.Qt.ItemDataRole.UserRole, "category")
            font = parent.font(0)
            font.setBold(True)
            parent.setFont(0, font)
            parent.setForeground(0, category_brush(category))
            parent.setFlags(QtCore.Qt.ItemFlag.ItemIsEnabled | QtCore.Qt.ItemFlag.ItemIsSelectable)
            self.tree.addTopLevelItem(parent)
            for element in items:
                parent.addChild(self._make_element_item(element))
            parent.setExpanded(bool(items))

            note = self.scene.category_notes.get(category, "")
            if note:
                parent.setText(2, note)
                parent.setForeground(2, QtGui.QBrush(QtGui.QColor(COLOR_TEXT_DIM)))
        self._refresh_visibility()

    def _make_element_item(self, element: Element) -> "QtWidgets.QTreeWidgetItem":
        item = QtWidgets.QTreeWidgetItem([element.text, element.status, element.note])
        item.setData(0, QtCore.Qt.ItemDataRole.UserRole, element)
        item.setData(1, QtCore.Qt.ItemDataRole.UserRole, "element")
        item.setFlags(
            QtCore.Qt.ItemFlag.ItemIsEnabled
            | QtCore.Qt.ItemFlag.ItemIsSelectable
            | QtCore.Qt.ItemFlag.ItemIsEditable
        )
        item.setForeground(
            1,
            QtGui.QBrush(QtGui.QColor(STATUS_COLORS.get(element.status, COLOR_TEXT_DIM))),
        )
        return item

    def _refresh_visibility(self) -> None:
        hide_empty = self.hide_empty_check.isChecked()
        for index in range(self.tree.topLevelItemCount()):
            item = self.tree.topLevelItem(index)
            empty = item.childCount() == 0 and not item.text(2)
            item.setHidden(hide_empty and empty)

    def _update_meta(self) -> None:
        if not self.scene:
            return
        counts = self.scene.status_counts()
        pieces = [
            self.scene.day_night or "-",
            self.scene.location or "no location",
            f"{self.scene.count()} elements",
            f"{self.scene.count('Visual Effects (VFX)')} VFX",
            f"{counts.get('Confirmed', 0)} confirmed",
        ]
        self.meta_label.setText("   \u00b7   ".join(pieces))

    # -- editing ----------------------------------------------------------
    def _on_field_changed(self, *_args) -> None:
        if self._loading or not self.scene:
            return
        self.scene.heading = self.heading_edit.text()
        self.scene.location = self.location_edit.text()
        self.scene.page_count = self.pages_edit.text()
        self.scene.day_night = self.daynight_edit.currentText()
        self.scene.description = self.description_edit.toPlainText()
        self.heading_label.setText(f"Scene {self.scene.number}  \u2014  {self.scene.heading}")
        self._update_meta()
        self.sceneEdited.emit(self.scene)

    def _normalize_day_night(self) -> None:
        """Fold whatever was typed onto a canonical Day/Night label."""
        if self._loading or not self.scene:
            return
        value = normalize_day_night(self.daynight_edit.currentText())
        if self.daynight_edit.currentText() != value:
            self._loading = True
            self.daynight_edit.setCurrentText(value)
            self._loading = False
        self.scene.day_night = value
        self._update_meta()
        self.sceneEdited.emit(self.scene)

    def _on_item_changed(self, item, column) -> None:
        if self._loading or not self.scene:
            return
        kind = item.data(1, QtCore.Qt.ItemDataRole.UserRole)
        if kind != "element":
            return
        element = item.data(0, QtCore.Qt.ItemDataRole.UserRole)
        if element is None:
            return
        element.text = item.text(0).strip()
        status = item.text(1).strip() or "Pending"
        element.status = status if status in STATUS_VALUES else "Pending"
        element.note = item.text(2).strip()
        self._loading = True
        item.setText(1, element.status)
        item.setForeground(
            1,
            QtGui.QBrush(QtGui.QColor(STATUS_COLORS.get(element.status, COLOR_TEXT_DIM))),
        )
        self._loading = False
        self._update_category_label(item.parent())
        self._update_meta()
        self.sceneEdited.emit(self.scene)

    def _update_category_label(self, parent_item) -> None:
        if parent_item is None:
            return
        category = parent_item.data(0, QtCore.Qt.ItemDataRole.UserRole)
        self._loading = True
        parent_item.setText(0, f"{category}  ({parent_item.childCount()})")
        self._loading = False

    def _selected_context(self):
        """Return (category_item, element_item_or_None) for the current selection."""
        item = self.tree.currentItem()
        if item is None:
            return None, None
        if item.data(1, QtCore.Qt.ItemDataRole.UserRole) == "category":
            return item, None
        return item.parent(), item

    def add_element(self) -> None:
        if not self.scene:
            return
        parent_item, element_item = self._selected_context()
        if parent_item is None:
            QtWidgets.QMessageBox.information(self, APP_NAME, "Select a category first, then add an element.")
            return
        category = parent_item.data(0, QtCore.Qt.ItemDataRole.UserRole)
        element = Element(text="New element")
        items = self.scene.elements.setdefault(category, [])
        insert_at = len(items)
        if element_item is not None:
            insert_at = parent_item.indexOfChild(element_item) + 1
        items.insert(insert_at, element)

        self._loading = True
        new_item = self._make_element_item(element)
        parent_item.insertChild(insert_at, new_item)
        parent_item.setExpanded(True)
        parent_item.setHidden(False)
        self._loading = False

        self._update_category_label(parent_item)
        self.tree.setCurrentItem(new_item)
        self.tree.editItem(new_item, 0)
        self._update_meta()
        self.sceneEdited.emit(self.scene)

    def delete_element(self) -> None:
        if not self.scene:
            return
        parent_item, element_item = self._selected_context()
        if element_item is None:
            return
        category = parent_item.data(0, QtCore.Qt.ItemDataRole.UserRole)
        element = element_item.data(0, QtCore.Qt.ItemDataRole.UserRole)
        items = self.scene.elements.get(category, [])
        if element in items:
            items.remove(element)
        self._loading = True
        parent_item.removeChild(element_item)
        self._loading = False
        self._update_category_label(parent_item)
        self._refresh_visibility()
        self._update_meta()
        self.sceneEdited.emit(self.scene)

    def move_element(self, offset: int) -> None:
        if not self.scene:
            return
        parent_item, element_item = self._selected_context()
        if element_item is None:
            return
        index = parent_item.indexOfChild(element_item)
        new_index = index + offset
        if new_index < 0 or new_index >= parent_item.childCount():
            return
        category = parent_item.data(0, QtCore.Qt.ItemDataRole.UserRole)
        items = self.scene.elements.get(category, [])
        items.insert(new_index, items.pop(index))

        self._loading = True
        parent_item.takeChild(index)
        parent_item.insertChild(new_index, element_item)
        self._loading = False
        self.tree.setCurrentItem(element_item)
        self.sceneEdited.emit(self.scene)
