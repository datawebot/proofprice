"""Read real claim spreadsheets into one row shape.

Every file in the field has its own layout: the header sits on row 5, 7 or 8,
spans two tiers, and room names appear as bare rows between the items. So each
format gets a profile, and a profile is confirmed once per customer rather
than guessed per file.
"""
import os
import re

ITEM_FIELDS = (
    "row_no",      # 1-based row in the source sheet, for writing back
    "room",        # room or category
    "sub",         # sub-category
    "item",        # the noun: "Rice cooker"
    "desc",        # free text, where brand usually hides
    "brand_col",   # brand, when the file has a column for it
    "model_col",   # model, when the file has a column for it
    "qty",
    "age_years",
    "age_raw",
    "disposition",   # Encircle: Non-Restorable / Restore/Refinish / ...
    "insurer_price",  # per unit, when present
    "own_price",      # the claimant's or contractor's own figure, per unit
    "own_total",      # their line total
)


def _blank_row():
    return {k: None for k in ITEM_FIELDS}


def _num(value):
    if value is None or value == "":
        return None
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip().replace("$", "").replace(",", "")
    try:
        return float(text)
    except ValueError:
        return None


def parse_age(raw):
    """Hyde writes age as a code, not a number.

    Seen in the real file: -10, -20, -30, -1, -5, 30, '1-10', '1-20', '1-30',
    '1-40', '5-30'. A leading minus reads as "up to N years"; a bare 30 as
    "30 or more"; a range as its midpoint. Returns years, or None.
    """
    if raw is None or raw == "":
        return None
    text = str(raw).strip()
    if not text:
        return None
    # "1-30" -> midpoint
    span = re.fullmatch(r"(\d+)\s*-\s*(\d+)", text)
    if span:
        low, high = float(span.group(1)), float(span.group(2))
        return (low + high) / 2
    try:
        value = float(text)
    except ValueError:
        return None
    if value < 0:
        # "-10" means younger than 10 years: take the midpoint of 0..10
        return abs(value) / 2
    return value


# --------------------------------------------------------------------------
# Hyde: a real household inventory filled in by a fire survivor.
# Columns: CATEGORY | SUB-CATEGORY | LINE | ITEM | DESCRIPTION | AGE |
#          HOW MANY | TODAYS COST NEW | TOTAL COST | n/a | ROOM | ...
# Header on sheet row 7 (1-based), data from row 8.
# --------------------------------------------------------------------------
def read_hyde(path):
    import xlrd

    book = xlrd.open_workbook(path)
    sheet = book.sheet_by_name("All Inventory")
    rows = []
    for i in range(7, sheet.nrows):
        item = str(sheet.cell_value(i, 3)).strip()
        if not item:
            continue
        row = _blank_row()
        row.update(
            row_no=i + 1,
            room=str(sheet.cell_value(i, 0)).strip(),
            sub=str(sheet.cell_value(i, 1)).strip(),
            item=item,
            desc=str(sheet.cell_value(i, 4)).strip(),
            qty=_num(sheet.cell_value(i, 6)) or 1.0,
            age_raw=str(sheet.cell_value(i, 5)).strip(),
            age_years=parse_age(sheet.cell_value(i, 5)),
            own_price=_num(sheet.cell_value(i, 7)),
            own_total=_num(sheet.cell_value(i, 8)),
        )
        rows.append(row)
    return rows


# --------------------------------------------------------------------------
# Encircle Schedule of Loss: the document sent to the insurer.
# Header on sheet rows 5-6, data from row 7. Room names sit in the
# Description column with no number in column A.
# Columns: No. | Description | Brand | Model | QTY | Age Y | Age M |
#          Purchase Price | Replacement Cost Value | Dep % | Dep Amount |
#          Actual Cash Value | Replacement Invoice Amt | Balance Of Claim
# --------------------------------------------------------------------------
SOL_COLUMNS = {
    "no": 0, "desc": 1, "brand": 2, "model": 3, "qty": 4,
    "age_y": 5, "age_m": 6, "purchase": 7, "rcv": 8,
    "dep_pct": 9, "dep_amt": 10, "acv": 11,
}


