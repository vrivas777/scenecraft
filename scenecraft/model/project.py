"""A whole breakdown: scenes, cross-references and statistics."""

import json
from collections import Counter, OrderedDict
from datetime import datetime

from scenecraft.constants import APP_NAME, APP_VERSION, CATEGORIES, DAY_NIGHT_VALUES
from scenecraft.model.scene import Scene


class Project:
    """A full breakdown project: an ordered collection of scenes."""

    def __init__(self, title: str = "Untitled Breakdown"):
        self.title = title
        self.scenes: list[Scene] = []
        self.source_path: str = ""
        self.project_path: str = ""
        self.dirty: bool = False

    # -- queries ----------------------------------------------------------
    def locations(self) -> list[str]:
        return sorted({s.location for s in self.scenes if s.location})

    def day_night_values(self) -> list[str]:
        present = {s.day_night for s in self.scenes if s.day_night}
        ordered = [value for value in DAY_NIGHT_VALUES if value in present]
        ordered += sorted(present - set(ordered))
        return ordered

    def normalized_day_night_count(self) -> int:
        """How many scenes had their Day/Night value rewritten on import."""
        return sum(
            1
            for scene in self.scenes
            if scene.day_night_raw.strip() and scene.day_night_raw.strip() != scene.day_night
        )

    def total_elements(self) -> int:
        return sum(scene.count() for scene in self.scenes)

    def category_totals(self) -> "OrderedDict[str, int]":
        totals = OrderedDict((category, 0) for category in CATEGORIES)
        for scene in self.scenes:
            for category in CATEGORIES:
                totals[category] += scene.count(category)
        return totals

    def scenes_with_category(self, category: str) -> list[Scene]:
        return [scene for scene in self.scenes if scene.count(category) > 0]

    @staticmethod
    def normalize_key(text: str) -> str:
        """Fold case, punctuation and spacing so element variants group together."""
        cleaned = text.strip().lower()
        for character in ".,;:!?\"'()[]":
            cleaned = cleaned.replace(character, " ")
        cleaned = " ".join(cleaned.split())
        if cleaned.endswith("s") and len(cleaned) > 4:
            cleaned = cleaned[:-1]
        return cleaned

    def element_index(self) -> dict[str, dict[str, list[Scene]]]:
        """Map category -> element label -> list of scenes using it."""
        index: dict[str, dict[str, list[Scene]]] = {}
        for category in CATEGORIES:
            groups: dict[str, list[Scene]] = {}
            labels: dict[str, Counter] = {}
            for scene in self.scenes:
                for element in scene.elements.get(category, []):
                    text = element.text.strip()
                    if not text:
                        continue
                    key = self.normalize_key(text)
                    groups.setdefault(key, [])
                    labels.setdefault(key, Counter())
                    labels[key][text] += 1
                    if scene not in groups[key]:
                        groups[key].append(scene)
            bucket: dict[str, list[Scene]] = {}
            for key, scenes in groups.items():
                label = labels[key].most_common(1)[0][0]
                bucket[label] = scenes
            index[category] = bucket
        return index

    def status_counts(self) -> Counter:
        counter = Counter()
        for scene in self.scenes:
            counter.update(scene.status_counts())
        return counter

    # -- persistence ------------------------------------------------------
    def to_dict(self) -> dict:
        return {
            "app": APP_NAME,
            "version": APP_VERSION,
            "title": self.title,
            "source_path": self.source_path,
            "saved_at": datetime.now().isoformat(timespec="seconds"),
            "scenes": [scene.to_dict() for scene in self.scenes],
        }

    def save_json(self, path: str) -> None:
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(self.to_dict(), handle, indent=2, ensure_ascii=False)
        self.project_path = path
        self.dirty = False

    @staticmethod
    def load_json(path: str) -> "Project":
        with open(path, "r", encoding="utf-8") as handle:
            data = json.load(handle)
        project = Project(title=data.get("title", "Untitled Breakdown"))
        project.source_path = data.get("source_path", "")
        project.project_path = path
        project.scenes = [Scene.from_dict(s) for s in data.get("scenes", [])]
        project.scenes.sort(key=lambda s: s.sort_key)
        return project
