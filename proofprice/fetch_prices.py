"""Fetch prices for a slice of rows and cache them.

Talks to the datawebot MCP endpoint over HTTP with a dashboard key, so the key
never appears in this conversation or in a command line: it is read from the
DATAWEBOT_API_KEY environment variable.

    setx DATAWEBOT_API_KEY "..."        (new terminal afterwards)
    python -m proofprice.fetch_prices <file.xls> hyde --limit 64

Every answer is written to proofprice/data/prices.json, so the app can run the
demo from cache with no network and no credits.
"""
import concurrent.futures
import json
import os
import sys
import time
import urllib.error
import urllib.request

from proofprice import classify, pricing, readers

ENDPOINT = "https://mcp.datawebot.com/mcp"
CROSS_SHOP = "any"
COUNTRY = "US"
MAX_CREDITS_PER_SEARCH = 25
# A free account may run 5 Jobs at once; one is left for its other work.
THREADS = 4
POLL_SECONDS = 4
POLL_TRIES = 40
BUSY_SECONDS = 5
BUSY_TRIES = 24


class NoKey(RuntimeError):
    pass


class DatawebotError(RuntimeError):
    """A refusal or failure datawebot reported, with its error code."""

    def __init__(self, code, message=""):
        super().__init__("%s: %s" % (code, message))
        self.code = code


ENV_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                        ".env")


def _load_env_file(path=ENV_FILE):
    """Read KEY=value lines from a .env beside the project, if one exists.

    The file is never written by this program and never read aloud: it holds
    a secret, so it is gitignored and its value only ever lands in os.environ
    for the life of the process.
    """
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            name, value = line.split("=", 1)
            name = name.strip()
            value = value.strip().strip('"').strip("'")
            if name and value and name not in os.environ:
                os.environ[name] = value


def _key():
    """The datawebot key, from the environment or from a local .env.

    Never from an argument, never from a file in the package, never printed.
    """
    _load_env_file()
    key = os.environ.get("DATAWEBOT_API_KEY", "").strip()
    if not key:
        raise NoKey(
            'DATAWEBOT_API_KEY is not set. Either set it for this shell:'
            '  $env:DATAWEBOT_API_KEY = "<key>"'
            '   ...or put a line  DATAWEBOT_API_KEY=<key>  in ' + ENV_FILE +
            '  Get a key at https://www.datawebot.com/dashboard -> API keys.'
            '  Never paste it into a chat: that burns it.')
    return key


def _call(tool, arguments, key):
    body = json.dumps({
        "jsonrpc": "2.0", "id": 1, "method": "tools/call",
        "params": {"name": tool, "arguments": arguments},
    }).encode()
    request = urllib.request.Request(ENDPOINT, data=body, headers={
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
        "Authorization": "Bearer " + key,
        "User-Agent": "proofprice/0.1",
    })
    # A 500 from the far end killed a whole run once, three rows in. Server
    # faults and timeouts are worth another go; a 4xx is our own mistake and
    # is not. Failed searches are not charged, so a retry costs nothing.
    last = None
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=90) as response:
                payload = json.load(response)
            break
        except urllib.error.HTTPError as error:
            detail = error.read()[:300].decode(errors="replace")
            last = RuntimeError("HTTP %s from datawebot: %s" % (error.code, detail))
            if error.code == 401:
                raise DatawebotError("unauthorized", "the key was not accepted")
            if error.code < 500:
                raise last
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as error:
            last = RuntimeError("%s talking to datawebot: %s"
                                % (type(error).__name__, error))
            # A search that timed out here may still be running there, and
            # asking again could charge for it twice.
            if tool == "search_products" and "timed out" in str(error).lower():
                raise last
        time.sleep(2 * (attempt + 1))
    else:
        raise last
    if "error" in payload:
        raise RuntimeError("datawebot error: %s" % payload["error"])
    result = payload.get("result") or {}
    content = result.get("structuredContent") or {}
    # A failed tool call still arrives as HTTP 200. Read as an answer it has no
    # products, and a row was cached as "nothing found" when nothing was read.
    if result.get("isError") or content.get("error"):
        error = content.get("error") or {}
        if not isinstance(error, dict):
            error = {"message": str(error)}
        raise DatawebotError(error.get("code") or "failed", error.get("message") or "")
    data = dict(content.get("data") or {})
    data.setdefault("as_of", (content.get("meta") or {}).get("as_of"))
    return data


