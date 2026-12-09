"""Excel round trip, reports and project files."""

from scenecraft.model import Project
from scenecraft.script_import import ScriptIO
from scenecraft.workbook import WorkbookIO


def snapshot(project):
    return [
        (
            s.number,
            s.location,
            s.day_night,
            s.page_count,
            {c: [e.text for e in items] for c, items in s.elements.items() if items},
        )
        for s in project.scenes
    ]


def test_excel_round_trip(fdx_file, tmp_path):
    project = ScriptIO.import_script(str(fdx_file))
    workbook = tmp_path / "breakdown.xlsx"
    WorkbookIO.export_scene_workbook(project, str(workbook))
    again = WorkbookIO.import_xlsx(str(workbook))
    assert snapshot(again) == snapshot(project)


def test_reports(fdx_file, tmp_path):
    project = ScriptIO.import_script(str(fdx_file))
    WorkbookIO.export_department_report(project, str(tmp_path / "departments.xlsx"))
    WorkbookIO.export_flat_csv(project, str(tmp_path / "elements.csv"))
    WorkbookIO.export_html_report(project, str(tmp_path / "report.html"))
    assert (tmp_path / "departments.xlsx").stat().st_size > 0
    assert "REVOLVER" in (tmp_path / "elements.csv").read_text(encoding="utf-8")
    assert "DINER" in (tmp_path / "report.html").read_text(encoding="utf-8")


def test_project_json_round_trip(fdx_file, tmp_path):
    project = ScriptIO.import_script(str(fdx_file))
    path = tmp_path / "film.scx"
    project.save_json(str(path))
    assert snapshot(Project.load_json(str(path))) == snapshot(project)


def test_element_index_cross_references(fdx_file):
    project = ScriptIO.import_script(str(fdx_file))
    owen = project.element_index()["Cast Members"]
    scenes = next(v for k, v in owen.items() if "OWEN" in k.upper())
    assert sorted(s.number for s in scenes) == ["1", "3"]


def test_split_note_keeps_bracketed_names():
    from scenecraft.workbook import split_note

    assert split_note("MAYA  (From dialogue)") == ("MAYA", "From dialogue")
    assert split_note("ANA (YOUNG)") == ("ANA (YOUNG)", "")