def read_encircle_sol(path):
    import openpyxl

    book = openpyxl.load_workbook(path, data_only=True)
    sheet = book.worksheets[0]
    grid = [list(r) for r in sheet.iter_rows(values_only=True)]
    book.close()

    rows = []
    room = None
    for i, raw in enumerate(grid[6:], start=7):
        def cell(key):
            index = SOL_COLUMNS[key]
            return raw[index] if index < len(raw) else None

        number = cell("no")
        desc = cell("desc")
        desc_text = str(desc).strip() if desc is not None else ""
        number_text = str(number).strip() if number is not None else ""

        # A room header: a description with no item number.
        if desc_text and not number_text:
            room = desc_text
            continue
        if not desc_text:
            continue

        years = _num(cell("age_y")) or 0.0
        months = _num(cell("age_m")) or 0.0
        age = years + months / 12 if (years or months) else None

        row = _blank_row()
        row.update(
            row_no=i,
            room=room,
            item=desc_text,
            desc=desc_text,
            brand_col=(str(cell("brand")).strip() if cell("brand") else None),
            model_col=(str(cell("model")).strip() if cell("model") else None),
            qty=_num(cell("qty")) or 1.0,
            age_years=age,
            age_raw="%sy %sm" % (int(years), int(months)) if age else None,
            own_price=_num(cell("purchase")),
        )
        rows.append(row)
    return rows


# --------------------------------------------------------------------------
# Encircle Detailed Spreadsheet: the pack-out inventory, 27 columns, with the
# Disposition column that says whether an item is even being replaced.
# Header rows 5-6, data from row 7.
# --------------------------------------------------------------------------
DETAILED_COLUMNS = {
    "room": 0, "box": 1, "location": 2, "item_photo": 3, "desc": 4,
    "brand": 5, "disposition": 6, "condition": 7, "qty": 8,
    "tag_photo": 9, "model": 10, "serial": 11, "receipt": 12,
    "retailer": 13, "repl_source": 14, "purchase_each": 15,
    "purchase_total": 16, "age_y": 17, "age_m": 18,
}


def read_encircle_detailed(path):
    import openpyxl

    book = openpyxl.load_workbook(path, data_only=True)
    sheet = book.worksheets[0]
    grid = [list(r) for r in sheet.iter_rows(values_only=True)]
    book.close()

    rows = []
    for i, raw in enumerate(grid[6:], start=7):
        def cell(key):
            index = DETAILED_COLUMNS[key]
            return raw[index] if index < len(raw) else None

        desc = cell("desc")
        desc_text = str(desc).strip() if desc is not None else ""
        if not desc_text or desc_text == "Item Description":
            continue

        years = _num(cell("age_y")) or 0.0
        months = _num(cell("age_m")) or 0.0
        age = years + months / 12 if (years or months) else None

        row = _blank_row()
        row.update(
            row_no=i,
            room=(str(cell("room")).strip() if cell("room") else None),
            item=desc_text,
            desc=desc_text,
            brand_col=(str(cell("brand")).strip() if cell("brand") else None),
            model_col=(str(cell("model")).strip() if cell("model") else None),
            qty=_num(cell("qty")) or 1.0,
            age_years=age,
            disposition=(str(cell("disposition")).strip() if cell("disposition") else None),
            own_price=_num(cell("purchase_each")),
        )
        rows.append(row)
    return rows


PROFILES = {
    "hyde": ("Hyde household inventory (.xls)", read_hyde),
    "encircle_sol": ("Encircle Schedule of Loss", read_encircle_sol),
    "encircle_detailed": ("Encircle Detailed Spreadsheet", read_encircle_detailed),
}


# What each layout says about itself in its own header rows. A customer's file
# will not be named after its template, so the filename is the last thing to
# trust -- these are the words the vendor prints at the top of the sheet.
# A marker only counts as proof if no other template would print it. Any
# contents sheet can have a "Replacement Cost Value" column -- a generic one
# written by a restoration company in Texas was read as an Encircle Schedule
# of Loss on exactly that basis, and then mapped with the wrong columns.
# So each profile names a phrase that belongs to it alone, and the supporting
# words only decide between profiles once that phrase is present.
PROFILE_SIGNATURE = {
    "encircle_sol": ("balance of claim", "replacement invoice"),
    "encircle_detailed": ("data tag", "replacement source", "disposition"),
    "hyde": ("todays cost new", "today's cost new", "sub-category"),
}
PROFILE_MARKERS = {
    "encircle_detailed": ("disposition", "replacement source", "tag photo",
                          "item photo", "box"),
    "encircle_sol": ("replacement cost value", "balance of claim", "dep %",
                     "dep amount", "replacement invoice"),
    "hyde": ("sub-category", "todays cost new", "today's cost new",
             "total cost", "how many"),
}


