"""Final Draft (.fdx) reader: scenes, page lengths, speaking characters and tags."""

import os
import re
import xml.etree.ElementTree as ET

from scenecraft.script_import.caps import detect_caps_terms
from scenecraft.script_import.categories import (
    CAT_ANIMALS,
    CAT_CAST,
    CAT_NOTES,
    CAT_PROPS,
    CAT_SFX,
    _resolve_model,
)
from scenecraft.script_import.sheets import assign_sheet_names
from scenecraft.script_import.sluglines import (
    fold_accents,
    normalize_time_of_day,
    parse_slugline,
    squeeze,
    string_to_eighths,
)

#: Final Draft paragraph types that carry no scene content.
FDX_IGNORED_TYPES = {"General", "Shot", "Transition", "New Act", "End of Act"}


#: Character cue extensions to strip: MIA 1.0 (O.S.) -> MIA 1.0
CUE_EXTENSION_RE = re.compile(
    r"\s*\((?:[^()]*)\)\s*$|\s*\b(?:V\.?O\.?|O\.?S\.?|O\.?C\.?|CONT'?D|"
    r"CONTINUED|SUPERPUESTO|OFF)\b\.?\s*$",
    re.IGNORECASE,
)


#: Final Draft tag categories -> Scenecraft categories, where the names differ.
FDX_TAG_CATEGORY_MAP = {
    "Special Effects": CAT_SFX,
    "Visual Effects": "Visual Effects (VFX)",
    "Comments": CAT_NOTES,
    "Synopsis": CAT_NOTES,
    "Script Day": CAT_NOTES,
    "Sequence": CAT_NOTES,
    "Unit": CAT_NOTES,
    "Location": CAT_NOTES,
    "Animal Wrangler": CAT_ANIMALS,
}


def _paragraph_text(paragraph: ET.Element) -> str:
    """
    Join every ``<Text>`` run of a paragraph.

    Final Draft splits a paragraph into several runs whenever styling changes,
    so bold or underlined words would otherwise be lost or duplicated.
    """
    parts = []
    for node in paragraph.iter("Text"):
        # Text nodes nested inside SceneProperties belong to the summary, not
        # to the paragraph body.
        parts.append(node.text or "")
    return squeeze("".join(parts))


def _body_text(paragraph: ET.Element) -> str:
    """Paragraph text excluding anything inside ``SceneProperties``."""
    summary_nodes = set()
    for properties in paragraph.findall("SceneProperties"):
        summary_nodes.update(id(node) for node in properties.iter("Text"))
    parts = [node.text or "" for node in paragraph.iter("Text") if id(node) not in summary_nodes]
    return squeeze("".join(parts))


def _scene_summary(paragraph: ET.Element) -> str:
    """The Navigator summary a writer may have attached to a heading."""
    properties = paragraph.find("SceneProperties")
    if properties is None:
        return ""
    summary = properties.find("Summary")
    if summary is None:
        return ""
    return squeeze(" ".join(node.text or "" for node in summary.iter("Text")))


def _clean_cue(text: str) -> str:
    """``MIA 1.0 (o.s.)`` -> ``MIA 1.0``."""
    previous = None
    cleaned = squeeze(text)
    while cleaned != previous:
        previous = cleaned
        cleaned = squeeze(CUE_EXTENSION_RE.sub("", cleaned))
    return cleaned.strip(" .,-")


def _iter_content_paragraphs(content: ET.Element):
    """
    Yield paragraphs in reading order, unwrapping dual dialogue blocks.

    Final Draft nests side-by-side dialogue inside ``<DualDialogue>``, so a flat
    ``findall("Paragraph")`` would silently drop those characters.
    """
    for child in content:
        if child.tag == "Paragraph":
            yield child
        elif child.tag in ("DualDialogue", "Group"):
            for nested in child.iter("Paragraph"):
                yield nested


