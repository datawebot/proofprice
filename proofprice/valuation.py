"""RCV, depreciation, ACV -- and the two cases where a new retail price is the
wrong answer.

RCV is new-for-old by definition: the policy asks for the cost to replace with
a NEW item of like kind and quality, and age is handled afterwards by
depreciation. So quoting current retail is correct -- except twice:

1. Wrong tier. A new mass-market sectional is not like kind and quality to a
   custom one. Both are new; only the quality differs. Handled by calibrating
   unbranded rows to the percentile the household's identifiable brands sit at.

2. No new equivalent exists. A thirty-year-old china cabinet with curved glass
   and carved feet has no retail counterpart at any price. Its replacement is a
   comparable antique or a maker's quote, and that has to be said out loud
   because the basis is different.
"""
import re
import statistics

# Straight-line depreciation: age divided by useful life, capped. Editable per
# carrier, because every carrier publishes its own table and a wrong default
# looks amateur to an adjuster.
USEFUL_LIFE_YEARS = {
    "electronics": 6,
    "appliances": 12,
    "furniture": 15,
    "clothing": 5,
    "personal": 5,
    "carpet": 10,
    "recreation": 10,
    "house": 10,
    "medical": 5,
    "food": 0,       # consumables are not depreciated
    "jewelry": 0,    # and neither is jewellery
    "other": 10,
}
DEFAULT_LIFE_YEARS = 10

# Maximum depreciation: carriers rarely take an item to zero while it is still
# in use. 90% leaves a floor.
MAX_DEPRECIATION = 0.90

ANTIQUE_MARKERS = re.compile(
    r"\b(antique|vintage|hand[- ]?carved|hand[- ]?made|handmade|curved glass|"
    r"ball and claw|claw foot|inlaid|marquetry|burl|estate|heirloom|"
    r"custom made|custom-made|bespoke|one of a kind)\b", re.IGNORECASE)

ANTIQUE_AGE_YEARS = 30


# The table above is a default, not a standard. Every carrier publishes its
# own, and the method a state recognises differs too, so the table in force is
# held here and can be swapped for the customer's before anything is valued.
# Saying "editable per carrier" while the numbers were welded into the module
# would have been a claim the code did not keep.
_IN_FORCE = {
    "name": "ProofPrice default",
    "lives": dict(USEFUL_LIFE_YEARS),
    "default_life": DEFAULT_LIFE_YEARS,
    "max_depreciation": MAX_DEPRECIATION,
}


def use_table(lives=None, default_life=None, max_depreciation=None, name=None):
    """Point the engine at one customer's depreciation table.

    Pass only what differs; everything else keeps the default. Call with no
    arguments to go back to the default table.
    """
    if lives is None and default_life is None and max_depreciation is None             and name is None:
        _IN_FORCE.update(name="ProofPrice default",
                         lives=dict(USEFUL_LIFE_YEARS),
                         default_life=DEFAULT_LIFE_YEARS,
                         max_depreciation=MAX_DEPRECIATION)
        return dict(_IN_FORCE)
    if lives is not None:
        _IN_FORCE["lives"] = dict(lives)
    if default_life is not None:
        _IN_FORCE["default_life"] = default_life
    if max_depreciation is not None:
        _IN_FORCE["max_depreciation"] = max_depreciation
    if name is not None:
        _IN_FORCE["name"] = name
    return dict(_IN_FORCE)


def table_in_force():
    """What the numbers on screen were computed with, for the audit trail."""
    return dict(_IN_FORCE)


def category_of(row):
    for key in (row.get("sub") or "", row.get("room") or ""):
        lowered = key.lower()
        for name in _IN_FORCE["lives"]:
            if name in lowered:
                return name
    return "other"


def useful_life(row):
    return _IN_FORCE["lives"].get(category_of(row), _IN_FORCE["default_life"])


def depreciation(row):
    """Return (fraction, explanation)."""
    life = useful_life(row)
    if not life:
        return 0.0, "%s is not depreciated" % category_of(row)
    age = row.get("age_years")
    if age is None:
        return None, "age not given, so no depreciation could be applied"
    fraction = min(age / life, _IN_FORCE["max_depreciation"])
    return fraction, "%.0f of a %d-year useful life (%s), %s table" % (
        age, life, category_of(row), _IN_FORCE["name"])


