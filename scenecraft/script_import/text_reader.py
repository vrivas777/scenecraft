"""PDF and plain-text screenplay readers, and applying highlights to the breakdown."""

import re

from scenecraft.script_import.caps import detect_caps_terms
from scenecraft.script_import.categories import (
    CAT_CAST,
    CAT_NOTES,
    CAT_PROPS,
    _resolve_model,
)
from scenecraft.script_import.fdx import _clean_cue
from scenecraft.script_import.highlights import HIGHLIGHT_FALLBACK_CATEGORY, Highlight
from scenecraft.script_import.pdf_backend import load_pymupdf
from scenecraft.script_import.sheets import assign_sheet_names
from scenecraft.script_import.sluglines import (
    eighths_to_string,
    fold_accents,
    looks_like_slugline,
    normalize_time_of_day,
    parse_slugline,
    squeeze,
)

#: A US Letter screenplay page holds 55 body lines at 12pt Courier, so one
#: eighth of a page is just under 7 lines.
LINES_PER_PAGE = 55


LINES_PER_EIGHTH = LINES_PER_PAGE / 8.0


#: Header, footer and continuation noise to drop from PDF pages.
PDF_NOISE_RE = re.compile(
    r"^\s*(?:\(?\s*(?:MORE|CONTINUED|CONTINUA|CONT'?D)\s*\)?[.:]?|\d+\s*\.?|"
    r"page\s+\d+.*)\s*$",
    re.IGNORECASE,
)


class Line:
    """One printed line: its text with indentation, and where it sits."""

    __slots__ = ("text", "top")

    def __init__(self, text: str, top: float):
        self.text = text
        self.top = top


#: Courier 12 prints ten characters to the inch, and a PDF point is 1/72 inch.
POINTS_PER_CHARACTER = 7.2


def _pdf_lines(path: str) -> list[list[Line]]:
    """
    Extract text lines per page, keeping indentation and vertical position.

    Indentation is what tells a character cue apart from action, and the
    vertical position is what later ties a highlight to the scene it falls in.
    PyMuPDF is preferred because it is also the library that reads highlights;
    pdfplumber is accepted for installations that only have that one.
    """
    fitz = load_pymupdf()

    pages: list[list[Line]] = []

    if fitz is not None:
        document = fitz.open(path)
        try:
            for page in document:
                rows: dict[int, list[tuple]] = {}
                tops: dict[int, float] = {}
                for x0, y0, _x1, _y1, word, *_rest in page.get_text("words"):
                    # Words on one printed line share a baseline within a point
                    # or two, so rounding groups them without merging lines.
                    key = int(round(y0 / 3.0))
                    rows.setdefault(key, []).append((x0, word))
                    tops[key] = min(tops.get(key, y0), y0)
                lines = []
                for key in sorted(rows):
                    row = sorted(rows[key])
                    indent = int(row[0][0] / POINTS_PER_CHARACTER)
                    text = " " * indent + " ".join(word for _x, word in row)
                    lines.append(Line(text, tops[key]))
                pages.append(lines)
        finally:
            document.close()
        return pages

    try:
        import pdfplumber  # noqa: WPS433
    except ImportError:
        raise RuntimeError(
            "Reading screenplay PDFs needs PyMuPDF or pdfplumber.\nRun: pip install pymupdf"
        ) from None

    with pdfplumber.open(path) as document:
        for page in document.pages:
            text = page.extract_text(layout=True, x_density=POINTS_PER_CHARACTER)
            lines = []
            for index, raw in enumerate((text or "").split("\n")):
                lines.append(Line(raw, float(index)))
            pages.append(lines)
    return pages


def _measure_action_margin(pages: list[list[Line]]) -> int:
    """
    Find the left margin of action lines, in characters.

    Action sits at the leftmost margin of the body text, so the most common
    small indentation across the document is a reliable estimate. Sluglines
    share that margin, which only reinforces it.
    """
    counts: dict[int, int] = {}
    for lines in pages:
        for line in lines:
            stripped = line.text.strip()
            if not stripped or PDF_NOISE_RE.match(stripped):
                continue
            indent = len(line.text) - len(line.text.lstrip())
            counts[indent] = counts.get(indent, 0) + 1
    if not counts:
        return 0
    floor = min(counts)
    # Anything within a couple of characters of the leftmost text is the same
    # margin; pick the most frequent indentation in that band.
    band = {i: n for i, n in counts.items() if i <= floor + 2}
    return max(band, key=band.get)


