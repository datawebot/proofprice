"""Brand gazetteer and tier markers.

Brand detection by capitalisation alone does not work: it calls "Wood.",
"Executive" and "Organ" brands, and splits "CA King--Aireloom" in the wrong
place. So brands are matched against an explicit list instead. The list is
deliberately inspectable -- an adjuster can be shown exactly what the matcher
knows.

Grown from the descriptions in the sample inventories; extend as new files
bring new brands.
"""
import re


# Multi-word brands must be tried before single words, so keep them here and
# sort by length at match time.
BRANDS = {
    # appliances and kitchen
    "cuisinart", "kitchen aid", "kitchenaid", "breville", "krups", "vitamix",
    "waring", "waring pro", "oster", "hamilton beach", "george foreman",
    "calphalon", "mr coffee", "mr. coffee", "rival", "bella cucina",
    "euro cuisine", "salton", "wusthof", "henckels", "zwilling", "all-clad",
    "le creuset", "zojirushi", "keurig", "nespresso", "instant pot", "ninja",
    "sterno", "farberware", "corelle", "pyrex", "tupperware", "rubbermaid",
    # large appliances
    "ge", "ge profile", "whirlpool", "maytag", "kenmore", "frigidaire",
    "bosch", "lg", "samsung", "haier", "sub-zero", "viking", "thermador",
    "miele", "speed queen", "amana", "electrolux",
    # electronics / computing
    "hp", "hewlett-packard", "ibm", "lenovo", "thinkpad", "think pad", "dell",
    "toshiba", "qosmio", "apple", "sony", "bose", "epson", "canon", "brother",
    "netgear", "linksys", "d-link", "iomega", "simpletech", "seagate",
    "western digital", "palm", "garmin", "tomtom", "plantronics", "targus",
    "logitech", "uniden", "panasonic", "vtech", "motorola", "nokia",
    "microsoft", "adobe", "intuit", "norton", "symantec", "acronis",
    "sennheiser", "jbl", "klipsch", "yamaha", "denon", "onkyo", "pioneer",
    "vizio", "tcl", "hisense", "roku", "sonos", "anker", "belkin",
    # furniture and bedding
    "aireloom", "taylor king", "custom comfort mattress", "relax the back",
    "herman miller", "aeron", "steelcase", "knoll", "ethan allen",
    "la-z-boy", "lazyboy", "ashley", "serta", "sealy", "tempur-pedic",
    "tempurpedic", "stearns & foster", "simmons", "beautyrest", "singer",
    "restoration hardware", "pottery barn", "crate and barrel", "west elm",
    "room & board", "stickley", "baker", "henredon", "drexel",
    # tools
    "craftsman", "dewalt", "makita", "milwaukee", "ryobi", "bosch tools",
    "stanley", "s-k", "snap-on", "husky", "black & decker",
    # tableware, luxury, apparel
    "lenox", "waterford", "mikasa", "noritake", "wedgwood", "royal doulton",
    "denby", "spode", "villeroy & boch", "goldpfeil", "st john", "bill blass",
    "coach", "louis vuitton", "gucci", "burberry", "hermes",
    "nike", "adidas", "new balance", "asics", "brooks", "merrell",
    "sketchers", "skechers", "clarks", "ugg", "birkenstock",
    "columbia", "patagonia", "north face", "the north face", "lands end",
    # misc
    "weber", "traeger", "coleman", "yeti", "igloo", "dyson", "shark",
    "bissell", "hoover", "roomba", "irobot", "honeywell", "holmes",
    "fender", "gibson", "strymon", "boss", "electro-harmonix", "neunaber",
    "gator", "sandler", "staples",
}

# Words that mark where an item sits inside its brand's range. Used to place a
# row high or low in the returned price band instead of taking the median.
TIER_UP = {
    "top of line", "top of the line", "topofline", "flagship", "premium",
    "luxury", "deluxe", "professional", "pro", "elite", "signature",
    "custom", "custom made", "handmade", "hand made", "hand-carved",
    "ornate", "solid brass", "solid wood", "sterling", "anniversary",
    "oversized", "executive", "ball and claw", "curved glass", "beveled",
    "olive ash", "burl", "mahogany", "walnut", "cherry", "teak",
    "20th anniversary", "limited edition", "exclusive",
}

TIER_DOWN = {
    "basic", "economy", "builder grade", "builder-grade", "entry",
    "plastic", "laminate", "particle board", "mdf", "veneer",
    "folding", "stacking", "portable", "travel", "mini", "compact",
    "refurbished", "open box", "closeout",
}

# Rows that are not retail products at all.
SOFTWARE_MARKERS = {
    "software", "ms office", "office std", "office professional", "powerpoint",
    "acrobat", "pagemaker", "photoshop", "quickbooks", "quicken", "norton",
    "antivirus", "paperport", "will maker", "willmaker", "applications",
    "back up", "backup", "entellium", "prophet", "license", "licence",
}

