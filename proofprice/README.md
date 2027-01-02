# ProofPrice

Defensible replacement-cost pricing for home contents insurance claims.
Takes a real claim spreadsheet, fills the empty replacement-cost columns, and
flags the rows it will not price rather than guessing them.

## Run the app

```powershell
python -m streamlit run proofprice/server.py
```

Opens at http://localhost:8501. Pick **Sample claim → Hyde household inventory**
to demo without touching a file dialog.

## The four screens

1. **Upload** — sample or your own file; the layout is detected, or picked.
2. **Choose what to price** — categories, how many rows, and the credit cost
   *before* anything is spent.
3. **Results** — RCV, ACV, the claimant's own total beside ours, then four
   views: row by row, by category, ours against the claimant's figure, and the
   rows that were flagged rather than priced.
4. **Evidence** — per item: a meter showing the real comparable range with our
   placement and the claimant's figure pinned on it, the reasoning, the
   comparables with links and the date they were read, the discarded listings
   and why, the arithmetic.

Hovering a category tile on screen 2 opens its row counts; hovering the moving
rail pauses it. Everything on the tiles and in the charts is read from the file
in front of the app, not written in.

## Filling the price cache

The app reads prices from `proofprice/data/prices.json`, so a demo never
depends on the network. To fetch more:

```powershell
$env:DATAWEBOT_API_KEY = "<key from datawebot.com/dashboard -> API keys>"
python -m proofprice.fetch_prices "proofprice/samples/hyde-household-inventory.xls" hyde --limit=64 --yes
```

Without `--yes` it only prints what the run would cost. 64 rows is 1,600
credits, about $1.60.

Never put the key in a file or paste it into a chat; the script reads it from
the environment only.

## What the engine does

| Stage | Costs credits? |
|---|---|
| 1. Read the workbook, map the columns | no |
| 2. Classify every row into a lane | no |
| 3. Refuse what cannot be priced | no |
| 4. Search, filter, build the price band | **yes, 25/row** |
| 5. RCV, depreciation, ACV, calibration | no |
| 6. Write back to Excel with a Sources sheet | no |

### The four lanes

| Lane | Condition | Treatment |
|---|---|---|
| **A** | brand *and* model | like-kind, highest confidence |
| **B** | brand, no model | like-kind, placed in the band by tier marker |
| **C** | no brand, but a category and quality markers | **calibrated estimate**, never called like-kind |
| **D** | nothing to go on | no price, excluded from every total |

Lane D costs nothing: those rows are refused before any search runs. Software
licences, cables and cartridges, rows counted in another line, composite rows
("service for 12", "assorted"), and items a *Disposition* column marks as
cleaned rather than replaced are all dropped here.

### The three rules that make the numbers hold up

1. **Brand presence.** A search for `Taylor King upholstered sofa` returned ten
   real sofas and not one was a Taylor King. Nothing in the payload said so.
   Without this guard the engine would have priced a $10,488 sofa at the $2,991
   median, with a link and a date attached to make it look verified. If the
   brand asked for appears in no result, the row is refused.
2. **Tier placement.** The claimant wrote *"CA King--Aireloom top of line"* and
   priced it at $9,999. The Aireloom results ran $1,849–$9,299; the median was
   $2,649, which under-values the row by 73%. Reading *top of line* and taking
   the 90th percentile gives $9,299 — 7% from the claimant's own figure.
3. **Composite detection.** `Lenox Interlude China` returned single plates at
   $23–$40 against a claimed $5,588, because the row is a service for twelve.
   Set rows are detected and either multiplied by a composition or refused.

### Household calibration

For lane C there is no brand to match, so the band alone cannot say where in it
the item sits. Instead, the rows that *were* identifiable are measured: where
does the claimant's own figure fall inside each brand's real market range? If
the identifiable items sit high across the board, an unbranded row from the same
household is placed high too — and the basis is written into the output, so an
adjuster can argue with the method rather than call it arbitrary.

### Where a new retail price is the wrong answer

RCV is new-for-old by definition: the policy asks for the cost to replace with a
new item of like kind and quality, and age is handled afterwards by
depreciation. Two exceptions are flagged:

- **Wrong tier** — a new mass-market sectional is not like kind and quality to a
  custom one. Handled by calibration.
- **No new equivalent** — a thirty-year-old china cabinet with curved glass and
  carved feet has no retail counterpart at any price. The row is marked as
  needing a secondhand comparable or a maker's quote.

## Honest limits

- Prices are best-effort snapshots on the date in the Sources sheet, not
  guarantees. datawebot results expire after seven days, so ProofPrice keeps its
  own snapshot.
- Cross-shop search is required, not optional. The same Aireloom row searched on
  amazon.com alone returned no Aireloom at all and a $279.99 median — wrong by
  36x, and nothing in the result signalled the failure.
- eBay is read through shopping listings rather than its own search, so private
  listings for discontinued items may not appear. Useful for identifying old
  items, not for an RCV of a new equivalent.
- replacements.com can be searched but returns no product details, which matters
  for discontinued china and silver.
- The brand list in `brands.py` is explicit and inspectable. It is not complete;
  extend it as new files bring new brands.

## Files

```
proofprice/
  app.py             the four screens (Streamlit)
  readers.py         one row shape from three real layouts
  classify.py        lanes, queries, free refusals
  brands.py          brand gazetteer, tier and composite markers
  pricing.py         result filtering and the price band
  valuation.py       RCV, depreciation, ACV, household calibration
  export.py          Excel report and write-back in place
  fetch_prices.py    fill the cache (needs DATAWEBOT_API_KEY)
  seed_cache.py      answers already paid for
  pipeline.py        end to end from the command line
  samples/           the real claim files used in the demo
  data/prices.json   the price cache
```
