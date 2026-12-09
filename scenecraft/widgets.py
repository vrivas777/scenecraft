"""Small reusable widgets: cards, stat cards and table delegates."""

from scenecraft.compat import QtCore, QtGui, QtWidgets
from scenecraft.constants import CATEGORY_COLORS, STATUS_VALUES
from scenecraft.theme import COLOR_TEXT


def make_card(title: str = "") -> "QtWidgets.QFrame":
    """Create a bordered panel with an optional section title."""
    card = QtWidgets.QFrame()
    card.setObjectName("Card")
    layout = QtWidgets.QVBoxLayout(card)
    layout.setContentsMargins(14, 12, 14, 12)
    layout.setSpacing(8)
    if title:
        label = QtWidgets.QLabel(title.upper())
        label.setObjectName("SectionTitle")
        layout.addWidget(label)
    return card


class StatCard(QtWidgets.QFrame):
    """Large number with a caption, used on the dashboard."""

    def __init__(self, caption: str, value: str = "0", parent=None):
        super().__init__(parent)
        self.setObjectName("Card")
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(2)
        self.value_label = QtWidgets.QLabel(value)
        self.value_label.setObjectName("StatValue")
        self.caption_label = QtWidgets.QLabel(caption.upper())
        self.caption_label.setObjectName("StatLabel")
        layout.addWidget(self.value_label)
        layout.addWidget(self.caption_label)
        self.setMinimumWidth(130)

    def set_value(self, value) -> None:
        self.value_label.setText(str(value))


class RowDelegate(QtWidgets.QStyledItemDelegate):
    """Gives every row enough height for a comfortable inline editor."""

    ROW_HEIGHT = 28

    def sizeHint(self, option, index):
        size = super().sizeHint(option, index)
        size.setHeight(max(size.height(), self.ROW_HEIGHT))
        return size

    def updateEditorGeometry(self, editor, option, index):
        rect = QtCore.QRect(option.rect)
        rect.setHeight(max(rect.height(), self.ROW_HEIGHT))
        editor.setGeometry(rect)


class StatusDelegate(RowDelegate):
    """Combo box editor for the element status column."""

    def createEditor(self, parent, option, index):
        combo = QtWidgets.QComboBox(parent)
        combo.addItems(STATUS_VALUES)
        combo.activated.connect(lambda _index, editor=combo: self._commit(editor))
        QtCore.QTimer.singleShot(0, combo.showPopup)
        return combo

    def _commit(self, editor) -> None:
        """Write the picked value back as soon as the user chooses it."""
        self.commitData.emit(editor)
        self.closeEditor.emit(editor)

    def setEditorData(self, editor, index):
        current = index.data(QtCore.Qt.ItemDataRole.DisplayRole) or STATUS_VALUES[0]
        editor.setCurrentText(str(current))

    def setModelData(self, editor, model, index):
        model.setData(index, editor.currentText(), QtCore.Qt.ItemDataRole.EditRole)


def category_brush(category: str) -> "QtGui.QBrush":
    return QtGui.QBrush(QtGui.QColor(CATEGORY_COLORS.get(category, COLOR_TEXT)))
