"""Decide what to do with each row before spending a single credit.

The cheapest refusal is the one made before the search runs. Everything here
is mechanical and can be read out to an adjuster line by line.

Lanes
  A  like-kind      brand and a model/spec -> search, compare, defensible
  B  like-kind      brand, no model        -> search, place by tier marker
  C  estimate       no brand, but a category and quality markers -> calibrated
  D  cannot assess  nothing to go on       -> no price, out of every total
"""
import re

from . import brands

LANE_LIKE_KIND_MODEL = "A"
LANE_LIKE_KIND_BRAND = "B"
LANE_ESTIMATE = "C"
LANE_REFUSE = "D"

LANE_LABEL = {
    "A": "like-kind (brand + model)",
    "B": "like-kind (brand)",
    "C": "calibrated estimate",
    "D": "cannot assess",
}

# Dispositions that mean the item is being cleaned or kept, not replaced.
# Pricing these inflates the claim, which is the accusation our buyers work
# hardest to avoid.
REPLACED_DISPOSITIONS = {"non-restorable", "to be assessed", ""}

MODEL_TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9-]{2,}")
UNIT_ONLY = re.compile(
    r"^\d+(\.\d+)?\s*(gb|tb|mb|mhz|ghz|cu|ft|in|inch|inches|qt|cup|cups|oz|lb|"
    r"lbs|w|v|k|pc|pk|ct|yr|yrs|line)$",
    re.IGNORECASE,
)


NOT_MODELS = {"2-line", "3-line", "4-pack", "cat5e", "cat6", "usb2", "usb3",
              "mp3", "hd1080", "4k", "1080p", "720p", "a-1", "s-video"}


def model_token(text, brand=None):
    """A model number looks like letters and digits together: P4014dn, V700, T41.

    Pure measurements (500gb, 8 cup, 2-line) are not models, and neither is a
    fragment of the brand name: "Cuisinart--14 cup" must not yield
    "Cuisinart--14". Separators are split first so each side is judged alone.
    """
    if not text:
        return None
    pieces = re.split(r"--|[-/,;]|\s+", text)
    for token in pieces:
        token = token.strip()
        if len(token) < 3:
            continue
        if not MODEL_TOKEN.fullmatch(token):
            continue
        if not (any(c.isalpha() for c in token) and any(c.isdigit() for c in token)):
            continue
        if UNIT_ONLY.match(token):
            continue
        if token.lower() in NOT_MODELS:
            continue
        if brand and brand.split()[0] in token.lower():
            continue
        return token
    return None


# Bed and furniture sizes are words, not numbers, and for a mattress the size
# decides the price more than anything else. Leaving "CA King" out of the query
# returned Twin and Queen comparables for a California King and under-valued
# the row by half.
SIZE_WORDS = re.compile(
    r"\b(ca(?:l(?:ifornia)?)?\s+king|california\s+king|split\s+king|"
    r"split\s+queen|eastern\s+king|king|queen|full|twin\s+xl|twin|"
    r"xl\s+twin|bunk|crib|daybed)\b", re.IGNORECASE)

MEASURE = re.compile(
    r"\d+(\.\d+)?\s*(cu\s*ft|cup|cups|qt|quart|gal|gb|tb|mp|megapixel|"
    r"inch|in\b|\"|'|mm|cm|watt|w\b|piece|pc|seat|seats|drawer|drawers)",
    re.IGNORECASE)


# "King" is a bed size on a mattress and part of the name on a Taylor King
# sofa. Appending it to "Sofa" sent the search looking for a king-size couch
# and, worse, missed the answer we had already paid for.
# A word set, not a pattern: the Hyde file spells it "Matress", and a
# word boundary written into a regex here is one more thing to get wrong.
SLEEP_WORDS = {
    "mattress", "matress", "bed", "beds", "bedding", "boxspring",
    "boxsprings", "headboard", "footboard", "bedframe", "duvet",
    "comforter", "bedspread", "quilt", "sheet", "sheets", "pillow",
    "pillows", "pillowcase", "blanket", "coverlet", "daybed", "bunk",
    "crib", "futon",
}


