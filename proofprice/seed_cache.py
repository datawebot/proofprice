"""Seed the price cache with answers already paid for.

These are real datawebot results read on 2 December 2026. They are stored under
the query the pipeline generates, with query_run recording the exact string that
was searched, so the Sources sheet stays honest about provenance.

    python -m proofprice.seed_cache
"""
from proofprice import pricing

FETCHED_AT = "2026-12-02T20:26:00Z"


def product(title, amount, shop, url=None, other_market=False, shop_country=None):
    return {
        "title": title,
        "price": {"amount": amount, "currency": "USD"},
        "shop": shop,
        "url": url,
        "sponsored": False,
        "other_market": other_market,
        "shop_country": shop_country,
    }


SEED = [
    {
        "query": "aireloom Matress Set (no size)",
        "query_run": "aireloom Matress Set",
        "products": [
            product("Hotel Collection by Aireloom 13\" Streamline Ultra Firm Mattress Set", 6869, "Macy's"),
            product("Hotel Collection by Aireloom Vitagenic CopperTech Silver ll 13.5\" Plush Streamline Mattress Set", 3649, "Macy's"),
            product("Hotel Collection by Aireloom Vitagenic CopperTech Silver ll 13.5\" Ultra Firm Tight Top Mattress Set", 2629, "Macy's"),
            product("Hotel Collection by Aireloom 12.5\" Streamline Firm Mattress", 5059, "Macy's"),
            product("Hotel Collection by Aireloom Vitagenic CopperTech Silver ll 13.5\" Ultra Firm Tight Top Mattress Set", 2649, "Macy's"),
            product("Hotel Collection by Aireloom Vitagenic CopperTech Silver ll 13.5\" Plush Streamline Mattress Set", 3029, "Macy's"),
            product("Hotel Collection by Aireloom Vitagenic CopperTech Silver ll 13.5\" Luxury Firm Streamline Mattress Set", 3129, "Macy's"),
            product("Hotel Collection by Aireloom Vitagenic CopperTech Silver ll 13.5\" Luxury Firm Streamline Mattress Set", 2649, "Macy's"),
            product("Hotel Collection by Aireloom Vitagenic CopperTech Silver ll 12.5\" Firm Tight Top Mattress Set", 1849, "Macy's"),
            product("Hotel Collection by Aireloom Vitagenic CopperTech Silver ll 13.5\" Ultra Firm Tight Top Mattress Set", 2249, "Macy's"),
            product("Hotel Collection by Aireloom Vitagenic CopperTech Silver ll 13.5\" Plush Streamline Mattress Set", 3049, "Macy's"),
            product("Casper Sleep Element Queen Mattress - Medium Feel - Motion Isolation", 451.5, "Amazon"),
            product("COOL GEL Chill Memory Foam 14-Inch Mattress with Pillow, Twin XL", 379.99, "Amazon"),
            product("14\" Foam Mattress Ultra Smooth Top Ice Cover. 3\" Copper Gel Graphite And", 787.31, "Walmart - CaneCorner"),
            product("Copper Memory Foam Mattress 14 Rebrilliant", 1230.01, "Walmart - CaneCorner"),
        ],
    },
    {
        # The earlier run that proved the tier rule: "top of line" placed this
        # row at $9,849 against the claimant's own $9,999.
        "query": "aireloom Matress Set California King",
        "query_run": "Aireloom California King mattress",
        "products": [
            product("Closeout! Hotel Collection by Aireloom Airtech 2 13.5\" Firm Tight Top Mattress", 2337.3, "Macy's"),
            product("Hotel Collection by Aireloom 13\" Streamline Ultra Firm Mattress", 6399, "Macy's"),
            product("Hotel Collection by Aireloom 13\" Streamline Ultra Firm Mattress", 8219, "Macy's"),
            product("Hotel Collection by Aireloom Vitagenic CopperTech Silver ll 13.5\" Ultra Firm Tight Top Mattress Set", 3449, "Macy's"),
            product("Closeout! Hotel Collection by Aireloom Airtech 2 13.75\" Plush Tight Top Mattress Set", 2337.3, "Macy's"),
            product("Hotel Collection by Aireloom Vitagenic CopperTech Silver ll 13.5\" Luxury Firm Streamline Mattress Set", 3949, "Macy's"),
            product("Hotel Collection by Aireloom Vitagenic CopperTech Silver ll 13.5\" Plush Streamline Mattress Set", 3649, "Macy's"),
            product("Hotel Collection by Aireloom Vitagenic HandMade CopperTech Silver ll 13.5\" Plush Luxetop Mattress Set", 4549, "Macy's"),
            product("Hotel Collection by Aireloom 13\" Streamline Plush Mattress", 7299, "Macy's"),
            product("Hotel Collection by Aireloom 12.5\" Streamline Firm Mattress", 6659, "Macy's"),
            product("Hotel Collection by Aireloom Handmade 13\" Firm Luxe Top Mattress", 9299, "Macy's"),
            product("Hotel Collection by Aireloom Anniversary Latex Luxury Firm Mattress", 9849, "Macy's",
                    "https://www.macys.com/shop/product/hotel-collection-by-aireloom-anniversary-latex-luxury-firm-mattress-set-california-king-exclusively-at-macys?ID=19255243"),
            product("Hotel Collection by Aireloom 13\" Streamline Plush Mattress", 8659, "Macy's"),
            product("KOW Luxury California King Size Mattress 14 Inch, Hybrid", 299.99, "Amazon"),
            product("California King Mattress, 12 Inch Cal King Mattress in a Box", 239.99, "Amazon"),
        ],
    },
    {
        "query": "cuisinart Rice cooker 8 cup",
        "query_run": "cuisinart Rice cooker 8 cup",
        "products": [
            product("Cuisinart 8 Cup Rice Cooker", 89.95, "EnergyEarth",
                    "https://www.energyearth.com/product/cuisinart-8-cup-rice-cooker"),
            product("Cuisinart crc400e Rice Cooker", 59.99, "Fante's Kitchen Shop",
                    "https://fantes.com/cuisinart-rice-cooker/"),
            product("CRC-400P1 4 Cup Rice Cooker, Stainless Steel Exterior", 59.95, "Amazon",
                    "https://www.amazon.com/dp/B0001XAG8W"),
            product("16-Cup Rice Cooker, RC516, 8-Cup Uncooked Rice, Steaming Basket", 39.99, "Amazon"),
            product("Uber Appliance Rapid Rice Cooker 6 Cup capacity", 34.99, "Best Buy"),
            product("Zojirushi NP-GBC05 3-Cup Induction Heating System Rice Cooker and", 354.99, "Best Buy"),
            product("Aroma 8-Cup Digital Rice Cooker and Food Steamer", 31.98, "Walmart"),
            product("Cuckoo 10 Cup Pressure Rice Cooker", 279.99, "Walmart - CUCKOO"),
            product("Cuisinart CRC-400C Stainless Steel 7-Cup Rice Cooker", 99.09,
                    "cookstreetcastle.ca", other_market=True, shop_country="CA"),
        ],
    },
    {
        # The refusal case: ten real sofas, not one of them a Taylor King.
        "query": "taylor king Sofa",
        "query_run": "Taylor King upholstered sofa",
        "products": [
            product("West Elm Shelter Sofa Performance", 1899, "west elm"),
            product("Soho Home Audrey Velvet", 6495, "Soho Home"),
            product("Burrow Nomad King Sofa", 1566, "Burrow"),
            product("Serena & Lily Norfolk Slope Arm U-Sectional", 14618, "Serena & Lily"),
            product("Custom Panel Sofa", 4310, "dreamsofa.com"),
            product("Room & Board Modern Cade 114\" Sofa w/ Left-Arm Chaise Fabric", 4000, "Room&Board"),
            product("Maiden Home The Warren Sofa", 4450, "Maiden Home"),
            product("Sloan Custom 2-Seat Sofa Performance", 1981, "Interior Define"),
            product("Trinity Camel Back Sofa Nailhead Accents (Olive Green Performance Velvet)", 913.49, "Amazon"),
            product("Sleeper Sofa Bed 97.6\", Velvet Pull Out Couch, Chesterfield Sofa, Brown", 499.99, "Amazon"),
        ],
    },
    {
        # The unbranded case: real sectionals, a 31x spread, no tier signal.
        "query": "Sectional Upholstered with chaise",
        "query_run": "sectional sofa upholstered with chaise",
        "products": [
            product("Cotton Linen L-Shaped Sofa with Removable Covers", 4512.65, "Povison"),
            product("Ashley Larce Next-Gen Nuvella Performance Fabric Sectional with Chaise", 1999.98, "Ashley"),
            product("Wilder Sectional Right", 2442, "Joybird Furniture"),
            product("Radley Fabric 6-Piece Chaise Sectional with Wedge, Created for Macy's", 2699, "Macy's"),
            product("Lulu and Georgia Westlawn Chaise Sectional Sofa", 7848, "Lulu and Georgia"),
            product("Castlery Hamilton Left-Facing Chaise Sectional Sofa", 2399, "Castlery"),
            product("Yellow L-Shaped Sectional Modern Cotton Linen Sofa with Clean Lines", 4247.2, "Povison"),
            product("Miller Sectional Left", 2638, "Joybird Furniture"),
            product("Couch with Removable Washable Covers", 4247.2, "Povison"),
            product("West Elm Eddy Flip Sectional Poly", 1949, "west elm"),
            product("Ashley Stupendous Sectional Sofa", 3199.99, "Ashley"),
            product("Boneless Couch, Cloud Couch Sofa, Sectional Couches for Living Room", 251.99, "Amazon"),
            product("96.8\" Boneless Couch Cloud Modular Sectional Sofa with L Shaped Chaise", 277.5, "Amazon"),
            product("110.2 inch Cloud Sectional Couch with L-Shape Chaise, Lofka Modern Modular Sofa", 289.99, "Walmart - Lofka"),
            product("Furmax U-Shaped Sectional Sofa with Chaise 4 Seats Chenille Fabric Sofa", 329.99, "Walmart - Furmax"),
        ],
    },
]


def main():
    cache = pricing.load_cache()
    added = 0
    for entry in SEED:
        key = pricing.cache_key(entry["query"])
        if key in cache:
            continue
        cache[key] = {
            "query": entry["query"],
            "query_run": entry["query_run"],
            "site": "any",
            "country": "US",
            "fetched_at": FETCHED_AT,
            "payload": {
                "products": entry["products"],
                "sponsored": [],
                "as_of": FETCHED_AT,
                "status": "done",
            },
        }
        added += 1
        print("seeded %-46s %2d results" % (entry["query"][:46], len(entry["products"])))
    pricing.save_cache(cache)
    print("\n%d entries added, cache now holds %d" % (added, len(cache)))


if __name__ == "__main__":
    main()
