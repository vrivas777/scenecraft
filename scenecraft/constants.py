"""Application identity, workbook layout, breakdown categories and Day/Night values."""

APP_NAME = "Scenecraft"


APP_VERSION = "1.0.0"


ORG_NAME = "Scenecraft"

# Saved breakdown projects (plain JSON).
PROJECT_EXTENSION = ".scx"


# Row layout of the source workbook (one sheet per scene).
ROW_TITLE = 1


ROW_SCENE_NUMBER = 2


ROW_SCENE_HEADING = 3


ROW_PAGE_COUNT = 4


ROW_DAY_NIGHT = 5


ROW_LOCATION = 6


ROW_DESCRIPTION = 7


ROW_HEADERS = 9


ROW_FIRST_CATEGORY = 10


ROW_LAST_CATEGORY = 31


COL_LABEL = 1


COL_VALUE = 2


COL_NOTES = 3


CATEGORIES: list[str] = [
    "Cast Members",
    "Background Actors",
    "Stunts",
    "Vehicles",
    "Props",
    "Camera",
    "Special Effects (FX)",
    "Wardrobe",
    "Makeup/Hair",
    "Animals",
    "Greenery",
    "Mechanical Effects",
    "Music",
    "Sound",
    "Art Department",
    "Set Dressing",
    "Special Equipment",
    "Security",
    "Additional Labor",
    "Miscellaneous",
    "Visual Effects (VFX)",
    "Notes",
]


# Short tags used in compact views.
CATEGORY_TAGS: dict[str, str] = {
    "Cast Members": "CAST",
    "Background Actors": "BG",
    "Stunts": "STNT",
    "Vehicles": "VEH",
    "Props": "PROP",
    "Camera": "CAM",
    "Special Effects (FX)": "SFX",
    "Wardrobe": "WARD",
    "Makeup/Hair": "MUH",
    "Animals": "ANML",
    "Greenery": "GRN",
    "Mechanical Effects": "MECH",
    "Music": "MUS",
    "Sound": "SND",
    "Art Department": "ART",
    "Set Dressing": "DRSS",
    "Special Equipment": "EQIP",
    "Security": "SEC",
    "Additional Labor": "LABR",
    "Miscellaneous": "MISC",
    "Visual Effects (VFX)": "VFX",
    "Notes": "NOTE",
}


CATEGORY_COLORS: dict[str, str] = {
    "Cast Members": "#e0b44a",
    "Background Actors": "#c8a24a",
    "Stunts": "#e2704a",
    "Vehicles": "#8ea4c8",
    "Props": "#6fb3d2",
    "Camera": "#9d8ec8",
    "Special Effects (FX)": "#e2894a",
    "Wardrobe": "#c88ea4",
    "Makeup/Hair": "#d18ec0",
    "Animals": "#8fbf7f",
    "Greenery": "#6fae6f",
    "Mechanical Effects": "#a0a6ae",
    "Music": "#b28ed1",
    "Sound": "#7f9fd1",
    "Art Department": "#d1a97f",
    "Set Dressing": "#c2b07f",
    "Special Equipment": "#7fbdc2",
    "Security": "#cf6f6f",
    "Additional Labor": "#9aa5b1",
    "Miscellaneous": "#8f96a3",
    "Visual Effects (VFX)": "#3fc8c3",
    "Notes": "#7d8590",
}


# Canonical Day/Night vocabulary. Source workbooks are inconsistent
# ("DAY", "day", "Nigth", "N/A (memory realm)", "Unknow"), so every value is
# folded onto one of these labels on import and on edit.
DAY_NIGHT_VALUES = [
    "Day",
    "Night",
    "Morning",
    "Afternoon",
    "Evening",
    "Dawn",
    "Dusk",
    "Sunrise",
    "Sunset",
    "Continuous",
    "Unknown",
]


DAY_NIGHT_ALIASES = {
    "day": "Day",
    "days": "Day",
    "daytime": "Day",
    "dia": "Day",
    "d": "Day",
    "night": "Night",
    "nights": "Night",
    "nighttime": "Night",
    "nite": "Night",
    "noche": "Night",
    "n": "Night",
    "morning": "Morning",
    "manana": "Morning",
    "afternoon": "Afternoon",
    "aft": "Afternoon",
    "tarde": "Afternoon",
    "evening": "Evening",
    "dawn": "Dawn",
    "amanecer": "Dawn",
    "dusk": "Dusk",
    "twilight": "Dusk",
    "atardecer": "Dusk",
    "sunrise": "Sunrise",
    "sunset": "Sunset",
    "magichour": "Sunset",
    "continuous": "Continuous",
    "continued": "Continuous",
    "cont": "Continuous",
    "continuo": "Continuous",
    "unknown": "Unknown",
    "unknow": "Unknown",
    "unkown": "Unknown",
    "na": "Unknown",
    "n/a": "Unknown",
    "tbd": "Unknown",
    "none": "Unknown",
    "": "Unknown",
}


DAY_NIGHT_COLORS = {
    "Day": "#d8a657",
    "Morning": "#e0c07a",
    "Afternoon": "#d99a5b",
    "Sunset": "#e07b5b",
    "Dusk": "#a78bc8",
    "Evening": "#8ea4c8",
    "Night": "#7f9fd1",
    "Dawn": "#b7a06a",
    "Sunrise": "#e0b06a",
    "Continuous": "#9aa3ad",
    "Unknown": "#6f7883",
}


STATUS_VALUES = ["Pending", "Confirmed", "Omitted"]


STATUS_COLORS = {
    "Pending": "#d8a657",
    "Confirmed": "#4fc98a",
    "Omitted": "#8f96a3",
}