def is_sleep_item(text):
    """True when a bed size is a real size for this row, not part of a name.

    "King" is a size on a mattress and part of the maker on a Taylor King
    sofa. Sending "Sofa King" to the search looked for a king-size couch,
    and missed the answer already paid for.
    """
    return bool(SLEEP_WORDS & set(re.findall("[a-z]+", (text or "").lower())))


def spec_token(text, allow_size=True):
    """A size or capacity that narrows the search: CA King, 25 cu ft, 8 cup.

    Bed sizes only count on something you sleep on or dress a bed with.
    """
    if not text:
        return None
    size = SIZE_WORDS.search(text) if allow_size else None
    measure = MEASURE.search(text)
    parts = []
    if size:
        # normalise the many spellings of a California King
        raw = size.group(0).strip()
        if re.match(r"ca(l(ifornia)?)?\s+king", raw, re.IGNORECASE):
            raw = "California King"
        parts.append(raw)
    if measure:
        parts.append(measure.group(0).strip())
    return " ".join(parts) if parts else None


def short_noun(text, words=4):
    """The searchable part of an item name.

    Encircle writes the whole description into the item column: "Sneakers -
    black and purple, mesh upper, foam sole". Sent whole, the search matched
    the adjectives and returned adidas and Veja. Everything after the first
    comma or dash is the claimant describing their own copy, not the product.
    """
    if not text:
        return ""
    head = re.split(r"\s+[-–]\s+|[,(;]", text, 1)[0]
    return " ".join(head.split()[:words]).strip()


def _join(*parts):
    """Join query parts, dropping blanks and anything already said.

    Encircle puts the same text in the item and the description columns, so a
    naive join searched for "Sofa Sofa".
    """
    out = []
    for part in parts:
        part = (part or "").strip()
        if not part:
            continue
        lowered = part.lower()
        if any(lowered in seen.lower() or seen.lower() in lowered for seen in out):
            continue
        out.append(part)
    return " ".join(out)


def _text_of(row):
    parts = [row.get("item") or "", row.get("desc") or "",
             row.get("brand_col") or "", row.get("model_col") or ""]
    return " ".join(p for p in parts if p).strip()