def _header_text(path, rows=12):
    """The first few rows flattened to one lowercase string."""
    out = []
    if path.lower().endswith(".xls"):
        import xlrd

        book = xlrd.open_workbook(path)
        sheet = book.sheet_by_index(0)
        for i in range(min(rows, sheet.nrows)):
            out.extend(str(v) for v in sheet.row_values(i))
    else:
        import openpyxl

        book = openpyxl.load_workbook(path, data_only=True, read_only=True)
        sheet = book.worksheets[0]
        for i, raw in enumerate(sheet.iter_rows(values_only=True)):
            if i >= rows:
                break
            out.extend(str(v) for v in raw if v is not None)
        book.close()
    return " | ".join(out).lower()


def detect_profile(path):
    """Read the sheet's own header rows and decide which layout it is.

    The filename is no help: a real customer's export is called
    "Smith_Contents_FINAL(2).xlsx". The header words are what the template
    actually prints, so they are what gets matched. Returns None when nothing
    scores, so the caller can ask instead of guessing.
    """
    try:
        text = _header_text(path)
    except Exception:
        text = ""

    scores = {}
    for name, markers in PROFILE_MARKERS.items():
        signature = PROFILE_SIGNATURE[name]
        if not any(phrase in text for phrase in signature):
            continue
        scores[name] = sum(1 for marker in markers if marker in text)
    if scores:
        best = max(scores, key=scores.get)
        if scores[best] >= 2:
            return best

    # Nothing recognisable in the header. One weak fallback: only the Hyde
    # reader can open the old .xls format at all.
    if path.lower().endswith(".xls"):
        return "hyde"
    name = os.path.basename(path).lower()
    for key, words in (("encircle_sol", ("schedule", "loss")),
                       ("encircle_detailed", ("detailed", "packout", "pack-out"))):
        if any(word in name for word in words):
            return key
    return None


AUTO = "auto"


def label(profile):
    """What to call a layout on screen."""
    if profile == AUTO:
        return "columns read from the header row"
    return PROFILES[profile][0] if profile in PROFILES else str(profile)


def read(path, profile=None):
    asked = profile
    profile = profile or detect_profile(path)
    if profile not in PROFILES:
        # No hand-written profile fits. That is the normal case outside the
        # three templates we happen to have seen, so it is not an error: the
        # column headers are read instead and the mapping is shown on screen.
        from . import mapping

        rows, found = mapping.read_any(path)
        for row in rows:
            if row.get("own_total") is None and row.get("own_price") is not None:
                row["own_total"] = row["own_price"] * (row.get("qty") or 1)
        return AUTO, rows
    # Two Encircle layouts share a file format and both open without error, so
    # the wrong one returns nonsense rather than raising. If the sheet's own
    # header rows say it is a different layout, that wins over the choice.
    if asked:
        seen = detect_profile(path)
        if seen and seen != profile:
            raise ValueError(
                "%s looks like %s, not %s. Its own header row says so."
                % (os.path.basename(path), PROFILES[seen][0], PROFILES[profile][0]))

    # The two libraries do not overlap: xlrd reads only the old .xls, openpyxl
    # only the new .xlsx. Say so here rather than letting one of them throw.
    # A profile is tied to one file format: xlrd reads only the old .xls,
    # openpyxl only .xlsx. A sheet saved in the other format is not an error
    # though -- the column mapper reads either, so it takes over. Re-saving a
    # claim as .xlsx is the most ordinary thing a customer can do.
    old_format = path.lower().endswith(".xls")
    if old_format != (profile == "hyde"):
        from . import mapping

        rows, _ = mapping.read_any(path)
        for row in rows:
            if row.get("own_total") is None and row.get("own_price") is not None:
                row["own_total"] = row["own_price"] * (row.get("qty") or 1)
        return AUTO, rows
    rows = PROFILES[profile][1](path)

    # Encircle files carry a price per unit and no line total. Without a total
    # every Encircle row is worth None, which shows as a dash on screen and,
    # worse, leaves choose_slice with nothing to rank by -- so the 64 rows it
    # picks would be arbitrary rather than the most valuable.
    for row in rows:
        if row.get("own_total") is None and row.get("own_price") is not None:
            row["own_total"] = row["own_price"] * (row.get("qty") or 1)
    return profile, rows
