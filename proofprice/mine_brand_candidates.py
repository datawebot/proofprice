"""Mine candidate brand tokens from free-text descriptions.

Brands repeat across rows, so the vocabulary to judge is far smaller than the
row count. This prints candidates by frequency so they can be reviewed once and
then applied deterministically to every row. Costs no datawebot credits.

Usage: python mine_brand_candidates.py <hyde.xls>
"""
import collections
import re
import sys

import xlrd

# Words that look like brands to a naive matcher but are materials, colours,
# sizes, conditions or furniture nouns. Reviewed by hand, extend as needed.
STOP = set("""
a an and the of for with to in on at by per plus each set sets pair pairs
wood wooden glass metal metals leather fabric upholstered plastic brass bronze
oak pine maple cherry walnut mahogany teak wicker rattan marble granite stone
chrome steel iron aluminum copper silver gold sterling porcelain ceramic china
cotton wool silk linen velvet suede denim nylon polyester cashmere satin
black white red blue green brown beige grey gray tan cream ivory navy pink
purple yellow orange gold silver clear dark light multi multicolor assorted
large small medium mini big little oversized compact tall short wide narrow
king queen twin full single double triple ca cal california size sizes
inch inches ft foot feet cm mm yard yards sq square round oval rectangular
custom antique vintage ornate decorative handmade designer modern classic
new used good fair poor excellent condition refurbished open box
top bottom side left right front back corner center upper lower
executive ball claw pedestal hutch mirror drawer drawers shelf shelves
section sections piece pieces part parts unit units item items lot
misc various miscellaneous other others complete incomplete
electric electrical cordless corded wireless portable rechargeable battery
reg regular std standard pro professional deluxe premium basic
approx approximately est estimated total subtotal
list see attached attachment note notes
yrs yr year years old age
""".split())

TOKEN = re.compile(r"[A-Za-z][A-Za-z0-9'&.+-]{1,}")


def candidates(text):
    """Yield single tokens and two-word phrases that could name a brand."""
    # Hyde often writes "spec--Brand": split on the double dash first.
    parts = re.split(r"--|/|,|;|\.", text)
    for part in parts:
        toks = [t for t in TOKEN.findall(part)]
        keep = [t for t in toks if t.lower() not in STOP and len(t) > 1]
        for t in keep:
            yield t
        # adjacent survivors form a phrase candidate ("Taylor King")
        for i in range(len(keep) - 1):
            yield keep[i] + " " + keep[i + 1]


def main(path):
    book = xlrd.open_workbook(path)
    sheet = book.sheet_by_name("All Inventory")

    rows = []
    for i in range(7, sheet.nrows):
        item = str(sheet.cell_value(i, 3)).strip()
        if not item:
            continue
        try:
            total = float(sheet.cell_value(i, 8) or 0)
        except (TypeError, ValueError):
            total = 0.0
        rows.append({
            "category": str(sheet.cell_value(i, 0)).strip(),
            "sub": str(sheet.cell_value(i, 1)).strip(),
            "item": item,
            "desc": str(sheet.cell_value(i, 4)).strip(),
            "total": total,
        })

    freq = collections.Counter()
    value = collections.Counter()
    cats = collections.defaultdict(set)
    for r in rows:
        for c in set(candidates(r["desc"])):
            freq[c] += 1
            value[c] += r["total"]
            cats[c].add(r["sub"] or r["category"])

    print("rows: %d   distinct candidates: %d" % (len(rows), len(freq)))
    print()
    print("%-28s %5s %12s  %s" % ("CANDIDATE", "rows", "value", "where it appears"))
    print("-" * 92)
    for cand, n in freq.most_common(120):
        where = ", ".join(sorted(cats[cand])[:3])
        print("%-28s %5d %12s  %s" % (cand[:28], n, format(value[cand], ",.0f"), where[:44]))


if __name__ == "__main__":
    main(sys.argv[1])
