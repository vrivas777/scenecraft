"""Excel import/export (one sheet per scene) plus department, CSV and HTML reports."""

import csv
import html
import os
import re
from datetime import datetime

from scenecraft.compat import (
    Alignment,
    Border,
    Font,
    PatternFill,
    Side,
    get_column_letter,
    openpyxl,
)
from scenecraft.constants import (
    APP_NAME,
    APP_VERSION,
    CATEGORIES,
    COL_LABEL,
    COL_NOTES,
    COL_VALUE,
    ROW_DAY_NIGHT,
    ROW_DESCRIPTION,
    ROW_FIRST_CATEGORY,
    ROW_HEADERS,
    ROW_LAST_CATEGORY,
    ROW_LOCATION,
    ROW_PAGE_COUNT,
    ROW_SCENE_HEADING,
    ROW_SCENE_NUMBER,
    ROW_TITLE,
)
from scenecraft.model.project import Project
from scenecraft.model.scene import Element, Scene
from scenecraft.model.text import cell_text, normalize_day_night, split_elements

#: Export writes an element as "TEXT  (note)", with two spaces. Splitting on the
#: two spaces keeps names that contain brackets, such as "ANA (YOUNG)", intact.
ELEMENT_NOTE_RE = re.compile(r"^(?P<text>.*?\S)  \((?P<note>[^()]*)\)$")


def split_note(value: str) -> tuple[str, str]:
    """Split an exported cell entry back into its element text and note."""
    match = ELEMENT_NOTE_RE.match(value)
    if not match:
        return value, ""
    return match.group("text"), match.group("note")


