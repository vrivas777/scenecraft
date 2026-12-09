"""Reads highlighter marks from a PDF screenplay and maps each colour to a category."""

from scenecraft.script_import.categories import CAT_NOTES
from scenecraft.script_import.pdf_backend import load_pymupdf
from scenecraft.script_import.sluglines import squeeze

# A highlighted PDF is the digital version of the coloured pencils an AD runs
# over a script, so every colour is read as a department. Yellow is Visual
# Effects by default.
#
# EDIT THIS TABLE to match the colours you actually use. The name on the left
# must be one of the colours listed in HUE_RANGES below; the value on the right
# must be one of the application's categories.
HIGHLIGHT_CATEGORY_MAP: dict[str, str] = {
    "yellow": "Visual Effects (VFX)",
    "orange": "Special Effects (FX)",
    "red": "Cast Members",
    "pink": "Vehicles",
    "purple": "Props",
    "blue": "Special Equipment",
    "cyan": "Sound",
    "green": "Set Dressing",
    "brown": "Animals",
    "grey": CAT_NOTES,
}


#: Where a highlight colour lands when its colour is not in the table above.
HIGHLIGHT_FALLBACK_CATEGORY = CAT_NOTES


#: Hue bands in degrees, matched in order. Reds wrap around zero, so they are
#: listed at both ends of the circle.
HUE_RANGES: list[tuple[float, float, str]] = [
    (0, 12, "red"),
    (12, 42, "orange"),
    (42, 70, "yellow"),
    (70, 165, "green"),
    (165, 195, "cyan"),
    (195, 255, "blue"),
    (255, 290, "purple"),
    (290, 345, "pink"),
    (345, 360, "red"),
]


def rgb_to_colour_name(rgb: tuple[float, float, float]) -> str:
    """
    Name a highlight colour.

    Highlighter inks vary between PDF readers, so the hue decides the name and
    only very washed out or very dark colours fall back to grey and black.
    """
    import colorsys  # noqa: WPS433 - only needed for highlights

    red, green, blue = (max(0.0, min(1.0, float(c))) for c in rgb[:3])
    hue, lightness, saturation = colorsys.rgb_to_hls(red, green, blue)
    degrees = hue * 360.0

    if lightness < 0.12:
        return "black"
    if saturation < 0.18:
        return "grey"
    # Dark, low saturation warm tones read as brown rather than orange.
    if 12 <= degrees < 45 and lightness < 0.42:
        return "brown"
    for start, end, name in HUE_RANGES:
        if start <= degrees < end:
            return name
    return "grey"


def category_for_colour(colour_name: str) -> str:
    """Map a colour name to a breakdown category."""
    return HIGHLIGHT_CATEGORY_MAP.get(colour_name, HIGHLIGHT_FALLBACK_CATEGORY)


class Highlight:
    """One marked passage: its text, its colour and where it sits."""

    __slots__ = ("category", "colour", "page", "text", "top")

    def __init__(self, text: str, colour: str, page: int, top: float):
        self.text = text
        self.colour = colour
        self.category = category_for_colour(colour)
        self.page = page
        self.top = top

    def __repr__(self) -> str:  # pragma: no cover - debugging aid
        return f"<Highlight {self.colour} p{self.page} {self.text[:30]!r}>"


#: A highlight shorter than this is punctuation caught by a sloppy drag.
HIGHLIGHT_MIN_LENGTH = 2


#: Leading and trailing junk to trim off a marked passage.
HIGHLIGHT_TRIM = " \t\r\n.,;:!¡?¿-\u2013\u2014'\"()"


def _words_inside(words: list[tuple], rect) -> str:
    """
    Join the words whose centre falls inside a rectangle.

    Testing the centre rather than any overlap matters: a highlight rectangle is
    taller than the glyphs it covers and would otherwise pull in the lines above
    and below.
    """
    picked = []
    for x0, y0, x1, y1, word, *_rest in words:
        centre_x, centre_y = (x0 + x1) / 2.0, (y0 + y1) / 2.0
        if rect.x0 - 1 <= centre_x <= rect.x1 + 1 and rect.y0 <= centre_y <= rect.y1:
            picked.append((round(y0, 1), x0, word))
    picked.sort()
    return squeeze(" ".join(word for _y, _x, word in picked))


