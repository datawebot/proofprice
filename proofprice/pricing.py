"""Turn raw search results into a defensible price band.

The live test on 2 Dec 2026 showed why this layer exists. A search for a
discontinued TV returned eight results, none of them the model asked for,
spanning five times in price: three bundles with a soundbar or cable, one with
no price, and tiers from entry level to flagship. The raw median was about
$1,000 for a set worth $573.

Every rejection below is mechanical and is written into the output, so a
reviewer or an adjuster can see exactly which listings were dropped and why.
"""
import json
import os
import re
import statistics

from . import brands

BUNDLE_WORDS = re.compile(
    r"\b(with|w/|plus|\+|bundle|combo|kit|set of|package|and)\b.*"
    r"(soundbar|cable|hdmi|stand|mount|bracket|charger|case|cover|adapter|"
    r"warranty|protection|subscription)",
    re.IGNORECASE)

ACCESSORY_WORDS = re.compile(
    r"\b(stand|mount|bracket|cover|case|sleeve|skin|charger|cable|cord|"
    r"adapter|filter|bag|strap|remote|battery|cartridge|refill|replacement "
    r"part|screen protector)\b",
    re.IGNORECASE)

USED_WORDS = re.compile(
    r"\b(used|pre-owned|preowned|renewed|refurbished|open box|for parts|"
    r"as is|damaged)\b", re.IGNORECASE)

# How far below the median a listing has to sit before it is treated as an
# accessory rather than the item: the $22.99 TV stand against a $573 television.
ACCESSORY_PRICE_RATIO = 0.15

CACHE_PATH = os.path.join(os.path.dirname(__file__), "data", "prices.json")


# ---------------------------------------------------------------- cache ----
def load_cache(path=CACHE_PATH):
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def save_cache(cache, path=CACHE_PATH):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(cache, handle, indent=1, ensure_ascii=False)


def cache_key(query, site="any", country="US"):
    return "%s|%s|%s" % (site, country, query.strip().lower())


# --------------------------------------------------------------- filter ----
def _price_of(result):
    price = result.get("price") or {}
    amount = price.get("amount") if isinstance(price, dict) else None
    try:
        return float(amount)
    except (TypeError, ValueError):
        return None


def filter_results(results, brand=None, sponsored=None):
    """Drop what is not the item, and say why.

    Returns (kept, rejected) where each rejected entry carries a reason.
    Order matters: ads and bundles go before the price-ratio test, so a cheap
    accessory does not drag the median down before it is removed.
    """
    kept, rejected = [], []

    for result in list(sponsored or []):
        rejected.append({"result": result, "why": "sponsored listing (ad)"})

    needle = brand.split()[0].lower() if brand else None

    staged = []
    for result in results:
        title = result.get("title") or ""
        price = _price_of(result)

        if result.get("sponsored"):
            rejected.append({"result": result, "why": "sponsored listing (ad)"})
            continue
        if price is None:
            rejected.append({"result": result, "why": "no price returned"})
            continue
        if result.get("other_market"):
            rejected.append({"result": result,
                             "why": "shop outside the claim's country (%s)"
                                    % (result.get("shop_country") or "other")})
            continue
        if BUNDLE_WORDS.search(title):
            rejected.append({"result": result, "why": "bundle, not the item alone"})
            continue
        if USED_WORDS.search(title):
            rejected.append({"result": result, "why": "used or refurbished"})
            continue
        # A brand was asked for, so a listing that is not that brand is not a
        # comparable. Without this the Casper at $451 sets the low end of an
        # Aireloom band, and the Zojirushi at $355 the high end of a Cuisinart.
        if needle and needle not in title.lower():
            rejected.append({"result": result,
                             "why": "different brand (asked for %s)" % brand})
            continue
        staged.append((result, price, title))

    # Accessories: cheap relative to the rest, and named like a part.
    if staged:
        median = statistics.median([p for _, p, _ in staged])
        for result, price, title in staged:
            if price < median * ACCESSORY_PRICE_RATIO and ACCESSORY_WORDS.search(title):
                rejected.append({"result": result,
                                 "why": "accessory at %.0f%% of median price"
                                        % (100 * price / median)})
            else:
                kept.append(result)

    return kept, rejected


