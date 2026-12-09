"""Dark theme colours and the application stylesheet."""

# Dark theme.
COLOR_BG = "#15171b"


COLOR_PANEL = "#1c1f24"


COLOR_PANEL_ALT = "#22262c"


COLOR_BORDER = "#2e343c"


COLOR_TEXT = "#e6e9ee"


COLOR_TEXT_DIM = "#9aa3ad"


COLOR_ACCENT = "#3fc8c3"


COLOR_ACCENT_DARK = "#2b8f8c"


STYLESHEET = f"""
QWidget {{
    background-color: {COLOR_BG};
    color: {COLOR_TEXT};
    font-family: "Segoe UI", "Inter", "Helvetica Neue", Arial, sans-serif;
    font-size: 12px;
}}
QMainWindow, QDialog {{ background-color: {COLOR_BG}; }}
QFrame#Card {{
    background-color: {COLOR_PANEL};
    border: 1px solid {COLOR_BORDER};
    border-radius: 8px;
}}
QLabel#AppTitle {{
    font-size: 15px;
    font-weight: 600;
    color: {COLOR_ACCENT};
    letter-spacing: 1px;
}}
QLabel#SectionTitle {{
    font-size: 11px;
    font-weight: 600;
    color: {COLOR_TEXT_DIM};
    letter-spacing: 1.4px;
}}
QLabel#SceneHeading {{
    font-size: 16px;
    font-weight: 600;
    color: {COLOR_TEXT};
}}
QLabel#StatValue {{
    font-size: 26px;
    font-weight: 600;
    color: {COLOR_ACCENT};
}}
QLabel#StatLabel {{
    font-size: 10px;
    color: {COLOR_TEXT_DIM};
    letter-spacing: 1.2px;
}}
QLabel#Dim {{ color: {COLOR_TEXT_DIM}; }}
QLineEdit, QComboBox, QPlainTextEdit, QTextEdit, QSpinBox {{
    background-color: {COLOR_PANEL_ALT};
    border: 1px solid {COLOR_BORDER};
    border-radius: 5px;
    padding: 5px 8px;
    selection-background-color: {COLOR_ACCENT_DARK};
}}
QLineEdit:focus, QComboBox:focus, QPlainTextEdit:focus, QTextEdit:focus {{
    border: 1px solid {COLOR_ACCENT};
}}
QComboBox::drop-down {{ border: none; width: 18px; }}
QComboBox QAbstractItemView {{
    background-color: {COLOR_PANEL_ALT};
    border: 1px solid {COLOR_BORDER};
    selection-background-color: {COLOR_ACCENT_DARK};
    outline: none;
}}
QPushButton {{
    background-color: {COLOR_PANEL_ALT};
    border: 1px solid {COLOR_BORDER};
    border-radius: 5px;
    padding: 6px 12px;
    color: {COLOR_TEXT};
}}
QPushButton:hover {{ border: 1px solid {COLOR_ACCENT}; color: {COLOR_ACCENT}; }}
QPushButton:pressed {{ background-color: {COLOR_ACCENT_DARK}; color: #0d0f12; }}
QPushButton:disabled {{ color: #5a626c; border: 1px solid #262b31; }}
QPushButton#Primary {{
    background-color: {COLOR_ACCENT};
    color: #0d0f12;
    font-weight: 600;
    border: 1px solid {COLOR_ACCENT};
}}
QPushButton#Primary:hover {{ background-color: #55d8d3; color: #0d0f12; }}
QTreeWidget, QTableWidget, QListWidget {{
    background-color: {COLOR_PANEL};
    border: 1px solid {COLOR_BORDER};
    border-radius: 6px;
    alternate-background-color: #1f2329;
    outline: none;
}}
QTreeWidget::item, QTableWidget::item {{ padding: 4px 2px; }}
/* Inline item editors must not inherit the padding of standalone inputs,
   otherwise the editor is taller than the row and the text is clipped. */
QAbstractItemView QLineEdit, QAbstractItemView QComboBox, QAbstractItemView QSpinBox {{
    padding: 0px 4px;
    margin: 0px;
    min-height: 0px;
    border: 1px solid {COLOR_ACCENT};
    border-radius: 3px;
    background-color: #12151a;
    color: {COLOR_TEXT};
    selection-background-color: {COLOR_ACCENT_DARK};
    selection-color: #0d0f12;
}}
QTreeWidget::item:selected, QTableWidget::item:selected, QListWidget::item:selected {{
    background-color: {COLOR_ACCENT_DARK};
    color: #0d0f12;
}}
QHeaderView::section {{
    background-color: {COLOR_PANEL_ALT};
    color: {COLOR_TEXT_DIM};
    border: none;
    border-bottom: 1px solid {COLOR_BORDER};
    padding: 6px 8px;
    font-size: 10px;
    font-weight: 600;
    letter-spacing: 1px;
}}
QTabWidget::pane {{ border: 1px solid {COLOR_BORDER}; border-radius: 6px; top: -1px; }}
QTabBar::tab {{
    background: transparent;
    color: {COLOR_TEXT_DIM};
    padding: 8px 18px;
    border: 1px solid transparent;
    border-top-left-radius: 6px;
    border-top-right-radius: 6px;
    font-weight: 600;
    letter-spacing: 0.6px;
}}
QTabBar::tab:selected {{
    color: {COLOR_ACCENT};
    border: 1px solid {COLOR_BORDER};
    border-bottom: 1px solid {COLOR_BG};
    background: {COLOR_PANEL};
}}
QTabBar::tab:hover {{ color: {COLOR_TEXT}; }}
QScrollBar:vertical {{ background: transparent; width: 10px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: #333a42; border-radius: 5px; min-height: 30px; }}
QScrollBar::handle:vertical:hover {{ background: {COLOR_ACCENT_DARK}; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0px; width: 0px; }}
QScrollBar:horizontal {{ background: transparent; height: 10px; margin: 2px; }}
QScrollBar::handle:horizontal {{ background: #333a42; border-radius: 5px; min-width: 30px; }}
QSplitter::handle {{ background-color: {COLOR_BORDER}; }}
QSplitter::handle:horizontal {{ width: 3px; }}
QStatusBar {{ color: {COLOR_TEXT_DIM}; border-top: 1px solid {COLOR_BORDER}; }}
QToolBar {{ background: {COLOR_PANEL}; border-bottom: 1px solid {COLOR_BORDER}; spacing: 6px; padding: 6px; }}
QMenu {{ background-color: {COLOR_PANEL_ALT}; border: 1px solid {COLOR_BORDER}; padding: 4px; }}
QMenu::item {{ padding: 6px 22px; border-radius: 4px; }}
QMenu::item:selected {{ background-color: {COLOR_ACCENT_DARK}; color: #0d0f12; }}
QCheckBox {{ spacing: 6px; }}
QProgressBar {{
    background-color: {COLOR_PANEL_ALT};
    border: none;
    border-radius: 4px;
    height: 8px;
    text-align: center;
}}
QProgressBar::chunk {{ background-color: {COLOR_ACCENT}; border-radius: 4px; }}
"""