def _when_free(tool, arguments, key):
    """Wait for a free Job slot instead of failing the row at the limit."""
    for attempt in range(BUSY_TRIES + 1):
        try:
            return _call(tool, arguments, key)
        except DatawebotError as problem:
            if problem.code not in ("job_limit", "wallet_busy") or attempt == BUSY_TRIES:
                raise
        time.sleep(BUSY_SECONDS)


def credits_left(key):
    """Credits on the key's account. Free to ask."""
    return _call("get_account", {}, key).get("credits")


def search(query, key, site=CROSS_SHOP, country=COUNTRY, limit=15):
    """One search, following the working/get_results handshake."""
    data = _when_free("search_products", {
        "query": query, "site": site, "country": country,
        "limit": limit, "max_credits": MAX_CREDITS_PER_SEARCH,
    }, key)

    request_id = data.get("request_id")
    if data.get("status") == "working" and request_id:
        for _ in range(POLL_TRIES):
            time.sleep(POLL_SECONDS)
            data = _call("get_results", {"request_id": request_id}, key)
            if data.get("status") != "working":
                break
        else:
            raise DatawebotError("timeout", "the search took too long")
    return {
        "products": data.get("products") or [],
        "sponsored": data.get("sponsored") or [],
        "as_of": data.get("as_of"),
        "status": data.get("status"),
    }


# ------------------------------------------------------------- the slice --
def categories_in(rows):
    """Every category and sub-category present, with rows and value."""
    found = {}
    for row in rows:
        for key in (row.get("room"), row.get("sub")):
            if not key:
                continue
            entry = found.setdefault(key, {"rows": 0, "value": 0.0, "searchable": 0})
            entry["rows"] += 1
            entry["value"] += row.get("own_total") or 0
            if row.get("lane") in ("A", "B", "C"):
                entry["searchable"] += 1
    return found


def filter_categories(rows, wanted):
    """Keep only the categories the user picked. Matching is case-insensitive
    and matches either the category or the sub-category column.
    """
    if not wanted:
        return rows
    targets = {w.strip().lower() for w in wanted if w.strip()}
    out = []
    for row in rows:
        keys = {(row.get("room") or "").lower(), (row.get("sub") or "").lower()}
        if keys & targets:
            out.append(row)
    return out


def choose_slice(rows, limit=64, categories=None):
    """Pick rows by a rule that can be stated out loud, not by hand.

    Optionally narrowed to chosen categories first; then all lane A, then the
    highest-value lane B, then the highest-value lane C -- so the run covers
    what works, what mostly works and what has to be estimated, and nobody can
    say the sample was cherry-picked.
    """
    rows = filter_categories(rows, categories)
    by_value = lambda r: -(r.get("own_total") or 0)
    lane_a = sorted([r for r in rows if r["lane"] == "A"], key=by_value)
    lane_b = sorted([r for r in rows if r["lane"] == "B"], key=by_value)
    lane_c = sorted([r for r in rows if r["lane"] == "C"], key=by_value)

    # Lane A used to be taken whole, before the limit was applied -- so
    # --limit=1 on a file with six lane A rows fetched six and charged for
    # six. A limit on a tool that spends money has to be a cap, not a hint.
    chosen = lane_a[:limit]
    remaining = max(0, limit - len(chosen))
    take_b = int(remaining * 0.65)
    take_c = remaining - take_b
    chosen = chosen + lane_b[:take_b] + lane_c[:take_c]
    return chosen[:limit]


USAGE = """fill the price cache from a claim file

  python -m proofprice.fetch_prices <file> [profile] [options]

  --list-categories      print the categories in the file and stop
  --categories=A,B       only price rows in these categories
  --limit=N              how many rows to price, highest value first (64)
  --max-credits=N        hard ceiling on the spend; rows are cut to fit
  --secondhand           instead of retail, price the rows that have no new
                         equivalent against the markets that still trade them
                         (Chairish, 1stDibs, Reverb, Back Market) at 5 credits
                         a site
  --yes                  actually spend the credits

Without --yes it only prints what the run would cost."""