def classify(row):
    """Return the row with lane, reason, query and brand filled in."""
    out = dict(row)
    desc = row.get("desc") or ""
    item = row.get("item") or ""
    blob = _text_of(row)

    out["brand"] = None
    out["model"] = None
    out["spec"] = None
    out["tier"] = 0
    out["tier_marker"] = None
    out["query"] = None
    out["shop"] = None
    out["bulk"] = False

    # 1. Rows that carry no value because they sit in another line.
    excluded = brands.is_excluded(desc) or brands.is_excluded(item)
    if excluded:
        out.update(lane=LANE_REFUSE,
                   reason="counted in another line (%r)" % excluded)
        return out

    # 2. Motor vehicles belong on the auto policy, not this one.
    vehicle = brands.vehicle_marker(item)
    if vehicle:
        out.update(lane=LANE_REFUSE,
                   reason="motor vehicle (%r): not covered by a contents "
                          "policy, this belongs on the auto policy" % vehicle)
        return out

    # 3. Items that are not being replaced at all.
    disposition = (row.get("disposition") or "").strip().lower()
    if disposition and disposition not in REPLACED_DISPOSITIONS:
        out.update(lane=LANE_REFUSE,
                   reason="disposition %r: cleaned or kept, not replaced"
                          % row["disposition"])
        return out

    # 3. Software licences are not retail products any more.
    software = brands.is_software(blob)
    if software:
        out.update(lane=LANE_REFUSE,
                   reason="software licence (%r): not a retail product" % software)
        return out

    # Brand: from a real column first, else from the free text.
    brand = None
    if row.get("brand_col"):
        brand = brands.find_brand(row["brand_col"]) or row["brand_col"].strip().lower()
    if not brand:
        brand = brands.find_brand(blob)
    out["brand"] = brand

    # Models live in the description or a model column, never in the item noun:
    # "Sauce, A-1" and "Mouse, Travel" are names, not part numbers.
    model_text = " ".join(x for x in [row.get("model_col") or "", desc] if x)
    model = (row.get("model_col") or "").strip() or model_token(model_text, brand)
    out["model"] = model or None

    # 4. Cables, cartridges, mounts: priced far below what they serve.
    accessory = brands.is_accessory(item) or brands.is_accessory(desc)
    if accessory and not model:
        out.update(lane=LANE_REFUSE,
                   reason="accessory (%r): not claimed in its own right" % accessory)
        return out

    # 5. One row holding many different things cannot be priced per unit.
    composite = brands.is_composite(blob)
    out["spec"] = spec_token(blob, allow_size=is_sleep_item(blob))
    out["tier"], out["tier_marker"] = brands.tier_hint(blob)

    if composite:
        out.update(lane=LANE_REFUSE,
                   reason="composite row (%r): one line holds several items" % composite)
        return out

    # 6. Lanes.
    if brand and model:
        # Brand and model identify the product on their own. Adding the item
        # noun and the claimant's adjectives made the search match those words
        # instead: "breville BES870XL Espresso machine" returned Rocket,
        # Profitec and Illy and not one Breville, while "Breville BES870XL"
        # alone returns the machine itself at $549.95.
        out.update(lane=LANE_LIKE_KIND_MODEL,
                   reason="brand %r with model %r" % (brand, model),
                   query=" ".join(x for x in [brand, model] if x))
    elif brand:
        out.update(lane=LANE_LIKE_KIND_BRAND,
                   reason="brand %r, no model" % brand,
                   query=" ".join(x for x in [brand, short_noun(item),
                                              out["spec"]] if x))
    elif item and (out["spec"] or out["tier_marker"] or len(desc) > 3):
        # Many unbranded units on one line are a bag of different things, not
        # N copies of one product: 25 "Suits, 2-piece Custom" are 25 different
        # suits. Still estimable, but as a per-unit average, and said so.
        out["bulk"] = (row.get("qty") or 1) >= 5
        out.update(lane=LANE_ESTIMATE,
                   reason="no brand; category plus markers (%s)%s"
                          % (out["tier_marker"] or out["spec"] or "description",
                             "; bulk line" if out["bulk"] else ""),
                   # With no brand, the claimant's adjectives are the only
                   # thing narrowing the search, so lane C keeps them.
                   query=_join(item, (desc or "")[:60]))
    else:
        out.update(lane=LANE_REFUSE,
                   reason="no brand, no model, no usable description")

    return out


def classify_all(rows):
    return [classify(r) for r in rows]


# Credits, from the live catalogue: a cross-shop search is 25, a named shop 5.
CREDITS_CROSS_SHOP = 25
CREDITS_NAMED_SHOP = 5


def credit_estimate(rows, cross_shop=True):
    """What a run would cost, and how much is refused for free."""
    per = CREDITS_CROSS_SHOP if cross_shop else CREDITS_NAMED_SHOP
    searched = [r for r in rows if r["lane"] in ("A", "B", "C")]
    refused = [r for r in rows if r["lane"] == "D"]
    return {
        "rows": len(rows),
        "searched": len(searched),
        "refused_free": len(refused),
        "credits": len(searched) * per,
        "usd": len(searched) * per * 0.001,
        "per_row": per,
    }


def summarise(rows):
    """Counts and claimed value by lane, for the review screen."""
    out = {}
    for lane in ("A", "B", "C", "D"):
        group = [r for r in rows if r["lane"] == lane]
        out[lane] = {
            "label": LANE_LABEL[lane],
            "rows": len(group),
            "own_total": sum(r.get("own_total") or 0 for r in group),
        }
    return out
