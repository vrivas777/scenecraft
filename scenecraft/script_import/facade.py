"""ScriptIO: the one entry point the application uses to import a screenplay."""

import os

from scenecraft.script_import.categories import CAT_CAST
from scenecraft.script_import.fdx import FinalDraftReader
from scenecraft.script_import.highlights import extract_pdf_highlights
from scenecraft.script_import.sluglines import eighths_to_string, string_to_eighths
from scenecraft.script_import.text_reader import (
    Line,
    _pdf_lines,
    _read_line_based,
    apply_highlights,
)


class ScriptIO:
    """Screenplay import facade, mirroring ``WorkbookIO``."""

    FILE_FILTER = (
        "Screenplays (*.fdx *.pdf *.txt);;Final Draft (*.fdx);;PDF screenplay (*.pdf);;Plain text (*.txt)"
    )

    @staticmethod
    def import_fdx(path: str, detect_caps: bool = True, import_tags: bool = True):
        return FinalDraftReader(detect_caps, import_tags).read(path)

    @staticmethod
    def import_pdf(path: str, detect_caps: bool = True, read_highlights: bool = True):
        """
        Import a screenplay PDF, including anything marked with a highlighter.

        Highlight reading never blocks the import: if the colours cannot be
        read, the scenes still come through and the reason is recorded on the
        project for the caller to show.
        """
        pages = _pdf_lines(path)
        title = os.path.splitext(os.path.basename(path))[0]
        project = _read_line_based(pages, title, path, detect_caps)

        project.highlight_tally = {}
        project.highlight_warning = ""
        if not read_highlights:
            return project
        try:
            marks = extract_pdf_highlights(path)
            project.highlight_tally = apply_highlights(project, marks)
        except Exception as error:  # noqa: BLE001 - reported, never fatal
            project.highlight_warning = str(error)
        return project

    @staticmethod
    def import_txt(path: str, detect_caps: bool = True):
        with open(path, "r", encoding="utf-8", errors="replace") as handle:
            raw = handle.read().replace("\r\n", "\n").split("\n")
        # A text file has no coordinates, so the line number stands in for the
        # vertical position and keeps the reader's ordering logic identical.
        lines = [Line(text, float(index)) for index, text in enumerate(raw)]
        title = os.path.splitext(os.path.basename(path))[0]
        return _read_line_based([lines], title, path, detect_caps)

    @staticmethod
    def import_script(path: str, detect_caps: bool = True, read_highlights: bool = True):
        """Dispatch on file extension."""
        lowered = path.lower()
        if lowered.endswith(".fdx"):
            return ScriptIO.import_fdx(path, detect_caps)
        if lowered.endswith(".pdf"):
            return ScriptIO.import_pdf(path, detect_caps, read_highlights)
        if lowered.endswith(".txt"):
            return ScriptIO.import_txt(path, detect_caps)
        raise ValueError(f"Unsupported screenplay format: {os.path.basename(path)}")

    @staticmethod
    def summary(project) -> str:
        """One line describing what an import produced."""
        eighths = sum(string_to_eighths(s.page_count) for s in project.scenes)
        cast = {element.text for scene in project.scenes for element in scene.elements.get(CAT_CAST, [])}
        text = (
            f"Imported {len(project.scenes)} scenes, "
            f"{eighths_to_string(eighths) or '0'} pages, "
            f"{len(cast)} speaking characters, "
            f"{project.total_elements()} elements."
        )
        tally = getattr(project, "highlight_tally", None)
        if tally:
            marks = sum(tally.values())
            departments = ", ".join(f"{count} {name}" for name, count in sorted(tally.items()))
            text += f"\nRead {marks} highlighted passages: {departments}."
        return text
