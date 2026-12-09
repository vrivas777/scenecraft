"""Suggests breakdown elements from ALL CAPS words in the action, with an English and Spanish lexicon."""

import re

from scenecraft.script_import.categories import (
    CAT_ANIMALS,
    CAT_BACKGROUND,
    CAT_MAKEUP,
    CAT_PROPS,
    CAT_SFX,
    CAT_SOUND,
    CAT_VEHICLES,
    CAT_WARDROBE,
)
from scenecraft.script_import.sluglines import fold_accents, squeeze

#: Screenwriting convention: the first appearance of a prop, vehicle or effect
#: is typed in capitals. These keywords route a detected term to a department.
#: Everything unmatched falls back to Props, always as Pending.
CAPS_LEXICON: list[tuple[str, tuple[str, ...]]] = [
    (
        CAT_WARDROBE,
        (
            "vestido",
            "traje",
            "camisa",
            "abrigo",
            "chaqueta",
            "saco",
            "falda",
            "pantalon",
            "zapatos",
            "tacos",
            "tacones",
            "botas",
            "sombrero",
            "gorra",
            "uniforme",
            "corbata",
            "guantes",
            "bufanda",
            "mascara",
            "dress",
            "suit",
            "shirt",
            "coat",
            "jacket",
            "skirt",
            "pants",
            "shoes",
            "heels",
            "boots",
            "hat",
            "uniform",
            "tie",
            "gloves",
            "scarf",
            "gown",
            "robe",
        ),
    ),
    (
        CAT_VEHICLES,
        (
            "auto",
            "carro",
            "coche",
            "camioneta",
            "camion",
            "moto",
            "motocicleta",
            "bicicleta",
            "taxi",
            "autobus",
            "bus",
            "ambulancia",
            "patrulla",
            "barco",
            "lancha",
            "avion",
            "helicoptero",
            "tren",
            "car",
            "truck",
            "van",
            "motorcycle",
            "bike",
            "boat",
            "plane",
            "helicopter",
            "train",
            "sedan",
            "suv",
        ),
    ),
    (
        CAT_SOUND,
        (
            "crack",
            "bang",
            "boom",
            "crash",
            "slam",
            "click",
            "beep",
            "ring",
            "scream",
            "grito",
            "disparo",
            "estruendo",
            "golpe",
            "chirrido",
            "sirena",
            "siren",
            "alarma",
            "alarm",
            "eco",
            "silencio",
        ),
    ),
    (
        CAT_SFX,
        (
            "humo",
            "fuego",
            "llamas",
            "explosion",
            "lightning",
            "thunder",
            "relampago",
            "rayo",
            "trueno",
            "explodes",
            "explode",
            "exploded",
            "explota",
            "chispa",
            "chispas",
            "sangre",
            "lluvia",
            "niebla",
            "viento",
            "smoke",
            "fire",
            "flames",
            "spark",
            "sparks",
            "blood",
            "rain",
            "fog",
            "wind",
            "steam",
        ),
    ),
    (
        CAT_MAKEUP,
        (
            "cicatriz",
            "herida",
            "moreton",
            "maquillaje",
            "peluca",
            "barba",
            "tatuaje",
            "scar",
            "wound",
            "bruise",
            "wig",
            "beard",
            "tattoo",
        ),
    ),
    (
        CAT_ANIMALS,
        (
            "perro",
            "gato",
            "caballo",
            "pajaro",
            "raton",
            "serpiente",
            "dog",
            "cat",
            "horse",
            "bird",
            "rat",
            "snake",
            "cow",
            "vaca",
        ),
    ),
    (
        CAT_BACKGROUND,
        (
            "agents",
            "guards",
            "soldiers",
            "police",
            "crowd",
            "pedestrians",
            "extras",
            "guardias",
            "soldados",
            "policias",
            "multitud",
            "transeuntes",
        ),
    ),
]