def brand_present(results, brand):
    """Rule 1. The guard that would have caught Taylor King.

    A search for "Taylor King upholstered sofa" returned ten real sofas and not
    one of them was a Taylor King. Nothing in the payload said so. Without this
    check the engine would have priced a $10,488 sofa at the $2,991 median, with
    a link and a date attached to make it look verified.
    """
    if not brand:
        return True, None
    needle = brand.split()[0].lower()
    hits = [r for r in results if needle in (r.get("title") or "").lower()]
    if hits:
        return True, "%d of %d results carry %r" % (len(hits), len(results), brand)
    return False, "none of %d results carry %r" % (len(results), brand)


def band(results, tier=0, percentile=None, basis_note=None):
    """Rule 2. Low, mid and high, placed by tier instead of taken blind.

    The claimant wrote "CA King--Aireloom top of line" and priced it at $9,999.
    The thirteen Aireloom results ran $2,337 to $9,849; their median was $6,399,
    which would have under-valued the row by 36%. Reading "top of line" and
    taking the upper end gives $9,849 -- $150 from the claimant's own figure.
    """
    prices = sorted(p for p in (_price_of(r) for r in results) if p)
    if not prices:
        return None

    low, high = prices[0], prices[-1]
    if percentile is not None:
        index = max(0, min(len(prices) - 1,
                           int(round(percentile * (len(prices) - 1)))))
        mid = prices[index]
        basis = basis_note or ("%.0fth percentile of the category"
                               % (100 * percentile))
    elif tier > 0:
        # top of the range, but not a lone outlier: the 90th percentile
        index = max(0, int(round(0.9 * (len(prices) - 1))))
        mid = prices[index]
        basis = "upper end (90th percentile) for a top-tier marker"
    elif tier < 0:
        index = int(round(0.1 * (len(prices) - 1)))
        mid = prices[index]
        basis = "lower end (10th percentile) for an entry-tier marker"
    else:
        mid = statistics.median(prices)
        basis = "median of comparables"

    return {"low": low, "mid": mid, "high": high,
            "n": len(prices), "basis": basis, "prices": prices}


# Confidence, not a gate. We do not decide the claim -- the adjuster does. So
# a thin answer is still an answer, labelled thin, with the reason beside it.
# Refusing outright threw away rows the customer could have checked in a
# minute, and left them with nothing to check.
def _peer_names(results, percentile, span=0.15):
    """The shops sitting around that percentile, named so it can be checked."""
    priced = sorted((r for r in results if _price_of(r)), key=_price_of)
    if not priced:
        return ""
    lo = max(0, int((percentile - span) * (len(priced) - 1)))
    hi = min(len(priced) - 1, int((percentile + span) * (len(priced) - 1)))
    names = []
    for r in priced[lo:hi + 1]:
        shop = (r.get("shop") or "").split(" - ")[0]
        if shop and shop not in names:
            names.append(shop)
    return (" (beside %s)" % ", ".join(names[:3])) if names else ""


MIN_COMPARABLES = 3
STRONG_COMPARABLES = 5

HIGH, MEDIUM, LOW, NONE = "high", "medium", "low", "none"


