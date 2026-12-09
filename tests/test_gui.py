"""Headless: open a screenplay in the real window, save it and open it again."""

from PySide6 import QtWidgets

from scenecraft.window.main_window import MainWindow


def test_open_save_reopen(qapp, fdx_file, tmp_path, monkeypatch):
    for name in ("information", "warning", "critical"):
        monkeypatch.setattr(QtWidgets.QMessageBox, name, lambda *a, **k: None)
    monkeypatch.setattr(
        QtWidgets.QMessageBox, "question", lambda *a, **k: QtWidgets.QMessageBox.StandardButton.Discard
    )

    window = MainWindow(str(fdx_file))
    window.show()
    qapp.processEvents()
    assert window.project is not None and len(window.project.scenes) == 3

    target = tmp_path / "film.scx"
    monkeypatch.setattr(QtWidgets.QFileDialog, "getSaveFileName", lambda *a, **k: (str(target), ""))
    window.save_project_as()
    assert target.exists()

    fresh = MainWindow(str(target))
    qapp.processEvents()
    assert [s.location for s in fresh.project.scenes] == ["DINER", "CALLE PRINCIPAL", "TAXI"]
    fresh.close()
    window.close()
