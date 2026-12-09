"""Application entry point."""

import sys

from scenecraft.compat import QtWidgets
from scenecraft.constants import APP_NAME, ORG_NAME
from scenecraft.theme import STYLESHEET
from scenecraft.window.main_window import MainWindow


def main() -> int:
    application = QtWidgets.QApplication(sys.argv)
    application.setApplicationName(APP_NAME)
    application.setOrganizationName(ORG_NAME)
    application.setStyle("Fusion")
    application.setStyleSheet(STYLESHEET)

    initial_path = sys.argv[1] if len(sys.argv) > 1 else ""
    window = MainWindow(initial_path)
    window.show()
    return application.exec()


if __name__ == "__main__":
    sys.exit(main())