def price_row(row, payload):
    """Apply every rule to one row and return the priced result or a refusal.

    payload is what the search returned: {"products": [...], "sponsored": [...]}
    """
    results = payload.get("products") or []
    sponsored = payload.get("sponsored") or []

    out = {
        "priced": False, "reason": None, "band": None,
        "kept": [], "rejected": [], "brand_check": None,
    }

    out["confidence"] = NONE

    if not results:
        out["reason"] = "the search returned nothing at all for this item"
        return out

    # The guard runs on the raw results, before anything is filtered, so the
    # refusal reason is the true one.
    ok, note = brand_present(results, row.get("brand"))
    out["brand_check"] = note
    if not ok:
        # The brand could not be confirmed, so this is no longer like-kind.
        # It is still a category of goods with a real market, so the figure
        # stands as an estimate at the lowest confidence, and the reason says
        # exactly what is missing.
        fallback, _ = filter_results(results, None, sponsored)
        pool = fallback or results
        out["rejected"] = [{"result": r, "why": "brand not confirmed (asked for %s)"
                            % row.get("brand")} for r in results]

        # The adjuster's move: the brand is missing from the results, but we
        # know what kind of maker it is, so place it among its peers instead
        # of averaging a custom upholstery house with a flat-pack couch.
        standing = brands.brand_tier(row.get("brand"))
        pct = brands.TIER_PERCENTILE.get(standing)
        note_text = ("%s is a %s maker with no listing of its own, placed at "
                     "the %.0fth percentile of %d real comparables%s"
                     % (row.get("brand"), standing, 100 * pct, len(pool),
                        _peer_names(pool, pct))) if pct else None
        out["band"] = band(pool, 0, percentile=pct, basis_note=note_text)
        out["priced"] = out["band"] is not None
        out["confidence"] = LOW
        out["reason"] = ("brand could not be confirmed: %s. %s"
                         % (note, ("Placed among %s-tier peers rather than at "
                                   "the median of everything" % standing) if pct
                            else "Priced as a category estimate, not like-kind"))
        return out

    kept, rejected = filter_results(results, row.get("brand"), sponsored)
    out["rejected"] = rejected

    if not kept:
        out["reason"] = "every result was an ad, a bundle, used, out of market or an accessory"
        return out

    out["kept"] = kept
    # One surviving listing is not a market. A Breville espresso machine came
    # back with a single kept result at $12.95 -- a descaling kit, not the
    # machine -- and the row would have been priced at that against a claimed
    # $699. With three or more, an accessory sits far enough from the median
    # for the accessory filter to catch it; with one, there is no median.
    out["band"] = band(kept, row.get("tier") or 0)
    out["priced"] = out["band"] is not None
    if not out["priced"]:
        out["reason"] = "no usable prices among the kept results"
        return out

    if len(kept) >= STRONG_COMPARABLES:
        out["confidence"] = HIGH
    elif len(kept) >= MIN_COMPARABLES:
        out["confidence"] = MEDIUM
    else:
        # One surviving listing is not a market: a Breville espresso machine
        # came back with a single kept result at $12.95, a descaling kit. The
        # figure is given, and flagged so nobody leans on it.
        out["confidence"] = LOW
        out["reason"] = ("only %d comparable listing%s survived filtering, so "
                         "this figure is thin"
                         % (len(kept), "" if len(kept) == 1 else "s"))
    return out


# ------------------------------------------------------- secondhand ----
def secondhand_for(row, cache):
    """What the used market says about this row, kept apart from the RCV.

    Returned as its own band with its own sources. It is never folded into
    the replacement-cost figure: a used Strymon at $415 and a new one at $299
    answer different questions, and the policy form settles antiques on the
    used basis anyway.
    """
    from . import secondhand

    sites, market = secondhand.sites_for(row)
    if not sites:
        return None
    found, used_sites = [], []
    for site in sites:
        for query in [secondhand.query_for(row, market)] + list(
                secondhand.looser(secondhand.query_for(row, market) or "")):
            if not query:
                continue
            entry = cache.get(cache_key(query, site=site))
            if entry and (entry["payload"].get("products") or []):
                products = entry["payload"]["products"]
                found.extend(products)
                used_sites.append((site, query, len(products),
                                   entry.get("fetched_at")))
                break
    if not found:
        return None
    priced = sorted(p for p in (_price_of(r) for r in found) if p)
    if not priced:
        return None
    return {
        "low": priced[0], "high": priced[-1],
        "median": statistics.median(priced), "n": len(priced),
        "market": market, "sites": used_sites, "results": found,
    }