#: Capitalised words that carry no production meaning.
CAPS_STOPWORDS = {
    "int",
    "ext",
    "est",
    "dia",
    "day",
    "noche",
    "night",
    "continuous",
    "continuo",
    "cut",
    "to",
    "fade",
    "in",
    "out",
    "the",
    "end",
    "fin",
    "y",
    "and",
    "o",
    "or",
    "de",
    "del",
    "la",
    "el",
    "los",
    "las",
    "un",
    "una",
    "of",
    "a",
    "on",
    "off",
    "os",
    "vo",
    "cont",
    "mas",
    "more",
    "flashback",
    "montage",
    "insert",
    "pov",
    "smash",
    "match",
    "dissolve",
    "later",
    "beat",
    "no",
    "si",
    "yes",
    "ok",
    "sr",
    "sra",
    "señor",
    "senor",
    # Descriptors that follow a character name and are not production items.
    "humana",
    "humano",
    "humanas",
    "humanos",
    "identica",
    "identico",
    "otra",
    "otro",
    "misma",
    "mismo",
    "voz",
    "voice",
    "joven",
    "young",
    "viejo",
    "vieja",
    "old",
    "adulto",
    "adulta",
    "nino",
    "nina",
    "child",
    "años",
    "anos",
    "years",
    "continua",
    "tarde",
}


#: A CAPS run must be at least this long to be considered.
CAPS_MIN_LENGTH = 3


CAPS_RUN_RE = re.compile(
    r"\b(?:[A-ZÁÉÍÓÚÑÜ][A-ZÁÉÍÓÚÑÜ0-9'’.\-]*"
    r"(?:\s+(?:DE|DEL|LA|EL|LOS|LAS|Y|OF|THE|AND)\s+)?"
    r"(?:\s+[A-ZÁÉÍÓÚÑÜ][A-ZÁÉÍÓÚÑÜ0-9'’.\-]*)*)\b"
)


def classify_caps_term(term: str) -> str:
    """Route a detected CAPS term to a breakdown category."""
    words = fold_accents(term).lower().replace("-", " ").split()
    for category, keywords in CAPS_LEXICON:
        if any(word in keywords for word in words):
            return category
    return CAT_PROPS


def detect_caps_terms(action_text: str, known_characters: set) -> dict[str, list[str]]:
    """
    Pull capitalised nouns out of an action block.

    Character names already collected from the dialogue are skipped, since they
    belong to Cast Members and are added there by the reader. So are phrases
    built around a character name, which is how a script introduces a variant
    of someone already on screen ("OTRA MIA", "MIA JOVEN").
    """
    found: dict[str, list[str]] = {}
    character_words = {
        word
        for name in known_characters
        for word in re.split(r"[^A-ZÁÉÍÓÚÑÜ0-9]+", fold_accents(name).upper())
        if len(word) > 2 and not word.isdigit()
    }
    for match in CAPS_RUN_RE.finditer(action_text or ""):
        term = squeeze(match.group(0))
        # A sentence break inside the run means two separate things were
        # matched: "CLAXON. A donde" must not become one element.
        term = re.split(r"\.\s+", term)[0]
        term = squeeze(re.sub(r"\b[A-ZÁÉÍÓÚÑÜ]\b\s*$", "", term))
        # A run that starts a sentence picks up its article: "A GAS STOVE flares".
        term = squeeze(re.sub(r"^(?:A|AN|THE|UN|UNA|EL|LA|LOS|LAS)\s+", "", term))
        term = term.strip(".,;:'\u2019-")
        if len(term) < CAPS_MIN_LENGTH:
            continue
        folded = fold_accents(term).lower()
        if folded in CAPS_STOPWORDS:
            continue
        if all(word in CAPS_STOPWORDS for word in folded.split()):
            continue
        if not any(character.isalpha() for character in term):
            continue
        term_words = set(re.split(r"[^A-ZÁÉÍÓÚÑÜ0-9]+", fold_accents(term).upper()))
        if fold_accents(term).upper() in known_characters:
            continue
        if term_words & character_words:
            continue
        # A single short token that is not in the lexicon is usually a name or
        # an abbreviation; require either a lexicon hit or two or more words.
        category = classify_caps_term(term)
        if category == CAT_PROPS and len(term.split()) < 2 and len(term) < 5:
            continue
        bucket = found.setdefault(category, [])
        if term not in bucket:
            bucket.append(term)
    return found
