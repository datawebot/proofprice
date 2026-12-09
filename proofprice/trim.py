"""Cut a big claim file down to something a person can read on one screen.

The Hyde file is 3,365 rows. Nobody wants to watch that scroll in a demo, and
no buyer reads it. This writes a smaller workbook in the same shape: the same
header, the same columns, fewer rows.

    python -m proofprice.trim proofprice/samples/hyde-household-inventory.xls
    python -m proofprice.trim <file> --categories=Furniture,Appliances --per=8

Rows whose price is already in the cache are always kept, so the cut file
still has something to show on the Results screen.
"""
import os
import sys

import openpyxl

from . import classify, mapping, pricing, readers


def pick(rows, categories=None, per_category=8, keep_cached=True):
    """Which rows survive: every cached one, then the most valuable."""
    cache = pricing.load_cache() if keep_cached else {}
    wanted = {c.strip().lower() for c in (categories or [])}

    def in_scope(row):
        if not wanted:
            return True
        return {(row.get("room") or "").lower(),
                (row.get("sub") or "").lower()} & wanted

    cached, rest = [], []
    for row in rows:
        if not in_scope(row):
            continue
        key = pricing.cache_key(row["query"]) if row.get("query") else None
        (cached if key and key in cache else rest).append(row)

    by_category = {}
    for row in sorted(rest, key=lambda r: -(r.get("own_total") or 0)):
        key = row.get("room") or "—"
        group = by_category.setdefault(key, [])
        if len(group) < per_category:
            group.append(row)

    chosen = {id(r): r for r in cached}
    for group in by_category.values():
        for row in group:
            chosen.setdefault(id(row), row)
    return sorted(chosen.values(), key=lambda r: r.get("row_no") or 0)


def write(path, rows, out_path):
    """Same header, same columns, only the chosen rows underneath."""
    grid = mapping.grid_of(path, rows=100000)
    found = mapping.inspect(path)
    header_row = found["header_row"]
    if header_row is None:
        raise ValueError("No header row in %s" % os.path.basename(path))

    book = openpyxl.Workbook()
    sheet = book.active
    sheet.title = "Contents"
    for line in grid[:header_row + 1]:
        sheet.append(["" if v is None else v for v in line])
    keep = {r["row_no"] for r in rows}
    for i, line in enumerate(grid[header_row + 1:], start=header_row + 2):
        if i in keep:
            sheet.append(["" if v is None else v for v in line])

    widths = {1: 16, 2: 20, 3: 7, 4: 26, 5: 34, 6: 7, 7: 10, 8: 14, 9: 13}
    for index, width in widths.items():
        sheet.column_dimensions[
            openpyxl.utils.get_column_letter(index)].width = width
    book.save(out_path)
    book.close()
    return out_path


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return
    path = argv[1]

    def flag(name, fallback=None):
        for arg in argv:
            if arg.startswith("--%s=" % name):
                return arg.split("=", 1)[1]
            if arg == "--" + name:
                return True
        return fallback

    categories = flag("categories")
    categories = categories.split(",") if isinstance(categories, str) else None
    per = int(flag("per", 8))
    out = flag("out") or os.path.join(
        os.path.dirname(path),
        os.path.splitext(os.path.basename(path))[0] + "-short.xlsx")

    profile, raw = readers.read(path)
    rows = classify.classify_all(raw)
    if flag("list"):
        counts = {}
        for row in rows:
            key = row.get("room") or "—"
            entry = counts.setdefault(key, [0, 0.0])
            entry[0] += 1
            entry[1] += row.get("own_total") or 0
        print("%-28s %7s %12s" % ("category", "rows", "claimed"))
        for name, (n, value) in sorted(counts.items(), key=lambda kv: -kv[1][1]):
            print("%-28s %7d %12s" % (name[:28], n, "$" + format(round(value), ",")))
        return

    chosen = pick(rows, categories, per)
    write(path, chosen, out)

    lanes = {}
    for row in chosen:
        lanes[row["lane"]] = lanes.get(row["lane"], 0) + 1
    cache = pricing.load_cache()
    priced = sum(1 for r in chosen
                 if r.get("query") and pricing.cache_key(r["query"]) in cache)
    print("read    : %s, %d rows" % (os.path.basename(path), len(rows)))
    print("kept    : %d rows (%s)"
          % (len(chosen), ", ".join("%s %d" % (k, lanes[k])
                                    for k in sorted(lanes))))
    print("priced  : %d of them already have an answer in the cache" % priced)
    print("wrote   : %s" % out)


if __name__ == "__main__":
    main(sys.argv)