# Cables, chargers, cartridges, pads: priced far below the item they serve and
# never the thing being claimed in their own right.
ACCESSORY_MARKERS = {
    "cable", "cables", "cord", "cords", "charger", "chargers", "adapter",
    "synch cord", "power cord", "extender", "ink cartridge", "toner",
    "cartridge", "mouse pad", "pad(s)", "wall mount", "mount", "bracket",
    "stand", "docking station", "battery", "batteries", "spare",
    "antennae", "antenna", "zip discs", "discs", "headset", "earpiece",
}

# A row that is a set, a bundle or a bag of different things. "1 x set of 12"
# cannot be priced as "1 x one plate".
# Deliberately NOT here: bare "set" and "pair". A mattress set is one product
# (mattress plus foundation), a fondue set is one boxed product, a pair of
# shoes is one item. Treating those as composite threw away the Aireloom row,
# which is the best like-kind match in the whole file.
COMPOSITE_MARKERS = {
    "service for", "[list]", "see attached", "assorted", "various",
    "misc", "miscellaneous", "collection", "lot of", "box of", "case of",
    "complete sets", "patio set", "sets of", "group of",
    # A retailer's basket standing in for everything bought there.
    "shopping cart", "shopping list", "taped series", "quarterly schools",
}

# Rows carrying no value because they were counted elsewhere.
EXCLUDE_MARKERS = {
    "included in", "see attached list", "counted above", "n/a",
}

# A homeowners contents policy excludes motor vehicles. A car that burned in
# the garage is an auto claim, not a Coverage C line, so pricing it inflates a
# claim with something this policy will never pay.
#
# But the first version of this rule refused "Car wax", "Car sponge", "Car
# towels" and a leather motorcycle jacket in the real Hyde file -- about $1,000
# of perfectly good claim value deleted in silence. Car polish is contents; a
# car is not. So the test is the HEAD NOUN of the item, not any word in it.
# Deleting a legitimate row is worse than missing a car, which a human spots at
# a glance, so the rule errs towards leaving rows alone.
VEHICLE_WORDS = {
    "car", "cars", "automobile", "automobiles", "sedan", "coupe", "suv",
    "motorcycle", "motorcycles", "motorbike", "moped", "atv", "snowmobile",
    "motorhome", "rv", "camper", "minivan",
}
VEHICLE_PHRASES = ("motor vehicle", "jet ski", "dirt bike", "golf cart",
                   "pickup truck", "four wheeler")
# Things that merely mention a vehicle, and vehicles the policy still covers:
# not subject to registration and either servicing the residence or assisting
# the handicapped.
VEHICLE_EXCEPTIONS = ("lawn", "mower", "tractor", "wheelchair", "mobility",
                      "hand truck", "toy", "model", "die-cast", "diecast",
                      "remote control")


def _head_noun(text):
    """The word an item is actually about.

    These sheets name things two ways: "Computer, laptop" puts the noun first
    and qualifies after the comma, while "Car wax" puts the noun last. Taking
    the segment before the comma and then its final word handles both.
    """
    segment = re.split(r"[,(]", text, 1)[0]
    words = re.findall(r"[a-z]+", segment.lower())
    return words[-1] if words else ""


def vehicle_marker(item):
    """The word that makes this row a motor vehicle, or None.

    Reads the item only. A description mentioning a car ("leather motorcycle
    jacket", "rugs for Lexus") describes an accessory, and accessories to a
    car are ordinary contents.
    """
    if not item:
        return None
    lowered = item.lower()
    if any(word in lowered for word in VEHICLE_EXCEPTIONS):
        return None
    head = re.split(r"[,(]", lowered, 1)[0].strip()
    for phrase in VEHICLE_PHRASES:
        if phrase in head:
            return phrase
    noun = _head_noun(item)
    return noun if noun in VEHICLE_WORDS else None


# What an adjuster knows and the engine did not: which makers sit at the top
# of their market. A search for "Taylor King Sofa" returned ten real sofas and
# no Taylor King -- Serena & Lily at $14,618 down to an Amazon couch at $500.
# Taking the median of that mixture gives $2,990 against a claimed $10,488,
# because it averages a custom upholstery house with a flat-pack. An adjuster
# would not do that: they would say Taylor King belongs beside Maiden Home and
# Room & Board, and price it there.
#
# This is a judgement, not a fact, so it is written down where it can be read
# and argued with -- same as the depreciation table. Extend it as new brands
# appear; a brand that is not listed is simply placed at the median.
PREMIUM = "premium"
MID = "mid"
BUDGET = "budget"

