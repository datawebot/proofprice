"""Read a spreadsheet nobody wrote a profile for.

A hand-built profile per customer does not reach sixty thousand small
companies. But none of them invented a new idea either: every contents list
has a description, usually a quantity, often a brand, sometimes an age and a
price. What differs is the wording of the headers and how far down the page
they start.

So this module does not recognise templates. It finds the header row, maps
each column to a field by what the header says, and reports the mapping so a
human can correct it once. The corrected mapping is saved against a
fingerprint of that header, and the next file from the same company needs no
confirmation.

Nothing here guesses silently: a column it cannot place is left unmapped and
named on screen.
"""
import hashlib
import json
import os
import re

from . import readers

# The words real templates use. Order inside a list does not matter; the
# matcher prefers an exact hit, then a prefix, then a containment.
FIELD_WORDS = {
    "item": ["item", "item name", "article", "product", "contents", "goods",
             "line item", "item type", "name"],
    "desc": ["description", "item description", "desc", "details", "detail",
             "particulars", "notes", "comments", "item details",
             "description of item", "description of loss"],
    "brand": ["brand", "make", "manufacturer", "maker", "brand name"],
    "model": ["model", "model #", "model no", "model number", "style",
              "style #", "sku", "part number", "part #", "serial/model"],
    "qty": ["qty", "qty.", "quantity", "count", "units", "unit", "no of items",
            "number of items", "how many", "# of items", "nbr", "pieces"],
    "room": ["room", "location", "area", "category", "class", "space",
             "room/area", "loss location"],
    "sub": ["sub-category", "subcategory", "sub category", "type", "sub type",
            "group", "sub-class"],
    "age_raw": ["age", "age (years)", "age in years", "years", "yrs",
                "yrs old", "years old", "age y", "year purchased",
                "purchase year", "date purchased", "year acquired"],
    # Deliberately NOT here: "replacement cost value", "rcv", "actual cash
    # value". Those are the columns the answer is written INTO. Reading one as
    # the owner's own figure made a blank column look like a priced claim.
    "own_price": ["price", "cost", "unit cost", "unit price", "purchase price",
                  "cost new", "todays cost new", "price each", "cost each",
                  "value", "est value", "estimated value", "owner est value",
                  "owner value", "insured value", "claimed value", "amount",
                  "orig price", "original cost", "value new"],
    "own_total": ["total", "total cost", "line total", "extended", "ext cost",
                  "total value", "total price", "amount total", "subtotal"],
    "disposition": ["disposition", "status", "restorable", "salvage",
                    "condition status", "action"],
}

# Columns the answer is written back into, when the file has them.
TARGET_WORDS = {
    "rcv": ["replacement cost value", "replacement cost", "rcv",
            "repl cost", "replacement value"],
    "dep_pct": ["dep %", "depreciation %", "dep pct", "depreciation percent",
                "% dep"],
    "dep_amt": ["dep amount", "depreciation amount", "depreciation",
                "dep amt", "less depreciation"],
    "acv": ["actual cash value", "acv", "cash value"],
}

FIELD_LABELS = {
    "item": "Item", "desc": "Description", "brand": "Brand", "model": "Model",
    "qty": "Quantity", "room": "Room", "sub": "Sub-category", "age_raw": "Age",
    "age_months": "Age, months", "own_price": "Their price",
    "own_total": "Their total", "disposition": "Disposition",
}

STORE = os.path.join(os.path.dirname(__file__), "data", "mappings.json")


