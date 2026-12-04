import re
from typing import Optional
from openpyxl.utils import get_column_letter
from .models import (
    Cell, RawStudentInfo, StudentCells, StudentComment, RawLesson, SheetExport, ClassBlock
)
from .xlsx_reader import SheetMatrix

CLASS_RE = re.compile(r"\b(\d+)\s*класс", re.IGNORECASE)
QUARTER_RE = re.compile(r"(\d+)\s*четверть", re.IGNORECASE)
DATE_ISO_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
DATE_DOT_RE = re.compile(r"^(\d{1,2})\.(\d{1,2})\.(\d{4})$")

STUDENT_MARKER = "Урок"
OGE_MARKER = "ДЗ"


def _col_letter(idx: int) -> str:
    result = ""
    idx += 1
    while idx > 0:
        idx, rem = divmod(idx - 1, 26)
        result = chr(65 + rem) + result
    return result


def _normalize_date(val: str) -> Optional[str]:
    val = val.strip()
    if DATE_ISO_RE.match(val):
        return val
    m = DATE_DOT_RE.match(val)
    if m:
        d, mo, y = m.groups()
        return f"{y}-{int(mo):02d}-{int(d):02d}"
    return None


def find_anchors(matrix: SheetMatrix) -> list[tuple[int, int]]:
    anchors = []
    for r, row in enumerate(matrix.rows):
        for c, cell in enumerate(row):
            if cell.value.strip().lower() == "дата":
                anchors.append((r, c))
    return anchors


def find_bounds(matrix: SheetMatrix, anchors: list[tuple[int, int]], r: int, c: int) -> tuple[int, int]:
    right = (len(matrix.rows[r]) if matrix.rows else 0) - 1
    for r2, c2 in anchors:
        if r2 == r and c2 > c:
            right = min(right, c2 - 1)

    bottom = len(matrix.rows) - 1
    for r2, c2 in anchors:
        if c2 == c and r2 > r:
            bottom = min(bottom, r2 - 1)

    return right, bottom


def _scan_native_class(matrix: SheetMatrix, r: int, c: int) -> tuple[Optional[str], Optional[str], int]:
    for row_idx in range(r - 1, -1, -1):
        row = matrix.rows[row_idx]
        for dc in (0, -1, 1, -2, 2, -3, 3):
            col_idx = c + dc
            if 0 <= col_idx < len(row):
                v = row[col_idx].value.strip()
                if not v:
                    continue
                m = CLASS_RE.search(v)
                if m:
                    return m.group(1), v, row_idx
    return None, None, 0


def _find_quarter_nearby(matrix: SheetMatrix, start_row: int, start_col: int, end_row: int) -> Optional[str]:
    for row_idx in range(start_row - 1, end_row - 1, -1):
        row = matrix.rows[row_idx]
        for dc in (0, -1, 1, -2, 2, -3, 3):
            col_idx = start_col + dc
            if 0 <= col_idx < len(row):
                v = row[col_idx].value.strip()
                if not v:
                    continue
                m = QUARTER_RE.search(v)
                if m:
                    return m.group(0).capitalize()
    return None


def _detect_block_format(types_row: list[Cell], start: int, end: int) -> str:
    markers = set()
    for i in range(start, min(end + 1, len(types_row))):
        if types_row[i].value.strip():
            markers.add(types_row[i].value.strip())

    if STUDENT_MARKER in markers:
        return "standard"
    if OGE_MARKER in markers:
        return "oge"
    return "unknown"


def _find_student_starts(types_row: list[Cell], start: int, end: int, fmt: str) -> list[tuple[int, dict]]:
    hits = []
    if fmt == "standard":
        for i in range(start, min(end + 1, len(types_row))):
            if types_row[i].value.strip() == STUDENT_MARKER:
                hits.append((i, {"lesson": i, "homework": i + 1, "test": i + 2}))
    elif fmt == "oge":
        for i in range(start, min(end + 1, len(types_row))):
            if types_row[i].value.strip() == OGE_MARKER:
                hits.append((i, {"homework": i, "comment": i + 1}))
    return hits


def _resolve_student_name(row: list[Cell], idx: int) -> str:
    if idx < len(row) and row[idx].value.strip():
        return row[idx].value.strip()
    for j in range(idx - 1, -1, -1):
        if j < len(row) and row[j].value.strip():
            return row[j].value.strip()
    return f"student_{idx}"


