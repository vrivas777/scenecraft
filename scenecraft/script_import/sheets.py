"""Excel-safe, unique sheet names for scenes."""

import re

from scenecraft.script_import.sluglines import squeeze

#: Excel rejects these in a worksheet name, and caps the name at 31 characters.
EXCEL_FORBIDDEN_RE = re.compile(r"[\\/*?:\[\]]")


def assign_sheet_names(scenes: list) -> None:
    """
    Give every scene a worksheet name Excel will accept.

    ``Scene.sheet_name`` is written straight into ``workbook.create_sheet`` by
    the scene workbook export, and a heading such as ``INT./EXT. TAXI`` would
    be refused for its slash. Names come out as ``012 CASA DE ANA``, which also
    keeps the sheets in story order when the file is opened.
    """
    used = set()
    for index, scene in enumerate(scenes, start=1):
        number = squeeze(str(scene.number)) or str(index)
        base = squeeze(EXCEL_FORBIDDEN_RE.sub(" ", f"{number} {scene.location}"))
        base = base.replace("'", "").strip()[:31].strip() or f"Scene {index}"
        candidate, suffix = base, 2
        while candidate.lower() in used:
            tail = f" ({suffix})"
            candidate = base[: 31 - len(tail)].strip() + tail
            suffix += 1
        used.add(candidate.lower())
        scene.sheet_name = candidate