def _read_line_based(pages: list[list[Line]], title: str, source: str, detect_caps: bool = True):
    """
    Shared reader for PDF and plain text screenplays.

    Scenes are opened on sluglines and closed on the next one. Length is
    estimated from the number of printed lines, which matches Final Draft's own
    figure closely for ordinary pages.
    """
    model = _resolve_model()
    Scene, Element = model.Scene, model.Element

    project = model.Project(title=title)
    project.source_path = source

    # Screenplay margins are fixed but their absolute position depends on how
    # the PDF was produced, so the action margin is measured from the document
    # itself and every other element is placed relative to it.
    action_margin = _measure_action_margin(pages)
    dialogue_margin = action_margin + 6
    cue_margin = action_margin + 13

    current = None
    current_lines = 0
    start_page = 1
    action_parts: list[str] = []
    characters: list[str] = []

    def close_scene() -> None:
        if current is None:
            return
        current.page_count = eighths_to_string(max(1, int(round(current_lines / LINES_PER_EIGHTH))))
        action = " ".join(action_parts)
        if not current.description:
            current.description = action[:600]
        existing = {e.text.upper() for e in current.elements.get(CAT_CAST, [])}
        for name in characters:
            if name.upper() in existing:
                continue
            current.elements.setdefault(CAT_CAST, []).append(
                Element(text=name, status="Pending", note="From dialogue")
            )
        if detect_caps:
            known = {fold_accents(n).upper() for n in characters}
            for category, terms in detect_caps_terms(action, known).items():
                if category not in model.CATEGORIES:
                    category = CAT_PROPS
                bucket = current.elements.setdefault(category, [])
                seen = {e.text.upper() for e in bucket}
                for term in terms:
                    if term.upper() not in seen:
                        bucket.append(Element(text=term, status="Pending", note="Auto - review"))
                        seen.add(term.upper())

    for page_index, lines in enumerate(pages, start=1):
        for line in lines:
            stripped = line.text.strip()
            if not stripped or PDF_NOISE_RE.match(stripped):
                continue

            if looks_like_slugline(stripped):
                close_scene()
                int_ext, location, time_raw, number = parse_slugline(stripped)
                current = Scene(sheet_name=stripped)
                current.heading = squeeze(stripped)
                current.location = location or stripped
                current.day_night_raw = time_raw
                current.day_night = normalize_time_of_day(time_raw, model.normalize_day_night)
                current.number = number
                current.ensure_categories()
                current.int_ext = int_ext
                # Anchor used to decide which scene a highlight belongs to.
                current._anchor = page_index, line.top
                start_page = page_index
                current.category_notes[CAT_NOTES] = f"Starts on page {start_page}."
                project.scenes.append(current)
                current_lines = 0
                action_parts, characters = [], []
                continue

            if current is None:
                continue

            current_lines += 1
            indent = len(line.text) - len(line.text.lstrip())
            is_cue = (
                indent >= cue_margin
                and stripped == stripped.upper()
                and len(stripped) < 40
                and any(c.isalpha() for c in stripped)
            )
            if is_cue:
                name = _clean_cue(stripped)
                if name and name not in characters:
                    characters.append(name)
            elif indent < dialogue_margin:
                action_parts.append(stripped)

    close_scene()

    if not any(scene.number for scene in project.scenes):
        for index, scene in enumerate(project.scenes, start=1):
            scene.number = str(index)
    assign_sheet_names(project.scenes)
    return project


def apply_highlights(project, highlights: list[Highlight]) -> dict[str, int]:
    """
    File every highlighted passage under the scene it was marked in.

    A highlight belongs to the last scene heading printed above it, so scenes
    are walked in reading order and each mark is given to the most recent one
    that starts at or before it on the page. Marks are added as Confirmed:
    unlike a guess from capitalisation, somebody deliberately drew over them.
    """
    model = _resolve_model()
    Element = model.Element

    anchored = [(getattr(scene, "_anchor", None), scene) for scene in project.scenes]
    anchored = [(anchor, scene) for anchor, scene in anchored if anchor]
    anchored.sort(key=lambda pair: pair[0])

    tally: dict[str, int] = {}
    for highlight in sorted(highlights, key=lambda h: (h.page, h.top)):
        position = (highlight.page, highlight.top)
        target = None
        for anchor, scene in anchored:
            # A mark sitting on the heading line itself belongs to that scene,
            # hence the small tolerance.
            if anchor <= (position[0], position[1] + 2.0):
                target = scene
            else:
                break
        if target is None:
            continue

        category = highlight.category
        if category not in model.CATEGORIES:
            category = HIGHLIGHT_FALLBACK_CATEGORY
        bucket = target.elements.setdefault(category, [])

        text = highlight.text
        existing = next((e for e in bucket if e.text.upper() == text.upper()), None)
        note = f"Highlight ({highlight.colour})"
        if existing is not None:
            # The same words already arrived from the capitalisation pass. The
            # deliberate mark outranks the guess, so promote it.
            existing.status = "Confirmed"
            existing.note = note
        else:
            bucket.append(Element(text=text, status="Confirmed", note=note))
        _drop_guesses_covered_by(target, text, category)
        tally[category] = tally.get(category, 0) + 1
    return tally


def _drop_guesses_covered_by(scene, text: str, keep_category: str) -> None:
    """
    Remove automatic guesses that a highlight has superseded.

    Marking "NAVE ESPACIAL" as a visual effect also settles the question of
    whether it was a prop, so the Pending guess filed elsewhere by the
    capitalisation pass is removed rather than left as a duplicate. Only
    automatic guesses are touched; anything typed or confirmed by hand stays.
    """
    marked = text.upper()
    for category, bucket in scene.elements.items():
        if category == keep_category:
            continue
        scene.elements[category] = [
            element
            for element in bucket
            if not (
                element.status == "Pending"
                and element.note.lower().startswith("auto")
                and (element.text.upper() in marked or marked in element.text.upper())
            )
        ]
