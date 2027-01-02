# ProofPrice

Defensible replacement-cost pricing for home contents insurance claims.

A contents claim arrives as a spreadsheet with the replacement-cost column
empty. Someone has to fill it, and that figure has to survive an adjuster
reading it line by line. ProofPrice reads the claim file, prices what it can
against real listings, and **refuses the rows it cannot price** rather than
inventing a number for them.

The refusal is the point. A priced row carries its comparables, the date they
were read, the discarded listings and the arithmetic. A refused row says why.

## Run it

```powershell
pip install -r requirements.txt
python -m streamlit run proofprice/server.py
```

Opens at http://localhost:8501. Pick **Sample claim → Hyde household
inventory** to see it work without supplying a file.

Prices are served from `proofprice/data/prices.json`, a committed cache, so a
demo never needs the network or a key.

## Hosted version

**https://proofprice.datawebot.dev** runs on Google Cloud Run. Sessions are held
in memory, so the service needs one instance or session affinity.

- The sample claims use the committed cache, `proofprice/data/prices.json`.
  Each listing carries the date it was read (the current cache was fetched on
  2026-12-02 and 2026-12-03), and that date is shown beside every comparable.
- To price your own file, choose **Continue with email** (Datawebot sign-in,
  OAuth with PKCE) or paste a Datawebot key. You pick how many rows to price and
  see the most it can cost first: up to 25 credits a row. The item descriptions
  of those rows are sent to Datawebot as searches; the rest of the file is not.
- Signing in lasts 30 days. `server.py` keeps two HttpOnly cookies in your
  browser: the 24-hour Datawebot key and a refresh token that renews it on the
  next page load. Nothing about the sign-in is stored on the server, and
  **Sign out** clears both cookies. A pasted key lasts for the session only.
- **Save this claim** (results page) stores the priced table in your Datawebot
  account for 90 days: every row, its figures and the listings kept or
  rejected behind each price, gzip-compressed (Datawebot `/v1/app-reports`,
  up to 1.5 MB a claim). Your file itself is never kept. **Your claims** in
  the left panel reopens a saved claim, free, and downloads the evidence pack
  (Excel) or the items as CSV, both rebuilt from the saved table. To fill your
  own Schedule of Loss, add the file again.
- A row with no answer is shown as not priced, never guessed.
- The server logs one line per main step (opened, example opened, sign-in, rows
  priced, claim saved, out of credits), with the utm source and campaign the
  visitor arrived with, with no email, key, file name, item or IP in it.
- You can upload your own claim workbook (`.xls`/`.xlsx`, up to 20 MB). It is
  held in your session only; the readers touch the disk for a moment in a
  private temp directory that is deleted straight after. "Remember this
  layout" is switched off on the hosted demo, since that store is shared.

The image sets `PROOFPRICE_PUBLIC=1`, which turns on that hosted behaviour.
Server settings shared by local and container runs live in
`.streamlit/config.toml`.

Run the same container locally:

```bash
docker build -t proofprice .
docker run --rm -p 8080:8080 -e PORT=8080 proofprice
# http://localhost:8080   health check: http://localhost:8080/_stcore/health
```

## Fetching fresh prices

Only needed to extend the cache. Copy `.env.example` to `.env` and fill in the
key, or set it for the shell:

```powershell
$env:DATAWEBOT_API_KEY = "<key>"
```

The key is read from the environment only. It is never written to a file that
git tracks — `.env` is gitignored, and there is no key anywhere in this tree.

Pricing costs credits. Run without `--yes` first to see the cost:

```powershell
python -m proofprice.fetch_prices proofprice/samples/hyde-household-inventory.xls hyde --limit=64
```

## Layout

| Path | What |
|---|---|
| `proofprice/app.py` | the Streamlit app, four screens |
| `proofprice/readers.py`, `mapping.py` | read any claim workbook, map its columns |
| `proofprice/classify.py`, `brands.py` | sort each row into a pricing lane |
| `proofprice/fetch_prices.py` | the only module that spends credits |
| `proofprice/pricing.py`, `valuation.py`, `secondhand.py` | price band, RCV, depreciation, ACV |
| `proofprice/export.py` | write back to Excel with a Sources sheet |
| `proofprice/data/prices.json` | cached listings, so the demo is offline |
| `Dockerfile`, `.streamlit/config.toml` | the hosted image and the Streamlit server settings |
| `proofprice/samples/` | six real-shaped claim workbooks |
| `docs/` | narration script and the written business case |

`proofprice/README.md` goes into the engine in detail — the four lanes, what
each stage costs, and how a row gets refused.

## Data in this repo

The sample workbooks ship as demo data. Their identity blocks have been
scrubbed: the two Encircle exports carried a name and a claim id, now replaced
with `A. Sample` and `DEMO-0001`; the Hyde inventory arrived already redacted
to `__a`/`__b`; `riverside` is synthetic (`M. Alvarez`, `RR-4417`).

No addresses, phone numbers or policy numbers appear in any of them. The
identity block is not read by the app in any case -- it parses the item rows.
