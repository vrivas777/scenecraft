"""Scene heading grammar (English and Spanish), time of day and page eighths."""

import re
import unicodedata
from fractions import Fraction

from scenecraft.script_import.categories import _resolve_model

#: Every dash Final Draft users type between location and time of day.
DASHES = "-\u2010\u2011\u2012\u2013\u2014\u2015\u2212"


#: Interior / exterior prefixes, English and Spanish, longest first so that
#: "INT./EXT." wins over "INT.".
INT_EXT_PATTERNS: list[tuple[str, str]] = [
    (r"INT\s*\.?\s*/\s*EXT\s*\.?", "INT/EXT"),
    (r"EXT\s*\.?\s*/\s*INT\s*\.?", "INT/EXT"),
    (r"INT\s*\.?\s*-\s*EXT\s*\.?", "INT/EXT"),
    (r"I\s*/\s*E\s*\.?", "INT/EXT"),
    (r"E\s*/\s*I\s*\.?", "INT/EXT"),
    (r"INT\s*\.", "INT"),
    (r"EXT\s*\.", "EXT"),
    (r"INT\b", "INT"),
    (r"EXT\b"[:], "EXT"),
    (r"EST\s*\.", "EXT"),
]


SLUG_PREFIX_RE = re.compile(
    r"^\s*(?:\d+[A-Z]?\s+)?(" + "|".join(p for p, _ in INT_EXT_PATTERNS) + r")\s*",
    re.IGNORECASE,
)


#: Time-of-day words, accent folded, used to split the tail of a slugline.
#: Values are fed to the host's ``normalize_day_night`` so the app's own
#: vocabulary stays the single source of truth.
TIME_OF_DAY_WORDS = {
    "dia",
    "day",
    "noche",
    "night",
    "manana",
    "morning",
    "tarde",
    "afternoon",
    "atardecer",
    "dusk",
    "amanecer",
    "dawn",
    "madrugada",
    "anochecer",
    "evening",
    "sunrise",
    "sunset",
    "salida del sol",
    "puesta de sol",
    "continuo",
    "continuous",
    "continua",
    "cont",
    "later",
    "mas tarde",
    "momentos despues",
    "moments later",
    "same time",
    "misma hora",
    "magic hour",
    "hora magica",
    "twilight",
    "crepusculo",
    "unknown",
    "n/a",
}


#: Spanish -> canonical, applied before handing over to the host normalizer,
#: which only knows a handful of Spanish words.
SPANISH_TIME_MAP = {
    "dia": "Day",
    "de dia": "Day",
    "noche": "Night",
    "de noche": "Night",
    "manana": "Morning",
    "por la manana": "Morning",
    "tarde": "Afternoon",
    "por la tarde": "Afternoon",
    "atardecer": "Dusk",
    "anochecer": "Dusk",
    "crepusculo": "Dusk",
    "amanecer": "Dawn",
    "madrugada": "Dawn",
    "salida del sol": "Sunrise",
    "puesta de sol": "Sunset",
    "hora magica": "Sunset",
    "continuo": "Continuous",
    "continua": "Continuous",
    "mas tarde": "Continuous",
    "momentos despues": "Continuous",
    "misma hora": "Continuous",
    "desconocido": "Unknown",
    # English phrases the host vocabulary does not spell out.
    "magic hour": "Sunset",
    "golden hour": "Sunset",
    "later": "Continuous",
    "moments later": "Continuous",
    "same time": "Continuous",
    "continuous action": "Continuous",
    "twilight": "Dusk",
    "nightfall": "Dusk",
    "daybreak": "Dawn",
    "pre dawn": "Dawn",
    "predawn": "Dawn",
}


def _host_normalizer():
    """
    The application's own Day/Night normalizer, when it is loaded.

    Falls back to a no-op so this module can be imported and unit tested on its
    own, outside the Qt application.
    """
    try:
        return _resolve_model().normalize_day_night
    except (ImportError, AttributeError):  # pragma: no cover - standalone use
        return lambda value: "Unknown"


def fold_accents(text: str) -> str:
    """Strip diacritics so ``DÍA`` compares equal to ``DIA``."""
    decomposed = unicodedata.normalize("NFD", text)
    return "".join(c for c in decomposed if unicodedata.category(c) != "Mn")