def needs_secondhand_basis(row):
    """True when no new equivalent exists, with the marker that says so."""
    blob = " ".join(x for x in [row.get("item") or "", row.get("desc") or ""] if x)
    marker = ANTIQUE_MARKERS.search(blob)
    if marker:
        return True, marker.group(0).lower()
    age = row.get("age_years")
    if age and age >= ANTIQUE_AGE_YEARS and category_of(row) == "furniture":
        return True, "%.0f years old" % age
    return False, None


# ------------------------------------------------------ house calibration --
def house_percentile(priced_rows):
    """Where this household's identifiable items sit inside their own brands'
    price ranges.

    Measured, not assumed: for every row we could price against a real brand,
    compare what the owner claimed with the band the market returned. If the
    owner's figures land high across the board, an unbranded row from the same
    house belongs high too -- and the basis is written out so an adjuster can
    argue with the method rather than call it arbitrary.
    """
    positions = []
    for row in priced_rows:
        band = row.get("band")
        own = row.get("own_price")
        if not band or not own:
            continue
        low, high = band["low"], band["high"]
        if high <= low:
            continue
        positions.append(max(0.0, min(1.0, (own - low) / (high - low))))

    if len(positions) < 5:
        return None, "only %d comparable rows: too few to calibrate" % len(positions)

    median = statistics.median(positions)
    return median, ("%d identifiable items price at the %.0fth percentile of "
                    "their own brands' ranges" % (len(positions), 100 * median))


def apply_calibration(band, percentile):
    """Place an unbranded row at the household's percentile of its category band."""
    if not band or percentile is None:
        return None
    prices = band["prices"]
    index = max(0, min(len(prices) - 1, int(round(percentile * (len(prices) - 1)))))
    return prices[index]


# -------------------------------------------------------------- valuation --
def value_row(row, percentile=None):
    """Return the row with rcv, depreciation, acv and the basis for each."""
    out = dict(row)
    band = row.get("band")
    qty = row.get("qty") or 1.0

    out["rcv_each"] = None
    out["rcv"] = None
    out["acv"] = None
    out["dep_fraction"] = None
    out["basis"] = None
    out["under_valued"] = None
    out["confidence"] = row.get("confidence") or "none"

    if not band:
        out["basis"] = row.get("reason") or "not priced"
        return out

    lane = row.get("lane")
    if lane in ("A", "B"):
        out["rcv_each"] = band["mid"]
        out["basis"] = "like-kind: %s, %d comparables" % (band["basis"], band["n"])
    else:
        calibrated = apply_calibration(band, percentile)
        if calibrated is None:
            out["basis"] = "category range only, no calibration available"
            out["rcv_each"] = band["mid"]
            # Nothing identified it and nothing calibrated it. That is the
            # weakest figure the engine produces, whatever the band looked
            # like, so it never claims more than low.
            out["confidence"] = "low"
        else:
            out["rcv_each"] = calibrated
            out["basis"] = (
                "calibrated estimate: category range $%s-$%s, placed at the "
                "household percentile"
                % (format(band["low"], ",.0f"), format(band["high"], ",.0f")))

    secondhand, marker = needs_secondhand_basis(row)
    out["secondhand_basis"] = marker if secondhand else None
    if secondhand:
        # The policy form settles antiques and collectors items at actual cash
        # value, not replacement cost, so a retail figure is the wrong basis
        # here. We still give it -- the customer validates, we do not decide --
        # but at the lowest confidence and with the reason in front of it.
        out["confidence"] = "low"
        out["basis"] = ("no new equivalent exists (%s): the retail figure "
                        "below is a floor, and this row needs a secondhand "
                        "comparable or a maker's quote" % marker)

    out["rcv"] = out["rcv_each"] * qty

    fraction, note = depreciation(row)
    out["dep_fraction"] = fraction
    out["dep_basis"] = note
    if fraction is not None:
        out["acv"] = out["rcv"] * (1 - fraction)

    insurer = row.get("insurer_price")
    if insurer and band:
        # Under-valued only where the figure is defensible: a calibrated
        # estimate is not evidence an adjuster has to accept.
        if lane in ("A", "B") and insurer < band["low"] * 0.98:
            out["under_valued"] = (band["low"] - insurer) * qty
        else:
            out["under_valued"] = 0.0

    return out


def value_all(rows):
    """Price every row, calibrating the unbranded ones against the branded."""
    priced = [r for r in rows if r.get("band")]
    percentile, note = house_percentile(
        [r for r in priced if r.get("lane") in ("A", "B")])
    out = [value_row(r, percentile) for r in rows]
    return out, {"percentile": percentile, "note": note}