def _flag(argv, name, fallback=None):
    for arg in argv:
        if arg == "--" + name or arg.startswith("--%s=" % name):
            return arg.split("=", 1)[1] if "=" in arg else True
    return fallback


def _secondhand_run(chosen, cache, argv, budget=None):
    """Price what is not sold new any more, in the markets that still sell it.

    Runs on rows the retail pass already gave up on, so it is cheap: five
    credits a site, and only for rows that earned it.
    """
    from . import secondhand, valuation

    priced = []
    for row in chosen:
        entry = cache.get(pricing.cache_key(row["query"])) if row.get("query") else None
        out = dict(row)
        if entry:
            result = pricing.price_row(row, entry["payload"])
            out.update(band=result["band"], reason=result.get("reason"))
        seen, marker = valuation.needs_secondhand_basis(row)
        out["secondhand_basis"] = marker if seen else None
        priced.append(out)

    jobs, cost = secondhand.plan(priced)
    if isinstance(budget, int) and cost > budget:
        keep = budget // secondhand.CREDITS_PER_SITE
        print("budget  : %d credits -> %d of %d searches" % (budget, keep, len(jobs)))
        jobs = jobs[:keep]
        cost = len(jobs) * secondhand.CREDITS_PER_SITE

    # An empty answer is not an answer. Caching one means the row is never
    # asked again, and the two that came back empty did so because the query
    # was too specific -- which the retry below now fixes.
    def already(job):
        entry = cache.get(pricing.cache_key(job["query"], site=job["site"]))
        return bool(entry and (entry["payload"].get("products") or []))

    jobs = [j for j in jobs if not already(j)]
    print("secondhand: %d searches -> %d credits (~$%.2f)"
          % (len(jobs), len(jobs) * secondhand.CREDITS_PER_SITE,
             len(jobs) * secondhand.CREDITS_PER_SITE * 0.001))
    for job in jobs:
        print("   %-22s %-16s %r" % (job["row"].get("item", "")[:22],
                                     job["site"], job["query"]))
    if not jobs:
        print("nothing to fetch.")
        return
    if "--yes" not in argv:
        print()
        print("re-run with --yes to spend those credits.")
        return

    key = _key()
    done = 0
    for job in jobs:
        used = job["query"]
        try:
            payload = search(used, key, site=job["site"], limit=10)
            # An empty answer on a named shop costs nothing, so drop a word
            # and ask again rather than give up: "antique chair ball and claw"
            # found nothing where "antique chair" would.
            for shorter in secondhand.looser(job["query"]):
                if payload.get("products"):
                    break
                print("        nothing for %r, trying %r" % (used, shorter))
                used = shorter
                payload = search(used, key, site=job["site"], limit=10)
        except Exception as problem:
            print("   [--] %-16s FAILED: %s" % (job["site"], str(problem)[:60]))
            continue
        job["query"] = used
        if not (payload.get("products") or []):
            print("   [--] %-16s %-34s nothing found anywhere"
                  % (job["site"], used[:34]))
            continue
        cache[pricing.cache_key(job["query"], site=job["site"])] = {
            "query": job["query"], "site": job["site"], "country": COUNTRY,
            "fetched_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "basis": "secondhand",
            "payload": payload,
        }
        done += 1
        pricing.save_cache(cache)
        print("   [%d/%d] %-16s %-34s %d results"
              % (done, len(jobs), job["site"], job["query"][:34],
                 len(payload.get("products") or [])))
    print("saved %d secondhand answers" % done)