def squeeze(text: str) -> str:
    """Collapse whitespace and trim."""
    return re.sub(r"\s+", " ", (text or "").replace("\u00a0", " ")).strip()


def looks_like_slugline(text: str) -> bool:
    """True when a bare line reads as a scene heading (PDF and TXT paths)."""
    stripped = squeeze(text)
    if not stripped or len(stripped) > 120:
        return False
    return bool(SLUG_PREFIX_RE.match(fold_accents(stripped)))


def parse_slugline(text: str) -> tuple[str, str, str, str]:
    """
    Split a scene heading into its parts.

    Returns ``(int_ext, location, time_raw, scene_number)``. The scene number is
    only returned when the heading carries a leading number, as Final Draft
    prints in numbered scripts; otherwise it is empty.

    ``INT. LOBBY - DÍA`` -> ``("INT", "LOBBY", "DÍA", "")``
    """
    raw = squeeze(text)
    if not raw:
        return "", "", "", ""

    number = ""
    leading = re.match(r"^\s*(\d+[A-Za-z]?)[\s.\-]+(?=[A-Za-z])", raw)
    if leading and re.search(r"(?i)\b(INT|EXT|EST|I/E)\b", raw[leading.end() :][:12]):
        number = leading.group(1).upper()
        raw = raw[leading.end() :]

    folded = fold_accents(raw)
    int_ext = ""
    for pattern, label in INT_EXT_PATTERNS:
        match = re.match(r"^\s*" + pattern, folded, re.IGNORECASE)
        if match:
            int_ext = label
            raw = raw[match.end() :]
            break

    # Everything after the last dash is the time of day, but only when that
    # tail actually names a time. "INT. CASA DE ANA - COCINA" keeps both parts
    # as the location.
    body = raw.strip().strip(DASHES + " ")
    location, time_raw = body, ""
    parts = re.split(r"\s*[" + DASHES + r"]\s*", body)
    if len(parts) > 1:
        tail = parts[-1].strip()
        tail_key = fold_accents(tail).lower().strip(" .")
        is_time = tail_key in TIME_OF_DAY_WORDS or tail_key in SPANISH_TIME_MAP
        # A short tail is also a time of day whenever the application's own
        # normalizer recognises it, which covers its full vocabulary plus its
        # typo tolerance ("NIGTH"). The two-word ceiling keeps real locations
        # such as "DIA DE LOS MUERTOS" from being mistaken for one.
        if not is_time and len(tail_key.split()) <= 2:
            is_time = normalize_time_of_day(tail, _host_normalizer()) != "Unknown"
        if is_time:
            time_raw = tail
            location = " - ".join(p.strip() for p in parts[:-1])

    return int_ext, squeeze(location), squeeze(time_raw), number


def normalize_time_of_day(raw: str, host_normalizer) -> str:
    """Fold a time of day onto the app's canonical vocabulary, Spanish aware."""
    key = fold_accents(squeeze(raw)).lower().strip(" .()")
    if key in SPANISH_TIME_MAP:
        return SPANISH_TIME_MAP[key]
    for phrase, canonical in SPANISH_TIME_MAP.items():
        if re.search(r"\b" + re.escape(phrase) + r"\b", key):
            return canonical
    return host_normalizer(fold_accents(raw))


def eighths_to_string(eighths: int) -> str:
    """``19`` -> ``2 3/8``; ``1`` -> ``1/8``; ``8`` -> ``1``."""
    if eighths <= 0:
        return ""
    pages, remainder = divmod(int(eighths), 8)
    if not remainder:
        return str(pages)
    fraction = f"{remainder}/8"
    return f"{pages} {fraction}" if pages else fraction


def string_to_eighths(text: str) -> int:
    """``2 3/8`` -> ``19``. Returns 0 when the value cannot be read."""
    cleaned = squeeze(text)
    if not cleaned:
        return 0
    total = Fraction(0)
    for token in cleaned.split():
        try:
            total += Fraction(token)
        except (ValueError, ZeroDivisionError):
            return 0
    return int(round(float(total) * 8))