class FinalDraftReader:
    """Turns a Final Draft XML document into Scenecraft ``Scene`` objects."""

    def __init__(self, detect_caps: bool = True, import_tags: bool = True):
        self.detect_caps = detect_caps
        self.import_tags = import_tags
        self.model = _resolve_model()
        self.warnings: list[str] = []

    # -- public -----------------------------------------------------------
    def read(self, path: str):
        try:
            tree = ET.parse(path)
        except ET.ParseError as error:
            raise ValueError(f"This is not a readable Final Draft file: {error}") from error

        root = tree.getroot()
        if root.tag != "FinalDraft":
            raise ValueError("This file is not a Final Draft document.")

        content = root.find("Content")
        if content is None:
            raise ValueError("The Final Draft document has no content.")

        project = self.model.Project(title=self._title(root, path))
        project.source_path = path

        scenes = self._read_scenes(content)
        scenes = [s for s in scenes if s.heading or s.count() or s.description]
        self._number_scenes(scenes)
        assign_sheet_names(scenes)
        project.scenes = scenes

        if self.import_tags:
            self._apply_tags(root, scenes)
        return project

    # -- title ------------------------------------------------------------
    def _title(self, root: ET.Element, path: str) -> str:
        title_page = root.find("TitlePage")
        if title_page is not None:
            for paragraph in title_page.iter("Paragraph"):
                text = squeeze(" ".join(n.text or "" for n in paragraph.iter("Text")))
                if text and not re.match(r"(?i)^(by|written by|de|por)\b", text):
                    return re.split(r"(?i)\bby\b", text)[0].strip() or text
        return os.path.splitext(os.path.basename(path))[0]

    # -- scenes -----------------------------------------------------------
    def _read_scenes(self, content: ET.Element) -> list:
        scenes: list = []
        current: object | None = None
        pending_action: list[str] = []
        characters: list[str] = []

        def flush() -> None:
            """Attach the accumulated action and cast to the open scene."""
            if current is None:
                return
            action = " ".join(pending_action)
            if not current.description:
                current.description = action[:600]
            self._add_cast(current, characters)
            if self.detect_caps:
                self._add_caps(current, action, characters)

        for paragraph in _iter_content_paragraphs(content):
            kind = (paragraph.get("Type") or "").strip()
            text = _body_text(paragraph)

            if kind == "Scene Heading":
                flush()
                if not text:
                    # Final Draft leaves an empty heading at the end of a
                    # document when the writer pressed return once too often.
                    current = None
                    pending_action, characters = [], []
                    continue
                current = self._new_scene(paragraph, text)
                scenes.append(current)
                pending_action, characters = [], []
                continue

            if current is None or not text:
                continue

            if kind == "Action":
                pending_action.append(text)
            elif kind == "Character":
                name = _clean_cue(text)
                if name and name not in characters:
                    characters.append(name)
            elif kind in ("Dialogue", "Parenthetical"):
                continue
            elif kind not in FDX_IGNORED_TYPES:
                pending_action.append(text)

        flush()
        return scenes

    def _new_scene(self, paragraph: ET.Element, heading_text: str):
        Scene = self.model.Scene
        int_ext, location, time_raw, inline_number = parse_slugline(heading_text)

        scene = Scene(sheet_name=heading_text)
        scene.heading = heading_text
        scene.location = location or heading_text
        scene.day_night_raw = time_raw
        scene.day_night = normalize_time_of_day(time_raw, self.model.normalize_day_night)
        scene.number = squeeze(paragraph.get("Number") or "") or inline_number

        properties = paragraph.find("SceneProperties")
        if properties is not None:
            length = squeeze(properties.get("Length") or "")
            if string_to_eighths(length):
                scene.page_count = length
            title = squeeze(properties.get("Title") or "")
            summary = _scene_summary(paragraph)
            scene.description = summary or title or ""
            page = squeeze(properties.get("Page") or "")
            if page:
                scene.category_notes.setdefault(CAT_NOTES, "")
                scene.category_notes[CAT_NOTES] = squeeze(
                    f"{scene.category_notes.get(CAT_NOTES, '')} Starts on page {page}."
                )

        scene.ensure_categories()
        # Carried for callers that patched an ``int_ext`` field into Scene; the
        # attribute is harmless when the field does not exist.
        scene.int_ext = int_ext
        return scene

    def _number_scenes(self, scenes: list) -> None:
        """Fill in sequential numbers for unnumbered scripts."""
        if any(scene.number for scene in scenes):
            counter = 0
            for scene in scenes:
                if scene.number:
                    continue
                counter += 1
                scene.number = f"x{counter}"
            return
        for index, scene in enumerate(scenes, start=1):
            scene.number = str(index)

    # -- element population ----------------------------------------------
    def _add_cast(self, scene, characters: list[str]) -> None:
        Element = self.model.Element
        existing = {e.text.upper() for e in scene.elements.get(CAT_CAST, [])}
        for name in characters:
            if name.upper() in existing:
                continue
            scene.elements.setdefault(CAT_CAST, []).append(
                Element(text=name, status="Pending", note="From dialogue")
            )
            existing.add(name.upper())

    def _add_caps(self, scene, action: str, characters: list[str]) -> None:
        Element = self.model.Element
        known = {fold_accents(name).upper() for name in characters}
        for category, terms in detect_caps_terms(action, known).items():
            if category not in self.model.CATEGORIES:
                category = CAT_PROPS
            bucket = scene.elements.setdefault(category, [])
            existing = {e.text.upper() for e in bucket}
            for term in terms:
                if term.upper() in existing:
                    continue
                bucket.append(Element(text=term, status="Pending", note="Auto - review"))
                existing.add(term.upper())

    # -- Final Draft tags -------------------------------------------------
    def _apply_tags(self, root: ET.Element, scenes: list) -> None:
        """
        Import elements the writer tagged inside Final Draft.

        Only tags that actually carry text are used; the category list every
        document ships with is ignored.
        """
        tag_data = root.find("TagData")
        if tag_data is None:
            return

        categories: dict[str, str] = {}
        for category in tag_data.iter("TagCategory"):
            identifier = category.get("Id") or ""
            name = squeeze(category.get("Name") or "")
            categories[identifier] = FDX_TAG_CATEGORY_MAP.get(name, name)

        tags = [tag for tag in tag_data.iter("Tag")]
        if not tags:
            return

        Element = self.model.Element
        by_number = {str(scene.number): scene for scene in scenes}
        applied = 0
        for tag in tags:
            text = squeeze(tag.get("Text") or "".join(node.text or "" for node in tag.iter("Text")))
            category = categories.get(tag.get("CatId") or tag.get("CategoryId") or "")
            scene_number = squeeze(tag.get("SceneNumber") or "")
            if not text or not category:
                continue
            scene = by_number.get(scene_number)
            if scene is None:
                continue
            if category not in self.model.CATEGORIES:
                continue
            bucket = scene.elements.setdefault(category, [])
            if any(e.text.upper() == text.upper() for e in bucket):
                continue
            bucket.append(Element(text=text, status="Confirmed", note="Final Draft tag"))
            applied += 1
        if applied:
            self.warnings.append(f"Imported {applied} Final Draft tags.")
