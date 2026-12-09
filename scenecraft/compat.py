"""Qt binding (PySide6, falling back to PyQt6) and the optional openpyxl import."""

try:
    from PySide6 import QtCore, QtGui, QtWidgets
    from PySide6.QtCore import Signal

    QT_BINDING = "PySide6"
except ImportError:  # pragma: no cover - fallback binding
    QT_BINDING = "PyQt6"


try:
    import openpyxl
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter
except ImportError:  # pragma: no cover
    openpyxl = None

__all__ = [
    "QT_BINDING",
    "Alignment",
    "Border",
    "Font",
    "PatternFill",
    "QtCore",
    "QtGui",
    "QtWidgets",
    "Side",
    "Signal",
    "get_column_letter",
    "openpyxl",
]
