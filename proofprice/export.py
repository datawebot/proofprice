"""Write the answer back into the customer's own workbook.

This is the part that decides whether the tool saves work or adds it. A
restoration company exports from Encircle, sends a carrier-specific Schedule of
Loss, and has dozens of layouts to satisfy. If they have to re-key our output
into their template, two hundred rows of copy-paste costs more than the
research did.

So: same file, same columns, same order, with the empty ones filled -- plus a
Sources sheet carrying the store, link, price and as-of date behind every
figure, which is what makes a number re-checkable by the person who wants to
dispute it.
"""
import os
import shutil

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from . import classify

HEADER_FILL = PatternFill("solid", fgColor="EDEDEA")
FLAG_FILL = PatternFill("solid", fgColor="FBF1EF")
ESTIMATE_FILL = PatternFill("solid", fgColor="FAF4E9")
BOLD = Font(bold=True)
WRAP = Alignment(wrap_text=True, vertical="top")

MONEY = '"$"#,##0'


def _sheet_rows(rows, calibration):
    """The Items sheet: one row per input row, in the input's order."""
    header = [
        "Row", "Room / category", "Item", "Description", "Qty", "Age (yrs)",
        "Lane", "Brand", "Model",
        "Low", "Mid", "High", "Comparables",
        "RCV each", "RCV total", "Depreciation", "ACV",
        "Claimant / purchase price", "Difference", "Basis",
    ]
    out = [header]
    for r in rows:
        band = r.get("band") or {}
        own = r.get("own_price")
        rcv_each = r.get("rcv_each")
        difference = None
        if own and rcv_each:
            difference = rcv_each - own
        out.append([
            r.get("row_no"),
            r.get("sub") or r.get("room"),
            r.get("item"),
            r.get("desc"),
            r.get("qty"),
            round(r["age_years"], 1) if r.get("age_years") is not None else None,
            "%s - %s" % (r.get("lane"), classify.LANE_LABEL.get(r.get("lane"), "")),
            r.get("brand"),
            r.get("model"),
            band.get("low"), band.get("mid"), band.get("high"), band.get("n"),
            rcv_each,
            r.get("rcv"),
            round(r["dep_fraction"], 3) if r.get("dep_fraction") is not None else None,
            r.get("acv"),
            own,
            difference,
            r.get("basis"),
        ])
    return out


def _sheet_sources(rows):
    """Every price used, with where it came from and when it was read."""
    out = [["Row", "Item", "Shop", "Title", "Price", "Checked", "Link"]]
    for r in rows:
        for result in (r.get("kept") or []):
            price = (result.get("price") or {}).get("amount")
            out.append([
                r.get("row_no"), r.get("item"),
                result.get("shop"), result.get("title"),
                price, r.get("as_of"), result.get("url"),
            ])
    return out


def _sheet_rejected(rows):
    """What was discarded, and why. An adjuster can audit this."""
    out = [["Row", "Item", "Rejected listing", "Price", "Why"]]
    for r in rows:
        for entry in (r.get("rejected") or []):
            result = entry["result"]
            price = (result.get("price") or {}).get("amount")
            out.append([
                r.get("row_no"), r.get("item"),
                result.get("title"), price, entry["why"],
            ])
    return out


def _sheet_summary(rows, calibration, source_name):
    priced = [r for r in rows if r.get("rcv")]
    lanes = classify.summarise(rows)
    rcv_total = sum(r.get("rcv") or 0 for r in rows)
    acv_total = sum(r.get("acv") or 0 for r in rows)
    own_total = sum((r.get("own_price") or 0) * (r.get("qty") or 1) for r in priced)
    under = sum(r.get("under_valued") or 0 for r in rows)

    out = [
        ["ProofPrice summary"],
        [],
        ["Source file", source_name],
        ["Rows in file", len(rows)],
        ["Rows priced", len(priced)],
        ["Rows flagged (cannot assess)", lanes["D"]["rows"]],
        [],
        ["Total replacement cost (RCV)", rcv_total],
        ["Total after depreciation (ACV)", acv_total],
        ["Insurer under-valuation found", under],
        [],
        ["Claimant's own total on the priced rows", own_total],
        ["ProofPrice total on the same rows", sum(r.get("rcv") or 0 for r in priced)],
        [],
        ["Household calibration", calibration.get("note") or "not calibrated"],
        [],
        ["By lane"],
    ]
    for lane in ("A", "B", "C", "D"):
        info = lanes[lane]
        out.append(["  %s - %s" % (lane, info["label"]), info["rows"]])
    out += [
        [],
        ["Prices are best-effort snapshots from datawebot on the dates shown in"],
        ["the Sources sheet, not guarantees. Rows marked 'cannot assess' carry no"],
        ["price and are excluded from every total above. Calibrated estimates are"],
        ["not like-kind matches and are listed separately in the Items sheet."],
    ]
    return out


