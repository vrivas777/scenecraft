"""Cell and element text helpers, and Day/Night normalisation."""

import difflib

from scenecraft.constants import DAY_NIGHT_ALIASES


def split_elements(raw) -> list[str]:
    """Split a spreadsheet cell into individual breakdown elements."""
    if raw is None:
        return []
    text = str(raw).replace("\r\n", "\n").replace("\r", "\n")
    items = []
    for line in text.split("\n"):
        # Drop bullet characters (dash, bullet, space) from both ends.
        cleaned = line.strip().strip("-\u2022 ").strip()  # noqa: B005
        if cleaned:
            items.append(cleaned)
    return items


def cell_text(value) -> str:
    """Normalize a cell value to a trimmed string."""
    if value is None:
        return ""
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value).strip()


def normalize_day_night(raw) -> str:
    """
    Fold any spelling of a Day/Night value onto a canonical label.

    Case, punctuation, parentheticals and small typos are ignored, so
    "DAY", "day", "Day (continuous)" all become "Day", and "NIGHT", "Nigth",
    "night" all become "Night". Anything that does not name a real time of day
    ("N/A (memory realm)", "Unknow", empty) becomes "Unknown".
    """
    text = cell_text(raw).lower().strip()
    if not text:
        return "Unknown"

    # Exact alias, before any splitting ("n/a" must match as a whole).
    if text in DAY_NIGHT_ALIASES:
        return DAY_NIGHT_ALIASES[text]

    # Drop parentheticals: "Unknown (interior submarine)" -> "unknown".
    head = text.split("(")[0].strip()
    if head in DAY_NIGHT_ALIASES:
        return DAY_NIGHT_ALIASES[head]

    # Token scan, keeping the order the words appear in.
    tokens = []
    current = ""
    for character in head or text:
        if character.isalpha():
            current += character
        elif current:
            tokens.append(current)
            current = ""
    if current:
        tokens.append(current)

    for token in tokens:
        if token in DAY_NIGHT_ALIASES:
            return DAY_NIGHT_ALIASES[token]

    # Typo tolerance: "nigth" -> "night", "aftenoon" -> "afternoon".
    candidates = [key for key in DAY_NIGHT_ALIASES if len(key) > 3]
    for token in tokens:
        if len(token) < 4:
            continue
        matches = difflib.get_close_matches(token, candidates, n=1, cutoff=0.75)
        if matches:
            return DAY_NIGHT_ALIASES[matches[0]]

    return "Unknown"
