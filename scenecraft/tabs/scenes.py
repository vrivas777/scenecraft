"""Scenes tab: the scene list next to the scene detail."""

from scenecraft.compat import QtCore, QtWidgets, Signal
from scenecraft.model.project import Project
from scenecraft.model.scene import Scene
from scenecraft.tabs.scene_detail import SceneDetailPanel
from scenecraft.tabs.scene_list import SceneListPanel


class ScenesTab(QtWidgets.QWidget):
    """Scene list plus scene detail."""

    projectEdited = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QtWidgets.QHBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)

        self.splitter = QtWidgets.QSplitter(QtCore.Qt.Orientation.Horizontal)
        self.list_panel = SceneListPanel()
        self.detail_panel = SceneDetailPanel()
        self.splitter.addWidget(self.list_panel)
        self.splitter.addWidget(self.detail_panel)
        self.splitter.setStretchFactor(0, 2)
        self.splitter.setStretchFactor(1, 5)
        self.splitter.setSizes([460, 900])
        layout.addWidget(self.splitter)

        self.list_panel.sceneSelected.connect(self.detail_panel.set_scene)
        self.detail_panel.sceneEdited.connect(self._on_scene_edited)

    def set_project(self, project: Project | None) -> None:
        self.list_panel.set_project(project)
        self.detail_panel.set_scene(self.list_panel.current_scene())

    def _on_scene_edited(self, scene: Scene) -> None:
        self.list_panel.refresh_row(scene)
        self.projectEdited.emit()

    def open_scene(self, scene: Scene) -> None:
        self.list_panel.select_scene(scene)

    def focus_search(self) -> None:
        self.list_panel.search_edit.setFocus()
        self.list_panel.search_edit.selectAll()