def _write(sheet, rows, widths=None, money_columns=()):
    for row in rows:
        sheet.append(row)
    if rows:
        for cell in sheet[1]:
            cell.font = BOLD
            cell.fill = HEADER_FILL
            cell.alignment = WRAP
    for index, width in enumerate(widths or [], start=1):
        sheet.column_dimensions[get_column_letter(index)].width = width
    for column in money_columns:
        letter = get_column_letter(column)
        for cell in sheet[letter][1:]:
            cell.number_format = MONEY


def write_report(rows, calibration, source_path, out_path):
    """A standalone workbook with Summary, Items, Sources and Rejected."""
    book = openpyxl.Workbook()
    book.remove(book.active)

    summary = book.create_sheet("Summary")
    _write(summary, _sheet_summary(rows, calibration, os.path.basename(source_path)),
           widths=[46, 44])
    summary["A1"].font = Font(bold=True, size=14)

    items = book.create_sheet("Items")
    _write(items, _sheet_rows(rows, calibration),
           widths=[6, 18, 26, 34, 5, 8, 24, 16, 14, 10, 10, 10, 6,
                   11, 11, 11, 11, 13, 11, 60],
           money_columns=(10, 11, 12, 14, 15, 17, 18, 19))
    for index, r in enumerate(rows, start=2):
        if r.get("lane") == "D":
            for cell in items[index]:
                cell.fill = FLAG_FILL
        elif r.get("lane") == "C":
            for cell in items[index]:
                cell.fill = ESTIMATE_FILL

    _write(book.create_sheet("Sources"), _sheet_sources(rows),
           widths=[6, 26, 18, 58, 10, 20, 60], money_columns=(5,))
    _write(book.create_sheet("Rejected"), _sheet_rejected(rows),
           widths=[6, 26, 58, 10, 40], money_columns=(4,))

    book.save(out_path)
    return out_path


# ----------------------------------------------- write back in place ------
SOL_TARGETS = {"rcv": 9, "dep_pct": 10, "dep_amt": 11, "acv": 12}


def fill_schedule_of_loss(rows, source_path, out_path):
    """Fill the empty Replacement Cost Value / Depreciation / ACV columns in an
    Encircle Schedule of Loss, leaving everything else exactly as it was.
    """
    shutil.copyfile(source_path, out_path)
    book = openpyxl.load_workbook(out_path)
    sheet = book.worksheets[0]

    by_row = {r["row_no"]: r for r in rows if r.get("row_no")}
    filled = 0
    for row_no, r in by_row.items():
        if not r.get("rcv"):
            continue
        sheet.cell(row=row_no, column=SOL_TARGETS["rcv"]).value = round(r["rcv"], 2)
        if r.get("dep_fraction") is not None:
            sheet.cell(row=row_no, column=SOL_TARGETS["dep_pct"]).value = \
                round(r["dep_fraction"], 4)
            sheet.cell(row=row_no, column=SOL_TARGETS["dep_amt"]).value = \
                round(r["rcv"] * r["dep_fraction"], 2)
        if r.get("acv") is not None:
            sheet.cell(row=row_no, column=SOL_TARGETS["acv"]).value = round(r["acv"], 2)
        filled += 1

    book.save(out_path)
    return out_path, filled
