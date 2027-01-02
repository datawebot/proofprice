"""Claims saved to the visitor's own datawebot account.

A saved claim is the priced table, not the file: every row of the selection
with its figures, the listings its price rests on and the ones thrown out, so
the evidence pack and a CSV can be built again at any time. The uploaded
spreadsheet and its header (claimant, policy, address) are never kept.

The table goes to datawebot's shared app reports (api.datawebot.com
/v1/app-reports) with the visitor's own key, compressed. Datawebot keeps it 90
days; the key decides whose account it is, and a key from ProofPrice's sign-in
only sees ProofPrice's claims. Saving and opening cost no credits.
"""
import base64
import csv
import gzip
import io
import json
import os
import re
import tempfile
import urllib.error
import urllib.parse
import urllib.request

from . import export

REPORTS = "https://api.datawebot.com/v1/app-reports"
APP = "proofprice"
# Datawebot takes up to 1.5 MB a ProofPrice claim; stay clear of it.
MAX_BYTES = 1500 * 1024
VERSION = 1

ROW_FIELDS = ("row_no", "sub", "room", "item", "desc", "qty", "age_years", "lane",
              "brand", "model", "band", "rcv_each", "rcv", "dep_fraction", "acv",
              "own_price", "basis", "reason", "confidence", "as_of", "under_valued")
TEXT = 300


class ClaimError(RuntimeError):
    """Said to the visitor as it is."""


def _listing(result):
    price = (result.get("price") or {}).get("amount")
    return {"title": (result.get("title") or "")[:TEXT], "shop": result.get("shop"),
            "url": result.get("url"), "price": {"amount": price}}


def _row(r):
    out = {k: r.get(k) for k in ROW_FIELDS if r.get(k) is not None}
    if out.get("band"):
        out["band"] = {k: out["band"].get(k) for k in ("low", "mid", "high", "n")}
        if r["band"].get("basis"):
            out["band"]["basis"] = r["band"]["basis"][:TEXT]
    out["kept"] = [_listing(x) for x in (r.get("kept") or [])]
    out["rejected"] = [{"result": _listing(e.get("result") or {}), "why": (e.get("why") or "")[:TEXT]}
                       for e in (r.get("rejected") or [])]
    return out


def totals(rows):
    priced = [r for r in rows if r.get("rcv")]
    return {
        "rows": len(rows), "priced": len(priced),
        "refused": sum(1 for r in rows if r.get("lane") == "D"),
        "rcv": round(sum(r.get("rcv") or 0 for r in rows), 2),
        "acv": round(sum(r.get("acv") or 0 for r in rows), 2),
        "claimed": round(sum((r.get("own_price") or 0) * (r.get("qty") or 1) for r in priced), 2),
        "as_of": next((r.get("as_of") for r in rows if r.get("as_of")), None),
    }


def pack(rows, calibration, source_name):
    """The report body for datawebot: the table, gzip-compressed."""
    table = {"version": VERSION, "source": os.path.basename(source_name or "")[:TEXT],
             "calibration": {"note": (calibration or {}).get("note")},
             "rows": [_row(r) for r in rows]}
    data = base64.b64encode(gzip.compress(json.dumps(table, separators=(",", ":")).encode())).decode()
    report = {"version": VERSION, "encoding": "gzip+base64", "data": data}
    if len(json.dumps(report)) > MAX_BYTES:
        raise ClaimError("This claim is too large to save (%s rows). Download the "
                         "evidence pack instead." % format(len(rows), ","))
    return report


def unpack(report):
    """rows, calibration and the source file's name from a saved report."""
    if (report or {}).get("encoding") != "gzip+base64":
        raise ClaimError("This saved claim can't be read by this version of ProofPrice.")
    table = json.loads(gzip.decompress(base64.b64decode(report["data"])))
    return table["rows"], table.get("calibration") or {}, table.get("source") or "claim"