BRAND_TIER = {
    # upholstery and case goods
    "taylor king": PREMIUM, "maiden home": PREMIUM, "room & board": PREMIUM,
    "serena & lily": PREMIUM, "soho home": PREMIUM, "natuzzi": PREMIUM,
    "lulu and georgia": PREMIUM, "ethan allen": PREMIUM, "stickley": PREMIUM,
    "henredon": PREMIUM, "drexel": PREMIUM, "baker": PREMIUM,
    "restoration hardware": PREMIUM, "design within reach": PREMIUM,
    "west elm": MID, "pottery barn": MID, "crate & barrel": MID,
    "joybird": MID, "castlery": MID, "interior define": MID, "burrow": MID,
    "ashley": MID, "la-z-boy": MID, "thomasville": MID, "povison": MID,
    "ikea": BUDGET, "furmax": BUDGET, "lofka": BUDGET, "zinus": BUDGET,
    "mainstays": BUDGET, "rivet": BUDGET,
    # beds
    "aireloom": PREMIUM, "hastens": PREMIUM, "tempur-pedic": PREMIUM,
    "stearns & foster": PREMIUM, "saatva": MID, "casper": MID, "purple": MID,
    # seating and office
    "herman miller": PREMIUM, "steelcase": PREMIUM, "knoll": PREMIUM,
    # kitchen
    "all-clad": PREMIUM, "le creuset": PREMIUM, "mauviel": PREMIUM,
    "miele": PREMIUM, "sub-zero": PREMIUM, "wolf": PREMIUM, "viking": PREMIUM,
    "thermador": PREMIUM, "breville": MID, "kitchenaid": MID,
    "cuisinart": MID, "vitamix": MID, "zojirushi": MID, "krups": MID,
    "ge": MID, "frigidaire": MID, "whirlpool": MID, "haier": BUDGET,
    "aroma": BUDGET, "hamilton beach": BUDGET,
    # table and decorative
    "lenox": PREMIUM, "waterford": PREMIUM, "baccarat": PREMIUM,
    "christofle": PREMIUM, "wedgwood": PREMIUM,
    # electronics
    "bang & olufsen": PREMIUM, "bose": PREMIUM, "sonos": MID, "sony": MID,
    "samsung": MID, "lg": MID, "dell": MID, "hp": MID, "canon": MID,
    "epson": MID, "apple": PREMIUM, "ibm": MID, "lenovo": MID,
    "tcl": BUDGET, "vizio": BUDGET, "roku": BUDGET, "insignia": BUDGET,
}

# Where in a real range a maker of that standing belongs. Not the extremes:
# the top of a mixed list is usually one outlier, and the bottom is usually a
# different product altogether.
TIER_PERCENTILE = {PREMIUM: 0.75, MID: 0.50, BUDGET: 0.25}


def brand_tier(brand):
    """The standing of a brand, or None when we have no opinion."""
    if not brand:
        return None
    return BRAND_TIER.get(brand.strip().lower())


# Brand names that are also ordinary words. "lg bottle" means a large bottle,
# "organic apple-16oz" is fruit, "A-1 sauce" is not a model number. These only
# count when the source text capitalises them, which real brand mentions do.
AMBIGUOUS = {
    "apple", "lg", "ge", "boss", "brother", "shark", "coach", "gator",
    "staples", "baker", "singer", "rival", "sony", "bose", "palm", "oster",
    "columbia", "north face", "stanley", "kenmore", "viking", "amana",
}

_SORTED_BRANDS = sorted(BRANDS, key=len, reverse=True)


def _normalise(text):
    out = text
    for ch in "-–—/,;.()":
        out = out.replace(ch, " ")
    return " " + " ".join(out.split()) + " "


def find_brand(text):
    """Return the longest brand name found in text, or None.

    Separators are normalised first, so "CA King--Aireloom" and
    "Electric-Cuisinart" both resolve. Ambiguous brands additionally have to
    appear capitalised in the original.
    """
    if not text:
        return None
    lowered = _normalise(text.lower())
    original = _normalise(text)
    for brand in _SORTED_BRANDS:
        if " " + brand + " " not in lowered:
            continue
        if brand in AMBIGUOUS:
            # require the source to have capitalised it
            capitalised = " " + brand.title() + " " in original \
                or " " + brand.upper() + " " in original
            if not capitalised:
                continue
        return brand
    return None


def _has_any(text, markers):
    if not text:
        return None
    haystack = " " + " ".join(text.lower().split()) + " "
    for marker in markers:
        if marker in haystack:
            return marker
    return None


def tier_hint(text):
    """Return (direction, marker) where direction is +1, -1 or 0."""
    up = _has_any(text, TIER_UP)
    if up:
        return 1, up
    down = _has_any(text, TIER_DOWN)
    if down:
        return -1, down
    return 0, None


def is_software(text):
    return _has_any(text, SOFTWARE_MARKERS)


def is_accessory(text):
    return _has_any(text, ACCESSORY_MARKERS)


def is_composite(text):
    return _has_any(text, COMPOSITE_MARKERS)


def is_excluded(text):
    return _has_any(text, EXCLUDE_MARKERS)