def extract_pdf_highlights(path: str) -> list[Highlight]:
    """
    Read every highlighted passage out of a PDF.

    Two kinds of marking are recognised. Real highlight annotations, made with
    the tool in Acrobat, Preview, Edge or a tablet, are read from their
    quadpoints, one per covered line. Flattened highlights, where the colour was
    burned into the page and no annotation survives, are recovered from the
    filled rectangles drawn behind the text.
    """
    fitz = load_pymupdf()
    if fitz is None:
        raise RuntimeError("Reading highlights needs PyMuPDF.\nRun: pip install pymupdf")

    highlights: list[Highlight] = []
    document = fitz.open(path)
    try:
        for page_index, page in enumerate(document, start=1):
            words = page.get_text("words")
            found_on_page = _annotation_highlights(fitz, page, words, page_index)
            if not found_on_page:
                found_on_page = _flattened_highlights(fitz, page, words, page_index)
            highlights.extend(found_on_page)
    finally:
        document.close()
    return highlights


def _annotation_highlights(fitz, page, words: list[tuple], page_index: int) -> list[Highlight]:
    """Highlights that still exist as PDF annotations."""
    found: list[Highlight] = []
    annotations = page.annots()
    if annotations is None:
        return found

    for annotation in annotations:
        if annotation.type[1] not in ("Highlight", "Square", "Underline"):
            continue
        colours = annotation.colors or {}
        raw = colours.get("stroke") or colours.get("fill") or []
        if not raw:
            continue
        colour = rgb_to_colour_name(tuple(raw))
        if colour in ("black", "white"):
            continue

        # Quadpoints describe one quadrilateral per covered line; without them
        # a highlight spanning two lines would be read as one wide box that
        # swallows whatever sits between the lines.
        vertices = annotation.vertices or []
        rects = []
        if len(vertices) >= 4 and isinstance(vertices[0], (tuple, list)):
            for start in range(0, len(vertices) - 3, 4):
                quad = vertices[start : start + 4]
                xs = [point[0] for point in quad]
                ys = [point[1] for point in quad]
                rects.append(fitz.Rect(min(xs), min(ys), max(xs), max(ys)))
        if not rects:
            rects = [annotation.rect]

        # One drag of the highlighter over two printed lines produces two
        # quads but is a single marked passage, so the pieces are rejoined in
        # reading order and filed as one element.
        rects.sort(key=lambda box: (round(box.y0, 1), box.x0))
        pieces = [_words_inside(words, rect) for rect in rects]
        text = squeeze(" ".join(piece for piece in pieces if piece))
        text = text.strip(HIGHLIGHT_TRIM)
        if len(text) >= HIGHLIGHT_MIN_LENGTH:
            found.append(Highlight(text, colour, page_index, rects[0].y0))
    return found


#: A flattened highlight is a wide, short filled rectangle. Anything taller is
#: a table cell or a page background and must be left alone.
FLAT_MAX_HEIGHT = 26.0


FLAT_MIN_WIDTH = 8.0


def _flattened_highlights(fitz, page, words: list[tuple], page_index: int) -> list[Highlight]:
    """Coloured rectangles painted behind the text, with no annotation left."""
    found: list[Highlight] = []
    try:
        drawings = page.get_drawings()
    except Exception:  # noqa: BLE001 - malformed content streams
        return found

    for drawing in drawings:
        fill = drawing.get("fill")
        if not fill:
            continue
        colour = rgb_to_colour_name(tuple(fill))
        if colour in ("black", "white", "grey"):
            continue
        rect = drawing.get("rect")
        if rect is None:
            continue
        if rect.height > FLAT_MAX_HEIGHT or rect.width < FLAT_MIN_WIDTH:
            continue
        text = _words_inside(words, rect).strip(HIGHLIGHT_TRIM)
        if len(text) >= HIGHLIGHT_MIN_LENGTH:
            found.append(Highlight(text, colour, page_index, rect.y0))
    return found
