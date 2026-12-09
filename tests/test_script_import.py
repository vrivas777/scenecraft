"""Screenplay import: Final Draft, plain text, PDF highlights and slugline grammar."""

import pytest

from scenecraft.script_import import ScriptIO
from scenecraft.script_import.sluglines import eighths_to_string, parse_slugline, string_to_eighths


@pytest.mark.parametrize(
    ("heading", "int_ext", "location"),
    [
        ("INT. LOBBY - DAY", "INT", "LOBBY"),
        ("EXT. CALLE PRINCIPAL - NOCHE", "EXT", "CALLE PRINCIPAL"),
        ("INT./EXT. TAXI - CONTINUOUS", "INT/EXT", "TAXI"),
    ],
)
def test_sluglines(heading, int_ext, location):
    got_int_ext, got_location, _, _ = parse_slugline(heading)
    assert (got_int_ext, got_location) == (int_ext, location)


@pytest.mark.parametrize("text", ["1", "3/8", "2 3/8", "12 7/8"])
def test_page_eighths_round_trip(text):
    assert eighths_to_string(string_to_eighths(text)) == text


def test_final_draft_import(fdx_file):
    project = ScriptIO.import_script(str(fdx_file))
    assert [s.number for s in project.scenes] == ["1", "2", "3"]
    first, second, third = project.scenes

    assert first.location == "DINER" and first.page_count == "1 2/8"
    assert first.day_night == "Night"
    cast = [e.text for e in first.elements["Cast Members"]]
    assert cast == ["MAYA", "OWEN"]
    props = [e.text for e in first.elements["Props"]]
    assert "REVOLVER" in props
    # Guessed from capitals, so they wait for a human to confirm.
    assert all(e.status == "Pending" for e in first.elements["Props"])

    assert second.day_night == "Day"  # Spanish "DIA"
    assert [e.text for e in second.elements["Vehicles"]] == ["MOTORCYCLE"]
    assert third.int_ext == "INT/EXT"


def test_sheet_names_are_excel_safe(fdx_file):
    project = ScriptIO.import_script(str(fdx_file))
    for scene in project.scenes:
        assert len(scene.sheet_name) <= 31
        assert not set(scene.sheet_name) & set("\\/*?:[]")
    assert len({s.sheet_name for s in project.scenes}) == len(project.scenes)


def test_plain_text_import(tmp_path):
    path = tmp_path / "pages.txt"
    path.write_text(
        "INT. KITCHEN - MORNING\n\nANA pours coffee into a CHIPPED MUG.\n\n"
        "                    ANA\n          Not today.\n\n"
        "EXT. ROOFTOP - NIGHT\n\nWind. A DRONE hovers.\n",
        encoding="utf-8",
    )
    project = ScriptIO.import_script(str(path))
    assert [s.location for s in project.scenes] == ["KITCHEN", "ROOFTOP"]


def test_pdf_highlighter_colours_become_categories(tmp_path):
    fitz = pytest.importorskip("pymupdf")
    path = tmp_path / "marked.pdf"
    document = fitz.open()
    page = document.new_page()
    page.insert_text((72, 72), "INT. HANGAR - NIGHT", fontname="cour", fontsize=12)
    page.insert_text((72, 110), "The ship explodes into a fireball.", fontname="cour", fontsize=12)
    hits = page.search_for("explodes into a fireball")
    annot = page.add_highlight_annot(hits)
    annot.set_colors(stroke=(1.0, 0.95, 0.0))  # yellow
    annot.update()
    document.save(str(path))

    project = ScriptIO.import_script(str(path))
    vfx = [e for scene in project.scenes for e in scene.elements.get("Visual Effects (VFX)", [])]
    assert vfx and "fireball" in vfx[0].text and vfx[0].status == "Confirmed"


def test_caps_suggestions_drop_articles_and_route_effects():
    from scenecraft.script_import.caps import detect_caps_terms

    found = detect_caps_terms("A GAS STOVE flares. The kitchen EXPLODES into a fireball.", set())
    assert "GAS STOVE" in found.get("Props", [])
    assert "EXPLODES" in found.get("Special Effects (FX)", [])


def test_caps_suggestions_for_crowds_and_weather():
    from scenecraft.script_import.caps import detect_caps_terms

    found = detect_caps_terms("Two AGENTS step out. LIGHTNING splits the sky. A POLICE CAR waits.", set())
    assert "AGENTS" in found.get("Background Actors", [])
    assert "LIGHTNING" in found.get("Special Effects (FX)", [])
    assert "POLICE CAR" in found.get("Vehicles", [])
