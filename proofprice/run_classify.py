"""Read a claim file, classify every row, print what a run would cost.

Spends no credits. Usage:
    python -m proofprice.run_classify <file.xls[x]> [profile] [--lane A,B,C,D]
"""
import collections
import sys

from proofprice import classify, readers


def main(argv):
    path = argv[1]
    profile = argv[2] if len(argv) > 2 and not argv[2].startswith("--") else None
    show_lanes = None
    for arg in argv:
        if arg.startswith("--lane"):
            show_lanes = set(arg.split("=", 1)[1].upper().split(","))

    profile, rows = readers.read(path, profile)
    rows = classify.classify_all(rows)

    print("file    : %s" % path.split("\\")[-1])
    print("profile : %s (%s)" % (profile, readers.PROFILES[profile][0]))
    print("rows    : %d" % len(rows))
    print()

    summary = classify.summarise(rows)
    total_value = sum(r.get("own_total") or 0 for r in rows)
    print("%-6s %-28s %6s  %12s  %7s" % ("LANE", "", "rows", "own value", "% value"))
    print("-" * 66)
    for lane in ("A", "B", "C", "D"):
        info = summary[lane]
        share = 100 * info["own_total"] / total_value if total_value else 0
        print("%-6s %-28s %6d  %12s  %6.0f%%"
              % (lane, info["label"], info["rows"],
                 format(info["own_total"], ",.0f"), share))
    print("-" * 66)
    print("%-6s %-28s %6d  %12s" % ("", "total", len(rows), format(total_value, ",.0f")))
    print()

    est = classify.credit_estimate(rows)
    print("searched      : %d rows" % est["searched"])
    print("refused free  : %d rows (no credits)" % est["refused_free"])
    print("credits       : %d  (~$%.2f at 25/row cross-shop)" % (est["credits"], est["usd"]))
    print()

    reasons = collections.Counter(
        r["reason"].split("(")[0].strip() for r in rows if r["lane"] == "D")
    print("why rows were refused:")
    for reason, count in reasons.most_common():
        print("   %-52s %4d" % (reason[:52], count))

    if show_lanes:
        print()
        for lane in sorted(show_lanes):
            group = [r for r in rows if r["lane"] == lane]
            print("=== lane %s: %s (%d rows) ===" % (lane, classify.LANE_LABEL[lane], len(group)))
            for r in sorted(group, key=lambda r: -(r.get("own_total") or 0))[:40]:
                print("  %9s | %-26s | %-34s | %s"
                      % (format(r.get("own_total") or 0, ",.0f"),
                         (r.get("item") or "")[:26],
                         (r.get("desc") or "")[:34],
                         (r.get("query") or r["reason"])[:46]))
            print()


if __name__ == "__main__":
    main(sys.argv)
