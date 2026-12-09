"""Where to look when the thing is not sold new any more.

More sources is not automatically more accurate, and getting that wrong is
how a tool like this starts lying politely. Three rules hold it together:

1. Relevance beats volume. Asking Back Market about an antique cabinet adds
   noise, not evidence. Each category goes to the one or two markets that
   actually trade in it.

2. Never average across bases. A used Strymon DIG at $415 and a new one at
   $299 are different questions. Secondhand prices are carried in their own
   band, labelled, and never mixed into the replacement-cost figure. The
   policy form draws the same line: antiques settle at actual cash value, not
   replacement cost.

3. Short queries win. "Strymon DIG dual digital delay pedal" returned nothing
   on Reverb; "Strymon delay pedal" returned the exact unit at $415. Brand
   plus the kind of thing is the sweet spot, on every site tested.

Every site here was checked with check_site and tried with a real search
before being listed. eBay is deliberately absent: it is reachable, but only
its commercial listings surface, and the whole value of eBay for a claim is
the private seller and the sold price. A search there returned two 2026
laptops for a 2004 ThinkPad.
"""
import re

# Cost is per site, per row. A named shop is 5 credits against 25 for a
# cross-shop search, so routing to two of them is still cheaper than one
# broad sweep.
CREDITS_PER_SITE = 5

MARKETS = {
    "antique": ["chairish.com", "1stdibs.com"],
    "furniture": ["chairish.com"],
    "music": ["reverb.com"],
    "electronics": ["backmarket.com"],
}

# Which market a row belongs to, by the words in it. First match wins, so the
# narrower kinds are listed first.
ROUTES = (
    ("music", ("guitar", "pedal", "amplifier", "amp", "keyboard", "piano",
               "drum", "synth", "bass", "violin", "cello", "microphone",
               "mixer board", "effects")),
    ("electronics", ("laptop", "computer", "macbook", "iphone", "ipad",
                     "tablet", "phone", "monitor", "camera", "console",
                     "playstation", "xbox", "drive", "ssd", "printer",
                     "scanner", "television", "tv")),
    ("antique", ("antique", "vintage", "victorian", "edwardian", "curved glass",
                 "claw foot", "hand carved", "hand-carved", "heirloom",
                 "estate", "marquetry", "inlaid", "burl",
                 "ball and claw", "tiger oak", "quartersawn", "bow front")),
    ("furniture", ("sofa", "sectional", "couch", "chair", "table", "dresser",
                   "cabinet", "armoire", "secretary", "bookcase", "credenza",
                   "sideboard", "buffet", "desk", "bench", "ottoman",
                   "nightstand", "chest", "hutch", "vitrine")),
)


def market_of(text):
    """Which secondhand market trades in this, or None."""
    lowered = (text or "").lower()
    words = set(re.findall(r"[a-z]+", lowered))
    for name, keys in ROUTES:
        for key in keys:
            if (" " in key and key in lowered) or key in words:
                return name
    return None


def sites_for(row):
    """The sites worth asking about this row, cheapest useful set."""
    blob = " ".join(x for x in (row.get("item") or "", row.get("desc") or "")
                    if x)
    market = market_of(blob)
    # The valuation step has already decided this has no new equivalent, and
    # that decision outranks the word match: a ball-and-claw dining chair read
    # as plain furniture and went looking for "Chair".
    if row.get("secondhand_basis") and market in (None, "furniture"):
        market = "antique"
    return MARKETS.get(market, []), market


def query_for(row, market):
    """Brand plus the kind of thing. Longer than that returns nothing."""
    brand = (row.get("brand") or "").strip()
    noun = _kind_of(row, market)
    parts = [p for p in (brand, noun) if p]
    # Lowercased: "antique china Cabinet curved glass" came back empty where
    # the same words in lower case returned ten cabinets.
    return " ".join(parts).lower() if parts else None


def looser(query):
    """A shorter form to try when a query finds nothing.

    A search on a named shop that finds nothing is not charged, so retrying
    with fewer words costs nothing but a few seconds.
    """
    words = query.split()
    while len(words) > 2:
        words = words[:-1]
        yield " ".join(words)


def _kind_of(row, market):
    """A few words naming what the thing is, with the adjectives dropped."""
    text = (row.get("item") or row.get("desc") or "")
    head = re.split(r"\s+[-\u2013]\s+|[,(;]", text, 1)[0]
    words = head.split()[:4]
    if market == "antique":
        # An antique search needs the period words the dealers use, so the
        # qualifier that made it an antique is kept rather than stripped.
        blob = " ".join(x for x in (row.get("item") or "",
                                    row.get("desc") or "") if x)
        for key in ("curved glass", "ball and claw", "claw foot", "victorian",
                    "tiger oak", "quartersawn", "marquetry", "bow front"):
            if key in blob.lower():
                return ("antique " + " ".join(words) + " " + key).strip()
        return ("antique " + " ".join(words)).strip()
    if market == "electronics" and row.get("model"):
        # Back Market is a catalogue: the model is what finds the unit.
        # Reverb is a marketplace, where brand plus kind worked and the model
        # on its own timed out, so music keeps the looser form.
        return ("%s %s" % (row.get("model"), " ".join(words[:2]))).strip()
    return " ".join(words).strip()


def eligible(row):
    """Rows worth spending secondhand credits on.

    Two kinds: something with no new equivalent at all, and something whose
    brand the retail search could not confirm -- the signature of an item that
    is simply not sold new any more.
    """
    if row.get("secondhand_basis"):
        return True, "no new equivalent exists"
    reason = row.get("reason") or ""
    if "brand could not be confirmed" in reason:
        return True, "not found new under its own brand"
    if "returned nothing" in reason:
        return True, "no retail listing at all"
    return False, None


def plan(rows):
    """What a secondhand run would ask, and what it would cost."""
    jobs = []
    for row in rows:
        ok, why = eligible(row)
        if not ok:
            continue
        sites, market = sites_for(row)
        if not sites:
            continue
        query = query_for(row, market)
        if not query:
            continue
        for site in sites:
            jobs.append({"row": row, "site": site, "query": query,
                         "market": market, "why": why})
    return jobs, len(jobs) * CREDITS_PER_SITE