class WorkbookIO:
    """Import and export of the one-sheet-per-scene breakdown workbook."""

    TEMPLATE_HINTS = ("template", "plantilla", "master", "index", "summary")

    @staticmethod
    def import_xlsx(path: str) -> Project:
        if openpyxl is None:
            raise RuntimeError("openpyxl is not installed. Run: pip install openpyxl")

        workbook = openpyxl.load_workbook(path, data_only=True)
        project = Project(title=os.path.splitext(os.path.basename(path))[0])
        project.source_path = path

        for sheet in workbook.worksheets:
            name = sheet.title
            if any(hint in name.lower() for hint in WorkbookIO.TEMPLATE_HINTS):
                continue

            scene = Scene(sheet_name=name)
            scene.number = cell_text(sheet.cell(ROW_SCENE_NUMBER, COL_VALUE).value)
            scene.heading = cell_text(sheet.cell(ROW_SCENE_HEADING, COL_VALUE).value)
            scene.page_count = cell_text(sheet.cell(ROW_PAGE_COUNT, COL_VALUE).value)
            scene.day_night_raw = cell_text(sheet.cell(ROW_DAY_NIGHT, COL_VALUE).value)
            scene.day_night = normalize_day_night(scene.day_night_raw)
            scene.location = cell_text(sheet.cell(ROW_LOCATION, COL_VALUE).value)
            scene.description = cell_text(sheet.cell(ROW_DESCRIPTION, COL_VALUE).value)

            if not scene.number:
                digits = "".join(ch for ch in name if ch.isdigit())
                scene.number = digits or name

            for row in range(ROW_FIRST_CATEGORY, ROW_LAST_CATEGORY + 1):
                label = cell_text(sheet.cell(row, COL_LABEL).value)
                if not label:
                    continue
                category = label
                values = split_elements(sheet.cell(row, COL_VALUE).value)
                values = [v for v in values if v.lower() not in ("none", "n/a", "-")]
                scene.elements[category] = [
                    Element(text=text, note=note) for text, note in map(split_note, values)
                ]
                scene.category_notes[category] = cell_text(sheet.cell(row, COL_NOTES).value)

            scene.ensure_categories()
            project.scenes.append(scene)

        project.scenes.sort(key=lambda s: s.sort_key)
        return project

    @staticmethod
    def export_scene_workbook(project: Project, path: str) -> None:
        """Write the project back out in the original one-sheet-per-scene layout."""
        workbook = openpyxl.Workbook()
        workbook.remove(workbook.active)

        header_font = Font(name="Arial", bold=True, size=11, color="FFFFFF")
        label_font = Font(name="Arial", bold=True, size=10)
        body_font = Font(name="Arial", size=10)
        header_fill = PatternFill("solid", fgColor="1F2A32")
        label_fill = PatternFill("solid", fgColor="EDEFF2")
        thin = Side(style="thin", color="BFC5CC")
        border = Border(left=thin, right=thin, top=thin, bottom=thin)
        wrap = Alignment(vertical="top", wrap_text=True)

        for scene in project.scenes:
            title = (scene.sheet_name or scene.label)[:31]
            sheet = workbook.create_sheet(title=title)
            sheet.column_dimensions["A"].width = 24
            sheet.column_dimensions["B"].width = 68
            sheet.column_dimensions["C"].width = 34

            sheet.cell(ROW_TITLE, COL_LABEL, "SCENE INFORMATION").font = header_font
            for column in (COL_LABEL, COL_VALUE, COL_NOTES):
                sheet.cell(ROW_TITLE, column).fill = header_fill

            info_rows = [
                (ROW_SCENE_NUMBER, "Scene Number:", scene.number),
                (ROW_SCENE_HEADING, "Scene Heading:", scene.heading),
                (ROW_PAGE_COUNT, "Page Count:", scene.page_count),
                (ROW_DAY_NIGHT, "Day/Night:", scene.day_night),
                (ROW_LOCATION, "Location:", scene.location),
                (ROW_DESCRIPTION, "Description:", scene.description),
            ]
            for row, label, value in info_rows:
                sheet.cell(row, COL_LABEL, label).font = label_font
                cell = sheet.cell(row, COL_VALUE, value)
                cell.font = body_font
                cell.alignment = wrap

            for column, text in (
                (COL_LABEL, "Category"),
                (COL_VALUE, "Element"),
                (COL_NOTES, "Notes"),
            ):
                cell = sheet.cell(ROW_HEADERS, column, text)
                cell.font = header_font
                cell.fill = header_fill

            row = ROW_FIRST_CATEGORY
            for category in CATEGORIES:
                label_cell = sheet.cell(row, COL_LABEL, category)
                label_cell.font = label_font
                label_cell.fill = label_fill
                label_cell.border = border
                label_cell.alignment = wrap

                items = scene.elements.get(category, [])
                lines = []
                for element in items:
                    prefix = "" if element.status == "Pending" else f"[{element.status.upper()}] "
                    suffix = f"  ({element.note})" if element.note else ""
                    lines.append(f"{prefix}{element.text}{suffix}")
                value_cell = sheet.cell(row, COL_VALUE, "\n".join(lines))
                value_cell.font = body_font
                value_cell.alignment = wrap
                value_cell.border = border

                note_cell = sheet.cell(row, COL_NOTES, scene.category_notes.get(category, ""))
                note_cell.font = body_font
                note_cell.alignment = wrap
                note_cell.border = border

                sheet.row_dimensions[row].height = max(18, 13 * max(1, len(lines)))
                row += 1

        workbook.save(path)

    @staticmethod
    def export_department_report(project: Project, path: str) -> None:
        """One sheet per department, every element listed with its scene."""
        workbook = openpyxl.Workbook()
        workbook.remove(workbook.active)

        header_font = Font(name="Arial", bold=True, size=10, color="FFFFFF")
        header_fill = PatternFill("solid", fgColor="1F2A32")
        body_font = Font(name="Arial", size=10)
        wrap = Alignment(vertical="top", wrap_text=True)

        # Overview sheet.
        overview = workbook.create_sheet("Overview")
        overview.append(["Scene", "Heading", "Day/Night", "Location", "Elements", "Pages"])
        for column in range(1, 7):
            cell = overview.cell(1, column)
            cell.font = header_font
            cell.fill = header_fill
        for scene in project.scenes:
            overview.append(
                [
                    scene.number,
                    scene.heading,
                    scene.day_night,
                    scene.location,
                    scene.count(),
                    scene.page_count,
                ]
            )
        for index, width in enumerate([10, 60, 12, 28, 12, 10], start=1):
            overview.column_dimensions[get_column_letter(index)].width = width
        overview.freeze_panes = "A2"

        for category in CATEGORIES:
            rows = []
            for scene in project.scenes:
                for element in scene.elements.get(category, []):
                    rows.append(
                        [
                            scene.number,
                            scene.heading,
                            scene.location,
                            scene.day_night,
                            element.text,
                            element.status,
                            element.note,
                        ]
                    )
            if not rows:
                continue
            title = category.replace("/", "-")[:31]
            sheet = workbook.create_sheet(title=title)
            sheet.append(["Scene", "Heading", "Location", "D/N", "Element", "Status", "Note"])
            for column in range(1, 8):
                cell = sheet.cell(1, column)
                cell.font = header_font
                cell.fill = header_fill
            for row in rows:
                sheet.append(row)
            for row_cells in sheet.iter_rows(min_row=2):
                for cell in row_cells:
                    cell.font = body_font
                    cell.alignment = wrap
            for index, width in enumerate([9, 46, 24, 9, 52, 12, 30], start=1):
                sheet.column_dimensions[get_column_letter(index)].width = width
            sheet.freeze_panes = "A2"

        workbook.save(path)

    @staticmethod
    def export_flat_csv(project: Project, path: str) -> None:
        with open(path, "w", encoding="utf-8-sig", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(
                [
                    "Scene",
                    "Heading",
                    "Day/Night",
                    "Location",
                    "Category",
                    "Element",
                    "Status",
                    "Element Note",
                    "Category Note",
                ]
            )
            for scene in project.scenes:
                for category in CATEGORIES:
                    for element in scene.elements.get(category, []):
                        writer.writerow(
                            [
                                scene.number,
                                scene.heading,
                                scene.day_night,
                                scene.location,
                                category,
                                element.text,
                                element.status,
                                element.note,
                                scene.category_notes.get(category, ""),
                            ]
                        )

    @staticmethod
    def export_html_report(project: Project, path: str, scenes: list[Scene] | None = None) -> None:
        """Printable HTML report (open in a browser and print to PDF)."""
        scenes = scenes if scenes is not None else project.scenes
        stamp = datetime.now().strftime("%Y-%m-%d %H:%M")
        parts = [
            "<!DOCTYPE html><html><head><meta charset='utf-8'>",
            f"<title>{html.escape(project.title)} - Breakdown</title>",
            "<style>",
            "body{font-family:Helvetica,Arial,sans-serif;color:#14171a;margin:32px;}",
            "h1{font-size:22px;margin:0 0 4px 0;letter-spacing:1px;}",
            ".meta{color:#6b7480;font-size:11px;margin-bottom:24px;}",
            ".scene{page-break-inside:avoid;border:1px solid #d5dae0;border-radius:6px;",
            "margin-bottom:18px;padding:14px 16px;}",
            ".scene h2{font-size:15px;margin:0 0 2px 0;}",
            ".sub{color:#6b7480;font-size:11px;margin-bottom:8px;}",
            ".desc{font-size:12px;margin-bottom:10px;}",
            "table{width:100%;border-collapse:collapse;font-size:11px;}",
            "th{text-align:left;background:#1f2a32;color:#fff;padding:5px 7px;}",
            "td{border-bottom:1px solid #e3e7ea;padding:5px 7px;vertical-align:top;}",
            "td.cat{width:150px;font-weight:600;color:#2b4450;}",
            "@media print{body{margin:12mm;} .scene{border-color:#bbb;}}",
            "</style></head><body>",
            f"<h1>{html.escape(project.title)}</h1>",
            f"<div class='meta'>Script Breakdown &middot; {len(scenes)} scenes &middot; generated {stamp} &middot; {APP_NAME} {APP_VERSION}</div>",
        ]
        for scene in scenes:
            parts.append("<div class='scene'>")
            parts.append(f"<h2>Scene {html.escape(scene.number)} &mdash; {html.escape(scene.heading)}</h2>")
            parts.append(
                "<div class='sub'>"
                + " &middot; ".join(
                    filter(
                        None,
                        [
                            html.escape(scene.day_night),
                            html.escape(scene.location),
                            f"{scene.count()} elements",
                            f"{html.escape(scene.page_count)} pages" if scene.page_count else "",
                        ],
                    )
                )
                + "</div>"
            )
            if scene.description:
                parts.append(f"<div class='desc'>{html.escape(scene.description)}</div>")
            parts.append("<table>")
            for category in CATEGORIES:
                items = scene.elements.get(category, [])
                note = scene.category_notes.get(category, "")
                if not items and not note:
                    continue
                body = "<br>".join(
                    html.escape(e.text) + (f" <i>({html.escape(e.note)})</i>" if e.note else "")
                    for e in items
                )
                if note:
                    body += f"<br><i>{html.escape(note)}</i>"
                parts.append(f"<tr><td class='cat'>{html.escape(category)}</td><td>{body}</td></tr>")
            parts.append("</table></div>")
        parts.append("</body></html>")

        with open(path, "w", encoding="utf-8") as handle:
            handle.write("\n".join(parts))