def evidence_pack(rows, calibration, source_name):
    """The same workbook the results page offers, built from the saved table."""
    with tempfile.TemporaryDirectory() as scratch:
        path = os.path.join(scratch, "proofprice-report.xlsx")
        export.write_report(rows, calibration, source_name or "claim", path)
        with open(path, "rb") as handle:
            return handle.read()


def items_csv(rows, calibration=None):
    """The Items sheet as CSV: one row per claim row, in the claim's order."""
    out = io.StringIO()
    writer = csv.writer(out)
    for line in export._sheet_rows(rows, calibration or {}):
        writer.writerow([_cell(v) for v in line])
    return ("\ufeff" + out.getvalue()).encode("utf-8")   # BOM so Excel reads it as UTF-8


def _cell(v):
    """Money to the cent and rates to 3 places, as the Excel sheet shows them."""
    if v is None:
        return ""
    if isinstance(v, float):
        if v.is_integer():
            return int(v)
        return ("%.3f" % v).rstrip("0").rstrip(".") if abs(v) < 1 else "%.2f" % v
    return v


def title_for(name):
    """A default title from the file name, without the extension."""
    stem = re.sub(r"\.(xlsx?|csv)$", "", os.path.basename(name or ""), flags=re.I)
    return (stem.strip() or "Contents claim")[:120]


# ------------------------------------------------------------ datawebot --
def _call(key, path="", method="GET", body=None):
    data = None if body is None else json.dumps(body).encode()
    request = urllib.request.Request(REPORTS + path, data=data, method=method, headers={
        "Authorization": "Bearer " + key, "Content-Type": "application/json",
        "Accept": "application/json", "User-Agent": "proofprice/0.2"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.status, json.load(response)
    except urllib.error.HTTPError as problem:
        try:
            return problem.code, json.load(problem)
        except ValueError:
            return problem.code, {}
    except (urllib.error.URLError, TimeoutError, ValueError):
        return 0, {}


def _fail(status, doing):
    if status == 401:
        raise ClaimError("Your sign-in has ended. Sign in again to %s." % doing)
    if status == 404:
        raise ClaimError("That claim isn't in your account any more.")
    if status == 503:
        raise ClaimError("Saved claims aren't available yet.")
    if status == 413:
        raise ClaimError("This claim is too large to save. Download the evidence pack instead.")
    raise ClaimError("Couldn't reach your saved claims just now. Try again in a minute.")


def save(key, title, rows, calibration, source_name):
    """Saves the table to the key's account. Returns the claim's id."""
    report = pack(rows, calibration, source_name)
    t = totals(rows)
    status, body = _call(key, method="POST", body={
        "app": APP, "title": (title or title_for(source_name))[:200],
        "subtitle": "%s of %s rows priced" % (format(t["priced"], ","), format(t["rows"], ",")),
        "summary": t, "report": report})
    if status != 201:
        _fail(status, "save it")
    return body.get("id")


def list_claims(key, cursor=None):
    params = {"app": APP, "page_size": 20}
    if cursor and re.fullmatch(r"[A-Za-z0-9+/]{1,200}", cursor):
        params["cursor"] = cursor
    status, body = _call(key, "?" + urllib.parse.urlencode(params))
    if status != 200:
        _fail(status, "see your claims")
    return body.get("reports") or [], body.get("next_cursor")


def get_claim(key, claim_id):
    if not re.fullmatch(r"[a-f0-9-]{36}", claim_id or ""):
        raise ClaimError("That claim isn't in your account any more.")
    status, body = _call(key, "/" + claim_id)
    if status != 200:
        _fail(status, "open it")
    rows, calibration, source = unpack(body.get("report"))
    return {"title": body.get("title"), "created_at": body.get("created_at"),
            "expires_at": body.get("expires_at"), "rows": rows,
            "calibration": calibration, "source": source}


def delete_claim(key, claim_id):
    if not re.fullmatch(r"[a-f0-9-]{36}", claim_id or ""):
        return
    status, _ = _call(key, "/%s/delete" % claim_id, method="POST", body={})
    if status not in (200, 404):
        _fail(status, "delete it")
