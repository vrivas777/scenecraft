"""Shared fixtures: a headless Qt application and small screenplays."""

import os
import sys
import tempfile

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("XDG_CONFIG_HOME", tempfile.mkdtemp(prefix="scenecraft-settings-"))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

FDX = """<?xml version="1.0" encoding="UTF-8" standalone="no" ?>
<FinalDraft DocumentType="Script" Template="No" Version="5">
  <Content>
    <Paragraph Number="1" Type="Scene Heading">
      <SceneProperties Length="1 2/8" Page="1" Title=""/>
      <Text>INT. DINER - NIGHT</Text>
    </Paragraph>
    <Paragraph Type="Action"><Text>MAYA slides a REVOLVER across the counter. Rain hits the window.</Text></Paragraph>
    <Paragraph Type="Character"><Text>MAYA</Text></Paragraph>
    <Paragraph Type="Dialogue"><Text>You never saw me.</Text></Paragraph>
    <Paragraph Type="Character"><Text>OWEN (V.O.)</Text></Paragraph>
    <Paragraph Type="Dialogue"><Text>Too late.</Text></Paragraph>
    <Paragraph Number="2" Type="Scene Heading">
      <SceneProperties Length="3/8" Page="2" Title=""/>
      <Text>EXT. CALLE PRINCIPAL - DIA</Text>
    </Paragraph>
    <Paragraph Type="Action"><Text>A red MOTORCYCLE tears past the market.</Text></Paragraph>
    <Paragraph Number="3" Type="Scene Heading">
      <SceneProperties Length="1" Page="2" Title=""/>
      <Text>INT./EXT. TAXI - CONTINUOUS</Text>
    </Paragraph>
    <Paragraph Type="Character"><Text>OWEN</Text></Paragraph>
    <Paragraph Type="Dialogue"><Text>Drive.</Text></Paragraph>
  </Content>
</FinalDraft>
"""


@pytest.fixture(scope="session")
def qapp():
    from PySide6 import QtWidgets

    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication(["scenecraft-tests"])
    yield app


@pytest.fixture()
def fdx_file(tmp_path):
    path = tmp_path / "night_shift.fdx"
    path.write_text(FDX, encoding="utf-8")
    return path
