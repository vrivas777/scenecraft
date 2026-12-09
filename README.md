# Scenecraft

A desktop app for script breakdowns: import a screenplay, break every scene down
by department, cross-reference elements across the film, and hand production the
reports they need.

![Scenes tab: scene list and the breakdown of one scene, with confirmed and pending elements](docs/scenes.png)

![Element index: every element and the scenes it appears in](docs/element-index.png)

![Dashboard: totals, department load, locations and the heaviest scenes](docs/dashboard.png)

Python and Qt (PySide6), about 4,400 lines across 32 modules, none over 500 lines,
with a test suite that includes the real window running headless.

## Screenplay import

- **Final Draft (`.fdx`):** scene headings and numbers, page length in eighths,
  start page, speaking characters per scene (including dual dialogue), the first
  action block as the description, and Final Draft tags.
- **PDF and plain text:** the same fields, read from the page layout.
- **Highlighted PDFs:** passages marked with a highlighter are read back and filed
  by colour, the way a paper breakdown is marked with coloured pencils (yellow
  becomes Visual Effects). Works with highlight annotations and with highlights
  flattened into the page. The colour map is one editable table.
- **Suggestions:** capitalised nouns in the action are routed to props, wardrobe,
  vehicles, sound or effects by an English and Spanish lexicon and marked
  *Pending*, so a human confirms them. Highlights arrive *Confirmed* and override
  any guess on the same words.
- Scene headings are understood in English and Spanish (`INT./EXT.`, `DÍA`,
  `NOCHE`, `CONTINUOUS`...).

## Breakdown

- 22 standard breakdown categories, from cast and stunts to VFX and set dressing,
  each element with a status (Pending, Confirmed, Omitted) and a note.
- **Scenes tab:** filterable scene list and an editable scene detail.
- **Element index:** every element in the film with the scenes it appears in.
- **Dashboard:** totals (scenes, elements, VFX scenes, locations, night scenes,
  confirmed elements), department load and the heaviest scenes.

## Files and reports

- Projects are saved as plain JSON (`.scx`).
- Import and export the classic one-sheet-per-scene Excel breakdown.
- Department report (Excel), flat element list (CSV) and a printable HTML report.
- Drag and drop any supported file onto the window.

## Install and run

```bash
pip install -e ".[pdf]"
scenecraft path/to/script.fdx       # or: python -m scenecraft ...
```

Requires Python 3.10+. `pdf` adds PyMuPDF for PDF screenplays and highlights.
The importer also works on its own:

```bash
python -m scenecraft.script_import.cli script.fdx
```

## Architecture

```
scenecraft/
  model/          elements, scenes, project, Day/Night normalisation
  script_import/  slugline grammar, caps lexicon, FDX reader, PDF highlights,
                  PDF/text reader, the ScriptIO facade and a CLI
  workbook.py     Excel import/export and reports
  tabs/           scene list, scene detail, element index, dashboard
  window/         main window plus a files mixin (open, import, save, export)
```

The model and the importer have no Qt dependency.

## Tests

```bash
pip install -e ".[pdf,dev]"
ruff check .
pytest
```

The suite covers the slugline grammar in both languages, page eighths, Final Draft
import (cast, props, vehicles, Day/Night, page counts), Excel-safe sheet names,
plain text import, a generated PDF whose yellow highlight must become a confirmed
VFX element, the Excel round trip, every report, project files and the element
index. It also opens a screenplay in the real window, saves it and opens it again.

## Author

Victor Rivas. See LICENSE.