def norm(text):
    """Header cells arrive with line breaks, stars and trailing colons."""
    if text is None:
        return ""
    text = str(text).replace("\n", " ").replace("\r", " ").strip().lower()
    text = re.sub(r"[*:()\[\].,]", " ", text)
    text = re.sub(r"[^a-z0-9#%/& ]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


# Columns that hold an attachment, not a value. "Item Photo" sits right next
# to "Item Description" in the Encircle pack-out sheet and matched "item".
NEVER_MAP = ("photo", "image", "picture", "attachment", "thumbnail", "link")


def _match(label, words):
    """3 for an exact header, 2 for a prefix, 1 for a mention, 0 for nothing."""
    if not label:
        return 0
    for word in words:
        if label == word:
            return 3
    for word in words:
        if label.startswith(word + " ") or label.startswith(word + "."):
            return 2
    for word in words:
        if len(word) > 3 and word in label:
            return 1
    return 0


def grid_of(path, rows=40):
    """The first rows of the first sheet, whichever format the file is."""
    out = []
    if path.lower().endswith(".xls"):
        import xlrd

        book = xlrd.open_workbook(path)
        sheet = book.sheet_by_index(0)
        for i in range(min(rows, sheet.nrows)):
            out.append(list(sheet.row_values(i)))
    else:
        import openpyxl

        book = openpyxl.load_workbook(path, data_only=True, read_only=True)
        sheet = book.worksheets[0]
        for i, raw in enumerate(sheet.iter_rows(values_only=True)):
            if i >= rows:
                break
            out.append(list(raw))
        book.close()
    return out


def _score_row(cells):
    """How much this row looks like a header: distinct fields it would fill."""
    hits = {}
    for index, cell in enumerate(cells):
        label = norm(cell)
        if not label or len(label) > 48:
            continue
        if any(word in label for word in NEVER_MAP):
            continue
        for field, words in FIELD_WORDS.items():
            score = _match(label, words)
            if score and score > hits.get(field, (0, None))[0]:
                hits[field] = (score, index)
    return hits


def _looks_like_tier(header, below):
    """Is the row under the header a second tier, or the first row of data?

    A tier is sparse and wordy: a handful of short labels like "Y" and "M".
    Data is dense and carries numbers.
    """
    filled = [v for v in below if v is not None and str(v).strip()]
    if not filled:
        return False
    head_filled = [v for v in header if v is not None and str(v).strip()]
    if len(filled) > max(2, len(head_filled) // 2):
        return False
    for value in filled:
        if isinstance(value, (int, float)):
            return False
        if len(str(value).strip()) > 14:
            return False
    return True


def find_header(grid):
    """The header row is the one whose cells name the most distinct fields.

    Real files put a title, a claim number and three blank rows above it, and
    some split the header over two tiers, so the row below is folded in when
    it adds fields the first row does not have.
    """
    best, best_row = {}, None
    for i, cells in enumerate(grid):
        hits = _score_row(cells)
        if len(hits) > len(best):
            best, best_row = hits, i
    if best_row is None or len(best) < 3:
        return None, {}

    # A second tier directly below: "Age" spanning "Y | M". Only fold it in if
    # it really is a tier and not the first row of data -- a trimmed Hyde file
    # began with "Coffee maker", the word "maker" matched Brand, and the item
    # column was read as the brand column for the whole file.
    if best_row + 1 < len(grid) and _looks_like_tier(grid[best_row], grid[best_row + 1]):
        taken = {index for _, index in best.values()}
        for field, found in _score_row(grid[best_row + 1]).items():
            if field not in best and found[1] not in taken:
                best[field] = found
                taken.add(found[1])
    columns = {field: index for field, (_, index) in best.items()}

    # Encircle writes age as two columns, years then months, with only the
    # pair spanning the word "Age". Without the second one a 7 year 8 month
    # item reads as 7 years flat.
    age_at = columns.get("age_raw")
    if age_at is not None:
        for tier in (best_row, best_row + 1):
            if tier >= len(grid):
                continue
            right = grid[tier][age_at + 1] if age_at + 1 < len(grid[tier]) else None
            if norm(right) in {"m", "mo", "mos", "month", "months"}:
                columns["age_months"] = age_at + 1
                break
    return best_row, columns


def find_targets(grid, header_row):
    """Which columns the answer belongs in, when the file provides them."""
    if header_row is None:
        return {}
    cells = list(grid[header_row])
    if header_row + 1 < len(grid):
        below = grid[header_row + 1]
        cells = [a if norm(a) else (below[i] if i < len(below) else None)
                 for i, a in enumerate(cells)]
    found = {}
    for index, cell in enumerate(cells):
        label = norm(cell)
        for target, words in TARGET_WORDS.items():
            if _match(label, words) >= 2 and target not in found:
                found[target] = index
    return found


def fingerprint(grid, header_row):
    """A stable id for this header, so a confirmed mapping can be reused.

    Keyed on the header's own words, not the filename or the row count, so
    next month's export from the same company matches.
    """
    if header_row is None:
        return None
    labels = sorted(l for l in (norm(c) for c in grid[header_row]) if l)
    return hashlib.md5(" | ".join(labels).encode("utf-8")).hexdigest()[:16]


def load_saved():
    try:
        with open(STORE, encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, ValueError):
        return {}


def save_mapping(key, mapping, targets, header_row, name=""):
    store = load_saved()
    store[key] = {"columns": mapping, "targets": targets,
                  "header_row": header_row, "name": name}
    os.makedirs(os.path.dirname(STORE), exist_ok=True)
    with open(STORE, "w", encoding="utf-8") as handle:
        json.dump(store, handle, indent=1, sort_keys=True)
    return key


def inspect(path):
    """Everything known about a file before a single row is read."""
    grid = grid_of(path)
    header_row, columns = find_header(grid)
    key = fingerprint(grid, header_row)
    saved = load_saved().get(key or "", {})
    if saved:
        columns = {k: v for k, v in saved["columns"].items()}
        header_row = saved.get("header_row", header_row)
    labels = ([str(c) for c in grid[header_row]] if header_row is not None
              else [])
    targets = saved.get("targets") or find_targets(grid, header_row)
    # A column cannot be both where the answer goes and where the owner's
    # figure comes from.
    for field in ("own_price", "own_total"):
        if columns.get(field) in set(targets.values()):
            columns.pop(field, None)
    used = set(columns.values())
    return {
        "header_row": header_row,
        "columns": columns,
        "targets": targets,
        "fingerprint": key,
        "remembered": bool(saved),
        "headers": labels,
        "unmapped": [l for i, l in enumerate(labels)
                     if i not in used and i not in set(targets.values())
                     and norm(l)],
    }


def _age(years_cell, months_cell):
    """Years, with the months column folded in when the template has one."""
    months = readers._num(months_cell)
    years = readers.parse_age(years_cell)
    if months:
        return (years or 0.0) + months / 12.0
    return years


def read_mapped(path, columns, header_row, limit_blank=30):
    """Read the rows using a column map, whatever the template is called.

    A line with a description and nothing else is a room heading, which is how
    every pack-out sheet in the field separates its sections.
    """
    grid = grid_of(path, rows=100000)
    rows = []
    room_from_heading = None
    blanks = 0
    # long sheets repeat their header every page; those rows are not items
    header_labels = {str(c).strip().lower()
                     for c in grid[header_row] if c is not None}

    def cell(raw, field):
        index = columns.get(field)
        if index is None or index >= len(raw):
            return None
        value = raw[index]
        if value is None:
            return None
        # Four rows of the Hyde file hold "  " in the description. Treated as
        # text, they emptied the line and the item was thrown away.
        if isinstance(value, str) and not value.strip():
            return None
        return value

    for i, raw in enumerate(grid[header_row + 1:], start=header_row + 2):
        if not any(str(v).strip() for v in raw if v is not None):
            blanks += 1
            if blanks > limit_blank:
                break
            continue
        blanks = 0

        desc = cell(raw, "desc")
        item = cell(raw, "item")
        text = str(desc or item or "").strip()
        if not text:
            continue
        if text.lower() in header_labels:
            continue  # a repeated header further down the sheet

        others = [cell(raw, f) for f in
                  ("qty", "brand", "model", "own_price", "own_total", "age_raw")]
        if not any(v not in (None, "") for v in others) and not cell(raw, "item"):
            room_from_heading = text
            continue

        row = readers._blank_row()
        row.update(
            row_no=i,
            room=(str(cell(raw, "room")).strip() if cell(raw, "room")
                  else room_from_heading),
            sub=(str(cell(raw, "sub")).strip() if cell(raw, "sub") else None),
            item=str(item).strip() if item else text,
            desc=str(desc).strip() if desc else None,
            brand_col=(str(cell(raw, "brand")).strip() if cell(raw, "brand")
                       else None),
            model_col=(str(cell(raw, "model")).strip() if cell(raw, "model")
                       else None),
            qty=readers._num(cell(raw, "qty")) or 1.0,
            age_raw=cell(raw, "age_raw"),
            age_years=_age(cell(raw, "age_raw"), cell(raw, "age_months")),
            disposition=(str(cell(raw, "disposition")).strip()
                         if cell(raw, "disposition") else None),
            own_price=readers._num(cell(raw, "own_price")),
            own_total=readers._num(cell(raw, "own_total")),
        )
        if row["own_total"] is None and row["own_price"] is not None:
            row["own_total"] = row["own_price"] * (row["qty"] or 1)
        rows.append(row)
    return rows


def read_any(path):
    """Read a file with no profile at all. Returns (rows, what was inspected)."""
    found = inspect(path)
    if found["header_row"] is None:
        raise ValueError(
            "No header row found in %s. The sheet needs a row naming its "
            "columns -- a description column at the very least."
            % os.path.basename(path))
    if "desc" not in found["columns"] and "item" not in found["columns"]:
        raise ValueError(
            "Found a header row in %s but no description column in it. "
            "Columns seen: %s" % (os.path.basename(path),
                                  ", ".join(found["unmapped"][:8])))
    return read_mapped(path, found["columns"], found["header_row"]), found