def main(argv):
    if len(argv) < 2 or _flag(argv, "help"):
        print(USAGE)
        return
    path = argv[1]
    profile = argv[2] if len(argv) > 2 and not argv[2].startswith("--") else None
    limit = int(_flag(argv, "limit", 64))
    budget = _flag(argv, "max-credits")
    if isinstance(budget, str):
        budget = int(budget)
        if budget < MAX_CREDITS_PER_SEARCH and not _flag(argv, "secondhand"):
            print("ERROR: a cross-shop search costs %d credits, so a budget of "
                  "%d buys nothing." % (MAX_CREDITS_PER_SEARCH, budget))
            return
        if not _flag(argv, "secondhand"):
            limit = min(limit, budget // MAX_CREDITS_PER_SEARCH)
            print("budget  : %d credits -> at most %d rows" % (budget, limit))

    profile, rows = readers.read(path, profile)
    rows = classify.classify_all(rows)

    # Testing one corner of a big file is the normal case: 3,365 rows is not a
    # thing anyone wants to pay to price while they are still looking at it.
    available = categories_in(rows)
    if _flag(argv, "list-categories"):
        print("%-30s %7s %9s %12s" % ("category", "rows", "priceable", "claimed"))
        for name, c in sorted(available.items(), key=lambda kv: -kv[1]["value"]):
            print("%-30s %7d %9d %12s"
                  % (name[:30], c["rows"], c["searchable"],
                     "$" + format(round(c["value"]), ",")))
        print()
        print("%d categories. Pick with --categories=Name,Other Name"
              % len(available))
        return

    wanted = _flag(argv, "categories")
    categories = None
    if isinstance(wanted, str):
        categories = [w.strip() for w in wanted.split(",") if w.strip()]
        known = {k.lower() for k in available}
        unknown = [c for c in categories if c.lower() not in known]
        if unknown:
            print("ERROR: no such category: %s" % ", ".join(unknown))
            print("Run with --list-categories to see them.")
            return
        print("filter  : %s" % ", ".join(categories))

    chosen = choose_slice(rows, limit, categories=categories)

    cache = pricing.load_cache()

    if _flag(argv, "secondhand"):
        return _secondhand_run(chosen, cache, argv, budget)

    todo = [r for r in chosen
            if pricing.cache_key(r["query"]) not in cache and r.get("query")]

    print("slice   : %d rows (lane A %d, B %d, C %d)"
          % (len(chosen),
             sum(1 for r in chosen if r["lane"] == "A"),
             sum(1 for r in chosen if r["lane"] == "B"),
             sum(1 for r in chosen if r["lane"] == "C")))
    print("cached  : %d" % (len(chosen) - len(todo)))
    print("to fetch: %d  -> %d credits (~$%.2f)"
          % (len(todo), len(todo) * MAX_CREDITS_PER_SEARCH,
             len(todo) * MAX_CREDITS_PER_SEARCH * 0.001))

    if not todo:
        print("nothing to fetch.")
        return

    if "--yes" not in argv:
        print()
        print("re-run with --yes to spend those credits.")
        return

    key = _key()
    done = 0

    def work(row):
        return row, search(row["query"], key)

    # Saving only at the end meant a crash threw away every answer already
    # paid for. The cache is written after each one now, and a row that fails
    # is reported and skipped rather than ending the run.
    failed = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=THREADS) as pool:
        futures = {pool.submit(work, row): row for row in todo}
        for future in concurrent.futures.as_completed(futures):
            row = futures[future]
            try:
                row, payload = future.result()
            except Exception as problem:
                failed.append((row, problem))
                print("  [--] %-52s FAILED: %s"
                      % (row["query"][:52], str(problem)[:60]))
                continue
            cache[pricing.cache_key(row["query"])] = {
                "query": row["query"], "site": CROSS_SHOP, "country": COUNTRY,
                "fetched_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "payload": payload,
            }
            done += 1
            pricing.save_cache(cache)
            print("  [%d/%d] %-52s %d results"
                  % (done, len(todo), row["query"][:52], len(payload["products"])))

    print("saved %d answers to %s" % (done, pricing.CACHE_PATH))
    if failed:
        print("%d row%s failed and were not charged; re-run to retry them."
              % (len(failed), "" if len(failed) == 1 else "s"))


if __name__ == "__main__":
    try:
        main(sys.argv)
    except NoKey as error:
        print("ERROR: %s" % error)
        sys.exit(2)
