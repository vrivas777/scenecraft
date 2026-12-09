"""Breakdown categories the importer writes into, and access to the data model."""

SCRIPT_EXTENSIONS = (".fdx", ".pdf", ".txt")


#: Categories this importer may write into. Kept as literals so the module can
#: run standalone; they are validated against the host application on import.
CAT_CAST = "Cast Members"


CAT_BACKGROUND = "Background Actors"


CAT_PROPS = "Props"


CAT_WARDROBE = "Wardrobe"


CAT_VEHICLES = "Vehicles"


CAT_SOUND = "Sound"


CAT_SFX = "Special Effects (FX)"


CAT_MAKEUP = "Makeup/Hair"


CAT_ANIMALS = "Animals"


CAT_NOTES = "Notes"


def _resolve_model():
    """
    The breakdown data model: Scene, Element, Project, CATEGORIES and
    normalize_day_night, gathered in one namespace.

    Imported on first use so the importer and the model can each be loaded on
    their own.
    """
    from scenecraft import model

    return model