def _parse_block(matrix: SheetMatrix, r: int, c: int, right: int, bottom: int) -> tuple[
    dict[str, RawStudentInfo], list[RawLesson]]:
    if r + 1 >= len(matrix.rows):
        return {}, []

    names_row = matrix.rows[r]
    types_row = matrix.rows[r + 1]
    fmt = _detect_block_format(types_row, c, right)
    starts = _find_student_starts(types_row, c, right, fmt)
    if not starts:
        return {}, []

    students_info = {}
    students_meta = []

    for start_idx, cols in starts:
        name = _resolve_student_name(names_row, start_idx)
        cell_ref = f"{get_column_letter(start_idx + 1)}{r + 1}"

        raw_comments = matrix.threaded_comments.get(cell_ref, [])
        comments = [StudentComment(date=d, text=t) for d, t in raw_comments]

        if not comments:
            name_cell = names_row[start_idx] if start_idx < len(names_row) else Cell()
            if name_cell.comment:
                comments = [StudentComment(date=name_cell.comment_date, text=name_cell.comment)]

        students_info[name] = RawStudentInfo(name=name, comments=comments)
        students_meta.append({"name": name, "columns": cols})

    first_student_idx = min(idx for idx, _ in starts)
    additional_cols = {idx: _col_letter(idx) for idx in range(c + 3, first_student_idx)}

    lessons = []
    date_counters = {}

    for r_idx in range(r + 2, bottom + 1):
        row = matrix.rows[r_idx]
        raw_date = row[c].value.strip() if c < len(row) else ""
        date_value = _normalize_date(raw_date)

        if not date_value:
            continue

        date_counters[date_value] = date_counters.get(date_value, 0) + 1
        lesson_seq = date_counters[date_value]

        def cell_at(idx):
            if idx is not None and idx < len(row):
                return row[idx]
            return Cell()

        lesson = RawLesson(
            date=date_value,
            topic=cell_at(c + 1).value,
            homework=cell_at(c + 2).value,
            lesson_seq=lesson_seq,
            additional_fields={name: cell_at(idx).value for idx, name in additional_cols.items()}
        )

        for meta in students_meta:
            cols = meta["columns"]
            lesson_cell = cell_at(cols.get("lesson")) if "lesson" in cols else Cell()
            hw_cell = cell_at(cols.get("homework"))
            test_cell = cell_at(cols.get("test")) if "test" in cols else Cell()

            if "comment" in cols:
                hw_cell = Cell(value=hw_cell.value, color=hw_cell.color, comment=cell_at(cols["comment"]).value)

            lesson.students.append(StudentCells(
                student_name=meta["name"],
                lesson=lesson_cell,
                homework=hw_cell,
                test=test_cell
            ))
        lessons.append(lesson)

    return students_info, lessons


def extract_sheet(matrix: SheetMatrix, subject: str) -> SheetExport:
    anchors = find_anchors(matrix)
    if not anchors:
        return SheetExport(sheet_name=matrix.name, subject=subject)

    export = SheetExport(sheet_name=matrix.name, subject=subject)
    anchors_sorted = sorted(anchors, key=lambda x: (x[0], x[1]))

    default_title = matrix.rows[0][0].value.strip() if matrix.rows and matrix.rows[0] else ""

    for i, (r, c) in enumerate(anchors_sorted):
        right, bottom = find_bounds(matrix, anchors, r, c)

        native_level, native_title, class_row = _scan_native_class(matrix, r, c)

        if native_level:
            class_level = native_level
            raw_class_title = native_title
            default_title = raw_class_title
        else:
            m = CLASS_RE.search(default_title)
            class_level = m.group(1) if m else None
            raw_class_title = default_title
            class_row = 0

        quarter = _find_quarter_nearby(matrix, r, c, class_row)

        class_label = raw_class_title
        if quarter and quarter.lower() not in raw_class_title.lower():
            class_label = f"{raw_class_title} ({quarter})"

        students_info, lessons = _parse_block(matrix, r, c, right, bottom)

        export.classes.append(ClassBlock(
            class_level=class_level,
            class_label=class_label,
            anchor_row=r + 1,
            anchor_col=c + 1,
            students_info=students_info,
            lessons=lessons
        ))
    return export