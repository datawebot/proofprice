"""End to end: file in, priced file out.

    python -m proofprice.pipeline <file.xls[x]> [profile] [--out report.xlsx]

Reads whatever prices are already cached; rows with no cached answer stay
unpriced and say so, so the pipeline is safe to run with an empty cache.
"""
import os
import sys

from proofprice import classify, export, pricing, readers, valuation


def run(path, profile=None, slice_only=False, limit=None):
    profile, rows = readers.read(path, profile)
    rows = classify.classify_all(rows)

    if slice_only:
        from proofprice.fetch_prices import choose_slice
        rows = choose_slice(rows, limit or 64)

    cache = pricing.load_cache()

    priced = []
    for row in rows:
        entry = cache.get(pricing.cache_key(row["query"])) if row.get("query") else None
        if not entry:
            out = dict(row)
            out.update(band=None, kept=[], rejected=[], as_of=None,
                       reason=row.get("reason") if row["lane"] == "D"
                       else "not yet priced (no cached answer)")
            priced.append(out)
            continue

        result = pricing.price_row(row, entry["payload"])
        out = dict(row)
        out.update(
            band=result["band"],
            kept=result["kept"],
            rejected=result["rejected"],
            brand_check=result["brand_check"],
            as_of=entry["payload"].get("as_of") or entry.get("fetched_at"),
        )
        if not result["priced"]:
            out["reason"] = result["reason"]
        priced.append(out)

    valued, calibration = valuation.value_all(priced)
    return profile, valued, calibration


def main(argv):
    path = argv[1]
    profile = argv[2] if len(argv) > 2 and not argv[2].startswith("--") else None
    out_path = None
    slice_only = "--slice" in argv
    for index, arg in enumerate(argv):
        if arg.startswith("--out"):
            out_path = arg.split("=", 1)[1] if "=" in arg else argv[index + 1]

    profile, rows, calibration = run(path, profile, slice_only=slice_only)

    priced = [r for r in rows if r.get("rcv")]
    unpriced = [r for r in rows if not r.get("rcv")]
    rcv = sum(r.get("rcv") or 0 for r in rows)
    acv = sum(r.get("acv") or 0 for r in rows)
    own = sum((r.get("own_price") or 0) * (r.get("qty") or 1) for r in priced)

    print("file        : %s" % os.path.basename(path))
    print("rows        : %d   priced %d   unpriced %d" % (len(rows), len(priced), len(unpriced)))
    print("RCV total   : $%s" % format(rcv, ",.0f"))
    print("ACV total   : $%s" % format(acv, ",.0f"))
    if own:
        print("claimant    : $%s on the same rows  (ProofPrice $%s, %+.0f%%)"
              % (format(own, ",.0f"), format(sum(r["rcv"] for r in priced), ",.0f"),
                 100 * (sum(r["rcv"] for r in priced) - own) / own))
    print("calibration : %s" % (calibration.get("note") or "n/a"))
    print()

    if priced:
        print("%-28s %-26s %10s %10s %9s" % ("ITEM", "DESCRIPTION", "RCV", "claimant", "diff"))
        print("-" * 88)
        for r in sorted(priced, key=lambda r: -(r.get("rcv") or 0))[:25]:
            own_each = r.get("own_price")
            diff = ("%+.0f%%" % (100 * (r["rcv_each"] - own_each) / own_each)
                    if own_each else "-")
            print("%-28s %-26s %10s %10s %9s"
                  % ((r.get("item") or "")[:28], (r.get("desc") or "")[:26],
                     format(r["rcv_each"], ",.0f"),
                     format(own_each, ",.0f") if own_each else "-", diff))

    if out_path:
        export.write_report(rows, calibration, path, out_path)
        print()
        print("wrote %s" % out_path)


if __name__ == "__main__":
    main(sys.argv)
