"""Breakdown elements and scenes."""

from collections import Counter
from dataclasses import dataclass, field

from scenecraft.constants import CATEGORIES
from scenecraft.model.text import normalize_day_night


@dataclass
class Element:
    """A single breakdown element inside a category."""

    text: str
    status: str = "Pending"
    note: str = ""

    def to_dict(self) -> dict:
        return {"text": self.text, "status": self.status, "note": self.note}

    @staticmethod
    def from_dict(data: dict) -> "Element":
        return Element(
            text=data.get("text", ""),
            status=data.get("status", "Pending"),
            note=data.get("note", ""),
        )


@dataclass
class Scene:
    """One scene of the breakdown (one worksheet in the source workbook)."""

    number: str = ""
    heading: str = ""
    int_ext: str = ""
    page_count: str = ""
    day_night: str = "Unknown"
    day_night_raw: str = ""
    location: str = ""
    description: str = ""
    sheet_name: str = ""
    elements: dict[str, list[Element]] = field(default_factory=dict)
    category_notes: dict[str, str] = field(default_factory=dict)

    def ensure_categories(self) -> None:
        for category in CATEGORIES:
            self.elements.setdefault(category, [])
            self.category_notes.setdefault(category, "")

    @property
    def sort_key(self):
        try:
            return (0, float(str(self.number).replace(",", ".")), "")
        except (TypeError, ValueError):
            return (1, 0.0, str(self.number))

    @property
    def label(self) -> str:
        return f"Scene {self.number}" if self.number else self.sheet_name

    def count(self, category: str | None = None) -> int:
        if category:
            return len(self.elements.get(category, []))
        return sum(len(v) for k, v in self.elements.items() if k != "Notes")

    def status_counts(self) -> Counter:
        counter = Counter()
        for category, items in self.elements.items():
            if category == "Notes":
                continue
            for element in items:
                counter[element.status] += 1
        return counter

    def searchable_text(self) -> str:
        chunks = [
            self.number,
            self.heading,
            self.int_ext,
            self.location,
            self.day_night,
            self.description,
        ]
        for category, items in self.elements.items():
            chunks.append(category)
            for element in items:
                chunks.append(element.text)
                chunks.append(element.note)
            chunks.append(self.category_notes.get(category, ""))
        return " \n ".join(c for c in chunks if c).lower()

    def to_dict(self) -> dict:
        return {
            "number": self.number,
            "heading": self.heading,
            "int_ext": self.int_ext,
            "page_count": self.page_count,
            "day_night": self.day_night,
            "day_night_raw": self.day_night_raw,
            "location": self.location,
            "description": self.description,
            "sheet_name": self.sheet_name,
            "elements": {
                category: [element.to_dict() for element in items]
                for category, items in self.elements.items()
            },
            "category_notes": self.category_notes,
        }

    @staticmethod
    def from_dict(data: dict) -> "Scene":
        scene = Scene(
            number=data.get("number", ""),
            heading=data.get("heading", ""),
            int_ext=data.get("int_ext", ""),
            page_count=data.get("page_count", ""),
            day_night=normalize_day_night(data.get("day_night", "")),
            day_night_raw=data.get("day_night_raw", "") or data.get("day_night", ""),
            location=data.get("location", ""),
            description=data.get("description", ""),
            sheet_name=data.get("sheet_name", ""),
        )
        for category, items in (data.get("elements") or {}).items():
            scene.elements[category] = [Element.from_dict(i) for i in items]
        scene.category_notes = dict(data.get("category_notes") or {})
        scene.ensure_categories()
        return scene
