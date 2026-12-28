"""Price a visitor's own rows on their own datawebot credits.

Answers go into the dict the caller passes (the visitor's session) as each one
arrives, so a run that is stopped keeps everything already paid for. Nothing
is written to the shared cache or to disk.
"""
import concurrent.futures
import time

from proofprice import pricing
from proofprice.fetch_prices import (COUNTRY, CROSS_SHOP, MAX_CREDITS_PER_SEARCH,
                                     THREADS, DatawebotError, search)

# Every later search would be refused for the same reason, so the run stops.
FATAL = ("insufficient_credits", "unauthorized")


def unpriced(rows, cache):
    """Searchable rows with no stored answer, one per distinct search."""
    seen, out = set(), []
    for row in rows:
        if not row.get("query"):
            continue
        key = pricing.cache_key(row["query"])
        if key not in cache and key not in seen:
            seen.add(key)
            out.append(row)
    return out


def cost(rows):
    """The most these rows can cost: a failed search is not charged."""
    return len(rows) * MAX_CREDITS_PER_SEARCH


def price(rows, key, answers, progress=lambda done, total: None):
    """Search every row. Returns (rows that failed, fatal error code or None)."""
    def work(row):
        payload = search(row["query"], key)
        answers[pricing.cache_key(row["query"])] = {
            "query": row["query"], "site": CROSS_SHOP, "country": COUNTRY,
            "fetched_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "payload": payload}

    failed, fatal, done = [], None, 0
    pool = concurrent.futures.ThreadPoolExecutor(max_workers=THREADS)
    try:
        futures = {pool.submit(work, row): row for row in rows}
        for future in concurrent.futures.as_completed(futures):
            if future.cancelled():
                failed.append(futures[future])
                continue
            problem = future.exception()
            if problem:
                failed.append(futures[future])
                if isinstance(problem, DatawebotError) and problem.code in FATAL:
                    fatal = fatal or problem.code
                    for other in futures:
                        other.cancel()
            done += 1
            progress(done, len(rows))
    finally:
        # Also reached when the visitor clicks away mid-run: searches not yet
        # started are dropped, those under way still land in `answers`.
        pool.shutdown(wait=False, cancel_futures=True)
    return failed, fatal
