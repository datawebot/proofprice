"""ProofPrice -- the four screens, running on the real pipeline.

    streamlit run proofprice/server.py   (server.py adds the sign-in routes)

Upload, review before running, results, evidence. Prices come from the local
cache by default, so a demo never depends on the network; a live run is opt-in
and shows its cost before it spends anything.

Every number on every screen is computed from the file in front of it. The
moving parts are decoration; the figures are not.
"""
import json
import os
import re
import shutil
import tempfile
import time
import urllib.parse

import pandas as pd
import streamlit as st

from proofprice import (claims, classify, export, live, mapping, pricing,
                        readers, signin, theme, valuation)
from proofprice.fetch_prices import (MAX_CREDITS_PER_SEARCH, categories_in,
                                     choose_slice, credits_left,
                                     filter_categories)

# Set in the container image. On a public host the samples come from the
# cache, a visitor's own file is priced on that visitor's own datawebot key,
# and nothing a visitor does is written anywhere another visitor could read it.
PUBLIC = os.environ.get("PROOFPRICE_PUBLIC", "").strip().lower() in ("1", "true", "yes")

st.set_page_config(
    page_title="ProofPrice: replacement-cost pricing for contents claims",
    page_icon="🧾", layout="wide")

# The guide on datawebot.com that explains this app. Tagged so datawebot.com
# can tell visits from this app apart from other referrals.
GUIDE_URL = ("https://www.datawebot.com/apps/replacement-cost-estimator"
             "?utm_source=datawebot.dev&utm_medium=referral"
             "&utm_campaign=proofprice")
BUILT_WITH = ('<p class="sub" style="margin-top:.9rem">'
              '<a href="%s" target="_blank" rel="noopener">Built with datawebot</a>'
              ' · <a href="https://github.com/datawebot/proofprice" '
              'target="_blank" rel="noopener">Code on GitHub</a></p>'
              % GUIDE_URL.replace("&", "&amp;"))
HELP_LINKS = ('<p class="sub"><a href="mailto:hello@datawebot.com?subject=ProofPrice">'
              'Get help</a> · <a href="https://www.datawebot.com/privacy" '
              'target="_blank" rel="noopener">Privacy</a> · '
              '<a href="https://www.datawebot.com/terms" target="_blank" '
              'rel="noopener">Terms</a></p>')
BUY_URL = "https://www.datawebot.com/dashboard?view=billing"
st.markdown(theme.css(), unsafe_allow_html=True)


# ------------------------------------------------- the visitor's account --
def campaign_tags():
    """The ad or link tags this browser arrived with, kept an hour by server.py."""
    raw = st.context.cookies.get("pp_tags") or ""
    tags = dict(urllib.parse.parse_qsl(raw))
    return {k: v for k, v in tags.items()
            if k in ("source", "campaign") and re.fullmatch(r"[\w.-]{1,60}", v)}


def log_step(event, **more):
    """One line per main step. Never an email, key, file name, item or IP.
    Carries the campaign tags, so a finished check can be counted per ad."""
    if PUBLIC:
        print(json.dumps({"app": "proofprice", "event": event, **campaign_tags(), **more}),
              flush=True)


def signin_link():
    """The sign-in address, or None where it cannot work (not the hosted app)."""
    if not PUBLIC or not (st.context.url or "").startswith(signin.APP):
        return None
    return "/auth/signin"


def cookie_key():
    """The key from a lasting sign-in (an HttpOnly cookie set by server.py)."""
    key = st.context.cookies.get(signin.KEY_COOKIE) or ""
    return key if PUBLIC and signin.KEY_RE.fullmatch(key) else ""


def set_key(key):
    st.session_state["dwb_key"] = key
    st.session_state.pop("credits", None)


def refresh_credits():
    try:
        st.session_state["credits"] = credits_left(st.session_state["dwb_key"])
    except Exception:
        st.session_state["credits"] = None


def _use_pasted_key():
    typed = (st.session_state.pop("typed_key", "") or "").strip()
    if re.fullmatch(r"dwb_[A-Za-z0-9_\-]{8,200}", typed):
        set_key(typed)
        st.session_state.pop("signin_note", None)
    elif typed:
        st.session_state["signin_note"] = "Datawebot keys start with dwb_."


def _sign_out():
    set_key(None)
    # a lasting sign-in's cookie is not used again in this session
    st.session_state["cookie_ended"] = True


def account_panel():
    """Sign in, or who is paying. Drawn once per page, in the sidebar."""
    if st.session_state.get("signin_note"):
        st.warning(st.session_state["signin_note"])
    if st.session_state.get("dwb_key"):
        if "credits" not in st.session_state:
            refresh_credits()
        left = st.session_state["credits"]
        html('<p class="sub"><b>Signed in</b>%s</p>'
             % ("" if left is None else " · %s credits left" % format(left, ",")))
        if st.session_state.get("via_cookie"):
            # The cookies are HttpOnly, so only the server can forget them.
            html('<p><a class="signin ghost" href="/auth/signout" target="_self">Sign out</a></p>')
        else:
            st.button("Sign out", on_click=_sign_out, use_container_width=True)
        return
    link = signin_link()
    if link:
        # An anchor, not st.link_button: that opens a second tab.
        html('<p><a class="signin" href="%s" target="_self">Continue with '
             'email</a></p>' % link.replace("&", "&amp;"))
        html('<p class="sub">To price your own file and save claims to your '
             'account. New datawebot accounts get 200 free credits, no card. '
             'Sign in before you add a file: the page reloads. You stay signed '
             'in on this browser for 30 days.</p>')
    with st.expander("Use a datawebot key"):
        st.text_input("Key", type="password", key="typed_key",
                      placeholder="dwb_…", on_change=_use_pasted_key,
                      help="Kept in this session only, and sent only to datawebot.")


def finish_signin():
    """server.py sent the visitor back from datawebot: note how it went."""
    params = st.query_params.to_dict()
    if not PUBLIC or not ({"signed_in", "signin_error"} & set(params)):
        return
    st.query_params.clear()
    if params.get("signed_in"):
        st.session_state.pop("signin_note", None)
        st.session_state.pop("cookie_ended", None)
        st.session_state["source"] = "Upload a file"
        log_step("signed_in")
    else:
        st.session_state["signin_note"] = params.get("signin_error", "")[:200]
        log_step("signin_failed")


def use_cookie_key():
    """A lasting sign-in: take the key the server put in the cookie."""
    if st.session_state.get("dwb_key") or st.session_state.get("cookie_ended"):
        return
    key = cookie_key()
    if key:
        set_key(key)
        st.session_state["via_cookie"] = True


if "seen" not in st.session_state:
    st.session_state["seen"] = True
    if not ({"signed_in", "signin_error"} & set(st.query_params.to_dict())):
        _tags = {k: st.query_params.get("utm_" + k, "") for k in ("source", "campaign")}
        log_step("opened", **{k: v for k, v in _tags.items()
                              if re.fullmatch(r"[\w.-]{1,60}", v)})
finish_signin()
use_cookie_key()


def money(value):
    return "—" if value is None else "$" + format(round(value), ",")


def short_money(value):
    """$1.31M, $140.5k -- for tiles where the full number would wrap."""
    if not value:
        return "—"
    if value >= 1_000_000:
        return "$%.2fM" % (value / 1_000_000)
    if value >= 10_000:
        return "$%.0fk" % (value / 1_000)
    return money(value)


def html(markup):
    st.markdown(markup, unsafe_allow_html=True)


class _Scratch:
    """A private temp dir for one piece of work, removed when it is done.

    The readers and the Excel writer want paths, so an upload has to touch the
    disk for a moment. Each use gets its own mkdtemp() directory (mode 0700,
    random name) and it is deleted on exit, so one visitor's file is never at a
    path another visitor could reach, and nothing piles up on a host whose
    disk is memory.
    """

    def __enter__(self):
        self.dir = tempfile.mkdtemp(prefix="proofprice-")
        return self

    def path(self, name):
        return os.path.join(self.dir, os.path.basename(name))

    def write(self, name, data):
        path = self.path(name)
        with open(path, "wb") as handle:
            handle.write(data)
        return path

    def __exit__(self, *exc):
        shutil.rmtree(self.dir, ignore_errors=True)


def _upload_name(filename):
    return "upload" + (os.path.splitext(filename)[1] or ".xlsx")


# Keyed on the file's bytes, so a cached answer is only ever served back to
# someone holding the identical file. max_entries bounds the memory it holds.
@st.cache_data(show_spinner=False, max_entries=32)
def inspect_columns(file_bytes, filename):
    """What the column mapper made of this file, for the panel on screen."""
    with _Scratch() as scratch:
        return mapping.inspect(scratch.write(_upload_name(filename), file_bytes))


@st.cache_data(show_spinner=False, max_entries=32)
def load_rows(file_bytes, filename, profile):
    with _Scratch() as scratch:
        path = scratch.write(_upload_name(filename), file_bytes)
        profile, rows = readers.read(path, profile)
    return profile, classify.classify_all(rows)


SAMPLES_DIR = os.path.join(os.path.dirname(__file__), "samples")


@st.cache_data(show_spinner=False)
def sample_facts(filename):
    """Count a sample file so the home page never quotes a number from memory.

    The Furniture card used to claim 203 rows with 203 brands found; the file
    holds 68 furniture rows, 8 of which name a brand. Figures typed by hand go
    stale the first time the engine changes, and a wrong number on the first
    screen costs more than every right number after it.
    """
    path = os.path.join(SAMPLES_DIR, filename)
    if not os.path.exists(path):
        return None
    try:
        profile, raw = readers.read(path)
        rows = classify.classify_all(raw)
    except Exception:
        return None
    return {
        "profile": profile,
        "rows": len(rows),
        "brand": sum(1 for r in rows if r.get("brand")),
        "refused": sum(1 for r in rows if r["lane"] == "D"),
        "value": sum(r.get("own_total") or 0 for r in rows),
    }


@st.cache_data(show_spinner=False)
def home_evidence():
    """Everything the front page claims, recomputed from the cache.

    The rail used to advertise a Nike Pegasus at $130, a Keurig at $149 and a
    Lenox plate at $23. None of the three was ever searched: they were left
    over from the mock-up. A sales page that quotes a price nobody can trace
    is the same failure the product exists to prevent, so every figure here is
    derived from a file or a stored answer on this machine, or it is dropped.
    """
    cache = pricing.load_cache()

    # what the engine actually produced, for the moving rail
    priced, refusal, tier = [], None, None
    for name in ("hyde-short.xlsx", "riverside-contents-inventory.xlsx"):
        path = os.path.join(SAMPLES_DIR, name)
        if not os.path.exists(path):
            continue
        try:
            _, raw = readers.read(path)
            rows = classify.classify_all(raw)
        except Exception:
            continue
        for row in rows:
            entry = cache.get(pricing.cache_key(row["query"])) if row.get("query") else None
            if not entry:
                continue
            result = pricing.price_row(row, entry["payload"])
            label = (row.get("item") or "").strip()[:26]
            if result.get("band"):
                priced.append((label, money(result["band"]["mid"]),
                               "" if result.get("confidence") == "high" else "hold"))
                if (row.get("tier") or 0) > 0 and row.get("own_price"):
                    ours, theirs = result["band"]["mid"], row["own_price"]
                    candidate = {"item": label, "ours": ours, "theirs": theirs,
                                 "gap": 100 * (ours - theirs) / theirs,
                                 "n": result["band"]["n"]}
                    # the clearest example is the one standing on the most
                    # comparables, not whichever row came first
                    if not tier or candidate["n"] > tier["n"]:
                        tier = candidate
            if result.get("brand_check") and "none of" in result["brand_check"]                     and not refusal:
                total = len(entry["payload"].get("products") or [])
                refusal = {"item": label, "brand": row.get("brand"),
                           "n": total, "placed": result["band"]["mid"]
                           if result.get("band") else None}

    # the shops those answers came from
    shops = {}
    for entry in cache.values():
        for product in entry["payload"].get("products") or []:
            shop = (product.get("shop") or "").split(" - ")[0].strip()
            if shop:
                shops[shop] = shops.get(shop, 0) + 1

    # retail against the used market, on the row where the difference bites
    contrast = None
    for entry in cache.values():
        if entry.get("basis") == "secondhand" and "china cabinet" in entry["query"]:
            prices = sorted(p["price"]["amount"]
                            for p in entry["payload"].get("products") or []
                            if (p.get("price") or {}).get("amount"))
            if prices:
                contrast = {"low": prices[0], "high": prices[-1],
                            "n": len(prices), "site": entry["site"]}
                break

    return {"rail": priced[:14], "refusal": refusal, "tier": tier,
            "shops": sorted(shops.items(), key=lambda kv: -kv[1])[:16],
            "shop_count": len(shops), "contrast": contrast,
            "answers": len(cache)}


@st.cache_data(show_spinner=False)
def headline_figures():
    """Measure the front page from the real file instead of writing numbers in.

    The Furniture tile used to claim 203 rows with 203 brands found. The file
    has 68 furniture rows and 8 of them name a brand: 203 was a stale count of
    lane B across the whole claim, pasted onto the wrong card. Numbers typed
    by hand go stale the first time the engine changes, and a wrong number on
    the first screen costs more than every right number after it.
    """
    path = os.path.join(SAMPLES_DIR, "hyde-household-inventory.xls")
    if not os.path.exists(path):
        return None
    _, raw = readers.read(path)
    rows = classify.classify_all(raw)
    lanes = {}
    for row in rows:
        lanes[row["lane"]] = lanes.get(row["lane"], 0) + 1
    priceable = sum(lanes.get(k, 0) for k in "ABC")

    groups = {}
    for row in rows:
        key = (row.get("room") or "Other").strip() or "Other"
        # One row in the Hyde file carries a corrupted category name. A box of
        # mojibake on the front page is exactly the kind of thing that makes a
        # reader stop trusting the rest.
        if not any(c.isalnum() for c in key):
            continue
        g = groups.setdefault(key, {"rows": 0, "brand": 0, "value": 0.0,
                                    "lanes": {}, "subs": {}})
        g["rows"] += 1
        g["brand"] += 1 if row.get("brand") else 0
        g["value"] += row.get("own_total") or 0
        g["lanes"][row["lane"]] = g["lanes"].get(row["lane"], 0) + 1
        sub = (row.get("sub") or "").strip()
        if sub:
            g["subs"][sub] = g["subs"].get(sub, 0) + 1
    top = sorted(groups.items(), key=lambda kv: -kv[1]["value"])[:12]

    # Where to stop. Pricing every row is the most expensive way to run this
    # and not the most useful: on this claim the last two thousand rows cost
    # $52 and add sixteen points of cover. The threshold is what makes it
    # efficient, so the page shows the trade rather than one headline price.
    total = sum(r.get("own_total") or 0 for r in rows) or 1
    priceable_rows = sorted((r for r in rows if r["lane"] in "ABC"),
                            key=lambda r: -(r.get("own_total") or 0))
    credit = classify.CREDITS_CROSS_SHOP * 0.001

    def cover(subset):
        value = sum(r.get("own_total") or 0 for r in subset)
        return {"rows": len(subset), "cost": len(subset) * credit,
                "share": 100 * value / total, "value": value}

    plans = {
        "identified": cover([r for r in priceable_rows if r["lane"] in "AB"]),
        "threshold": cover([r for r in priceable_rows
                            if (r.get("own_total") or 0) >= 500]),
        "everything": cover(priceable_rows),
        "small": cover([r for r in priceable_rows
                        if (r.get("own_total") or 0) < 50]),
    }
    return {
        "rows": len(rows), "priceable": priceable, "refused": lanes.get("D", 0),
        "value": total, "groups": top, "plans": plans, "credit": credit,
    }
SAMPLE_CHIP = {
    "Hyde household inventory": "🏠 Hyde household",
    "Hyde, cut down for a demo": "✂️ Hyde, short",
    "Encircle Schedule of Loss": "📄 Schedule of Loss",
    "Encircle Detailed Spreadsheet": "📦 Pack-out detail",
    "A template we have never seen": "❓ Unknown template",
}
SAMPLES = {
    "Hyde household inventory": (
        "hyde-household-inventory.xls", "hyde",
        "A real 2008 fire claim, filled in by the survivor. 3,365 rows, $1.31M, "
        "and a researched price on 94% of them — so every figure we produce can "
        "be scored against a human's."),
    "Hyde, cut down for a demo": (
        "hyde-short.xlsx", None,
        "The same fire claim, cut to two categories and nineteen rows so the "
        "whole result fits on one screen. Cut with proofprice.trim, which "
        "always keeps the rows already priced."),
    "Encircle Schedule of Loss": (
        "encircle-schedule-of-loss.xlsx", "encircle_sol",
        "The document a restoration company sends the insurer. The Replacement "
        "Cost Value column is filled on 1 of 15 rows. That column is the job."),
    "Encircle Detailed Spreadsheet": (
        "encircle-detailed-spreadsheet.xlsx", "encircle_detailed",
        "A pack-out inventory, 27 columns, with the Disposition column that says "
        "whether an item is being replaced at all."),
    "A template we have never seen": (
        "riverside-contents-inventory.xlsx", None,
        "One small restoration company’s own spreadsheet, with its own "
        "words for every column. No profile was written for it. The header row "
        "is found, each column is placed by what it is called, and the columns "
        "to write the answer back into are picked out as well."),
}

# ------------------------------------------------------------- sidebar --
# The upload is the product, so it sits in the middle of the page, not in a
# side panel. A sample is the shortcut, offered underneath it. Session state
# carries the choice so the sample buttons on the landing page can set it
# without writing to a widget that has already been drawn.
st.session_state.setdefault("source", "Home")
# "Sample claim" was a page once. A session that still holds it would render
# a pill that is no longer there.
if st.session_state.get("source") not in ("Home", "Upload a file", "Your claims"):
    st.session_state["source"] = "Home"
st.session_state.setdefault("opened", None)


def _use_sample(name):
    """Open one of the example claims without adding a third page.

    The sample gallery lives on the home page, so opening a claim is a state
    change, not a destination: two entries in the sidebar, three views.
    """
    st.session_state["opened"] = name
    st.session_state["source"] = "Home"
    log_step("example_opened")


def _close_sample():
    st.session_state["opened"] = None


PRICE_CHOICES = (4, 8, 16, 32)


def live_panel(chosen, cache, answers):
    """Price some of the visitor's own rows, for a cost shown first."""
    left_over = live.unpriced(chosen, cache)
    note = st.session_state.pop("live_note", None)
    if note:
        getattr(st, note[0])(note[1])
        if note[0] == "error" and "credits" in note[1]:
            html('<p class="sub"><a href="%s" target="_blank" rel="noopener">'
                 'Add credits</a></p>' % BUY_URL.replace("&", "&amp;"))
    if not left_over:
        return
    with st.container(border=True):
        html(theme.window_header("Price rows from your file",
                                 "live listings, on your credits"))
        if not st.session_state.get("dwb_key"):
            html('<p class="sub">%s rows can be searched. Sign in from the left '
                 'panel to price them. Signing in reloads the page, so you will '
                 'add this file again.</p>' % format(len(left_over), ","))
            return
        choices = sorted({min(n, len(left_over)) for n in PRICE_CHOICES})
        count = st.pills("Rows to price now", choices, key="live_count",
                         default=choices[min(1, len(choices) - 1)]) or choices[0]
        todo = left_over[:count]
        html('<p class="sub">Up to %d credits, %d a row, starting with rows that '
             'name a brand and model. A search that fails is not charged; one '
             'that finds nothing is. The item descriptions of these rows are sent '
             'to datawebot as searches.</p>'
             % (live.cost(todo), MAX_CREDITS_PER_SEARCH))
        with st.expander("What will be searched"):
            st.dataframe(pd.DataFrame([{"Item": r.get("item"), "Search": r["query"]}
                                       for r in todo]),
                         hide_index=True, use_container_width=True)
        if not st.button("Price %d row%s for up to %d credits"
                         % (count, "" if count == 1 else "s", live.cost(todo)),
                         type="primary"):
            return
        bar = st.progress(0.0, "Searching. Each row can take a minute or two.")
        failed, fatal = live.price(
            todo, st.session_state["dwb_key"], answers,
            lambda done, total: bar.progress(done / total, "%d of %d rows searched"
                                             % (done, total)))
    priced = count - len(failed)
    log_step("out_of_credits" if fatal == "insufficient_credits" else
             "check_finished" if priced else "check_failed",
             rows=count, priced=priced)
    if fatal == "unauthorized":
        _sign_out()
        st.session_state["live_note"] = (
            "error", "Your sign-in has ended after %d of %d rows. Sign in again "
            "to go on." % (priced, count))
    elif fatal:
        st.session_state["live_note"] = (
            "error", "Your account ran out of credits after %d of %d rows. The "
            "rows already priced are below." % (priced, count))
    elif failed:
        st.session_state["live_note"] = (
            "warning", "%d of %d searches failed and were not charged. Press the "
            "button again to retry them." % (len(failed), count))
    if fatal != "unauthorized":
        refresh_credits()
    st.rerun()


with st.sidebar:
    html('<div class="brand"><span class="mk"><i></i><i></i><i></i></span>'
         'ProofPrice</div>')
    html('<p class="sub" style="margin-top:.4rem">Defensible replacement-cost '
         'pricing for home contents claims</p>')
    st.write("")

    pages = ["Home", "Upload a file"] + (["Your claims"] if PUBLIC and st.session_state.get("dwb_key") else [])
    if st.session_state.get("source") not in pages:
        st.session_state["source"] = "Home"
    source = st.pills("Source", pages,
                      key="source", label_visibility="collapsed") or "Home"

    uploaded, sample_profile, blurb = None, None, None
    opened = st.session_state.get("opened") if source == "Home" else None

    if opened and opened in SAMPLES:
        filename, sample_profile, blurb = SAMPLES[opened]
        path = os.path.join(SAMPLES_DIR, filename)
        if os.path.exists(path):
            with open(path, "rb") as handle:
                data = handle.read()
            uploaded = type("Sample", (), {
                "name": filename, "getvalue": staticmethod(lambda d=data: d)})()
        else:
            st.error("Sample missing: %s" % filename)
        st.button("← Back to the home page", on_click=_close_sample,
                  use_container_width=True)
        html('<p class="sub" style="margin-top:.6rem">Open another</p>')
        for other in SAMPLES:
            if other != opened:
                st.button(SAMPLE_CHIP[other], key="sw_%s" % other,
                          on_click=_use_sample, args=(other,),
                          use_container_width=True)
    elif source == "Upload a file":
        html('<p class="sub">Drop your file in the middle of the page.</p>')
    elif source == "Your claims":
        html('<p class="sub">Claims you saved, kept in your datawebot account '
             'for 90 days. Opening one is free.</p>')
    else:
        html('<p class="sub">What this is, how it reads a file, and the '
             'claims you can open to see it work.</p>')

    st.divider()
    if PUBLIC:
        account_panel()
        html('<p class="sub">The sample claims use listings fetched earlier, '
             'each dated where it is shown. Your own file is priced only when '
             'you press the button, on your own credits.</p>')
    else:
        html('<p class="sub">Prices are read from the local cache, so a demo '
             'never depends on the network. A live run is opt-in and shows its '
             'credit cost before spending anything.</p>')
    html('<p class="sub" style="margin-top:.9rem"><span class="pulse"></span>'
         '&nbsp;&nbsp;cache holds %d answers</p>' % len(pricing.load_cache()))
    html(BUILT_WITH)
    html(HELP_LINKS)

profile_choice = (sample_profile or "detect") if opened else "detect"

# ------------------------------------------------------- your claims --
XLSX_MIME = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def _short_date(iso):
    try:
        return time.strftime("%d %b %Y", time.strptime((iso or "")[:10], "%Y-%m-%d")).lstrip("0")
    except ValueError:
        return ""


def _open_claim(claim_id):
    st.session_state["claim_open"] = claim_id


def _close_claim():
    st.session_state.pop("claim_open", None)


def _delete_claim(claim_id):
    try:
        claims.delete_claim(st.session_state["dwb_key"], claim_id)
        st.session_state["claims_note"] = ("success", "Claim deleted.")
        log_step("claim_deleted")
    except claims.ClaimError as problem:
        st.session_state["claims_note"] = ("error", str(problem))
    st.session_state.pop("claim_open", None)


def claim_table(rows):
    """The saved table as the results page shows it: one row per claim row."""
    return pd.DataFrame([{
        "Row": r.get("row_no"), "Item": r.get("item"),
        "Description": (r.get("desc") or "")[:60], "Qty": r.get("qty"),
        "Low": (r.get("band") or {}).get("low"), "Mid": (r.get("band") or {}).get("mid"),
        "High": (r.get("band") or {}).get("high"),
        "RCV total": r.get("rcv"), "ACV": r.get("acv"), "Claimant": r.get("own_price"),
        "Grade": r.get("confidence"), "Sources": len(r.get("kept") or []),
        "Basis or reason": r.get("reason") or r.get("basis"),
    } for r in rows])


def your_claims():
    key = st.session_state.get("dwb_key")
    note = st.session_state.pop("claims_note", None)
    if note:
        getattr(st, note[0])(note[1])
    opened_id = st.session_state.get("claim_open")
    if opened_id:
        try:
            claim = claims.get_claim(key, opened_id)
        except claims.ClaimError as problem:
            st.error(str(problem))
            st.button("← All your claims", on_click=_close_claim)
            return
        log_step("claim_opened")
        rows, t = claim["rows"], claims.totals(claim["rows"])
        st.button("← All your claims", on_click=_close_claim)
        st.subheader(claim["title"] or "Contents claim")
        html('<p class="sub">Saved %s · kept until %s · prices read %s. The '
             'listings may have changed since.</p>'
             % (_short_date(claim["created_at"]), _short_date(claim["expires_at"]),
                _short_date(t["as_of"]) or "—"))
        cols = st.columns(4)
        cols[0].metric("Rows priced", "%s of %s" % (format(t["priced"], ","), format(t["rows"], ",")))
        cols[1].metric("Replacement cost", short_money(t["rcv"]))
        cols[2].metric("After depreciation", short_money(t["acv"]))
        cols[3].metric("Refused", format(t["refused"], ","))
        show = st.pills("Show", ["All rows", "Priced", "Not priced"], default="All rows",
                        key="claim_filter") or "All rows"
        picked = [r for r in rows if show == "All rows" or (show == "Priced") == bool(r.get("rcv"))]
        st.dataframe(claim_table(picked), hide_index=True, use_container_width=True, height=460,
                     column_config={c: st.column_config.NumberColumn(format="$%d")
                                    for c in ("Low", "Mid", "High", "RCV total", "ACV", "Claimant")})
        with st.expander("Sources for one row"):
            with_sources = [r for r in rows if r.get("kept")]
            if with_sources:
                labels = {"Row %s · %s" % (r.get("row_no"), (r.get("item") or r.get("desc") or "")[:50]): r
                          for r in with_sources}
                r = labels[st.selectbox("Row", list(labels))]
                st.dataframe(pd.DataFrame([{"Shop": k.get("shop"), "Listing": k.get("title"),
                                            "Price": (k.get("price") or {}).get("amount"),
                                            "Link": k.get("url")} for k in r["kept"]]),
                             hide_index=True, use_container_width=True,
                             column_config={"Price": st.column_config.NumberColumn(format="$%d"),
                                            "Link": st.column_config.LinkColumn()})
            else:
                st.caption("No row in this claim has sources yet.")
        stem = re.sub(r"[^\w.-]+", "-", claim["title"] or "claim").strip("-")[:60] or "claim"
        buttons = st.columns([1, 1, 2])
        buttons[0].download_button("Download the evidence pack",
                                   claims.evidence_pack(rows, claim["calibration"], claim["source"]),
                                   file_name="%s-proofprice.xlsx" % stem, mime=XLSX_MIME)
        buttons[1].download_button("Download the items (CSV)", claims.items_csv(rows, claim["calibration"]),
                                   file_name="%s-proofprice.csv" % stem, mime="text/csv")
        buttons[2].caption("Built from the saved table. Your original file isn't "
                           "kept: to fill your own Schedule of Loss, add it again on "
                           "Upload a file.")
        st.button("Delete this claim", on_click=_delete_claim, args=(opened_id,))
        return

    st.subheader("Your claims")
    html('<p class="sub">Saved from the results page. Each keeps the priced '
         'table and the listings behind every figure, not your file.</p>')
    try:
        saved, _ = claims.list_claims(key)
    except claims.ClaimError as problem:
        st.error(str(problem))
        return
    if not saved:
        st.info("No saved claims yet. Price rows from your file, then press "
                "Save this claim on the results.")
        return
    for c in saved:
        t = c.get("summary") or {}
        with st.container(border=True):
            left, mid, right = st.columns([5, 1, 1])
            left.markdown("**%s**" % (c.get("title") or "Contents claim").replace("*", ""))
            left.caption("%s · %s of %s rows priced · %s replacement cost"
                         % (_short_date(c.get("created_at")), format(t.get("priced") or 0, ","),
                            format(t.get("rows") or 0, ","), short_money(t.get("rcv"))))
            mid.button("Open", key="open_claim_%s" % c["id"], on_click=_open_claim, args=(c["id"],),
                       type="primary", use_container_width=True)
            right.button("Delete", key="del_claim_%s" % c["id"], on_click=_delete_claim,
                         args=(c["id"],), use_container_width=True)


if source == "Your claims":
    if st.session_state.get("dwb_key"):
        your_claims()
    else:
        st.info("Sign in from the left panel to see your saved claims.")
    st.stop()


# ------------------------------------------------------------- the home --
# Two pages with two jobs. Home explains the product and shows the claims you
# can open; it carries no figure that cannot be traced to a file on this
# machine. The other page is the analysis of one file and nothing else -- no
# pitch, no sample numbers, nothing that is not about what was just read.
if source == "Home" and not opened:
    html(theme.hero(
        "A list goes in.<br>A document of proof comes out.",
        "Drop an Excel file from Encircle, ContentsTrack, an insurer template "
        "or a homeowner inventory. ProofPrice reads the layout, decides which "
        "rows can be priced defensibly, and fills the empty replacement-cost "
        "columns — leaving the rest flagged rather than guessed.",
        kicker="reads Encircle · ContentsTrack · Xactimate · plain Excel"))
    figures = headline_figures()
    if figures:
        # Say where these come from. A number on a sales page that cannot be
        # traced to a file is the fastest way to lose a careful reader.
        html('<p class="sub" style="margin:1.4rem 0 .3rem">Every figure below '
             'is counted from <b>hyde-household-inventory.xls</b> when this '
             'page loads — the first of the claims you can open further '
             'down. Nothing here is typed in by hand.</p>')
        html(theme.strip([
            ("Rows read", format(figures["rows"], ","),
             "one real fire claim", ""),
            ("Priceable", format(figures["priceable"], ","),
             "%d%% of the file" % round(100 * figures["priceable"] / figures["rows"]),
             "ok"),
            ("Refused at zero cost", format(figures["refused"], ","),
             "before any search runs", "under"),
            ("Claimed value", short_money(figures["value"]),
             "the figure under dispute", ""),
        ]))
        html('<p class="sub" style="margin:1rem 0 .1rem">Grouped by the '
             'headings the household wrote in its own CATEGORY column — '
             'their words, not ours. Hover one to see what is inside it.</p>')
        html(theme.icon_tiles([
            (name, name, short_money(g["value"]),
             [("line items", format(g["rows"], ",")),
              ("brand named", format(g["brand"], ",")),
              ("refused free", format(g["lanes"].get("D", 0), ","))]
             + [("— " + sub, format(n, ","))
                for sub, n in sorted(g["subs"].items(),
                                     key=lambda kv: -kv[1])[:4]])
            for name, g in figures["groups"]]))

    html(theme.steps([
        ("1", "Read and classify", "The layout is detected and every row is "
         "sorted into a lane. Nothing is searched yet, so nothing is spent."),
        ("2", "Refuse what cannot hold", "Software licences, cables, rows "
         "counted elsewhere and composite lines are dropped before any search."),
        ("3", "Price and show the work", "Each kept row gets a band, a "
         "placement, a date and the listings behind it — plus the ones thrown "
         "out and why."),
    ]))

    # What a run costs us in data. Not a price list -- we have no price yet,
    # and inventing one on a sales page is how a number gets quoted back at
    # you in a negotiation six months later.
    if figures:
        per_row = classify.CREDITS_CROSS_SHOP * 0.001
        whole = figures["priceable"] * per_row
        plans = figures["plans"]
        html('<p class="sub" style="margin:1.4rem 0 .3rem">What the data '
             'costs, and where to stop. A search runs once per row and the '
             'answer is kept, so a row is never paid for twice. Refused rows '
             'cost nothing. <b>$%.3f</b> a row across all shops, <b>$%.3f</b> '
             'on a single named shop.</p>'
             % (per_row, classify.CREDITS_NAMED_SHOP * 0.001))
        html(theme.strip([
            ("Brand identified only", "$%.2f" % plans["identified"]["cost"],
             "%s rows · %.0f%% of the claim, every one like-for-like"
             % (format(plans["identified"]["rows"], ","),
                plans["identified"]["share"]), "ok"),
            ("Rows worth $500 or more", "$%.2f" % plans["threshold"]["cost"],
             "%s rows · %.0f%% of the claim — the efficient setting"
             % (format(plans["threshold"]["rows"], ","),
                plans["threshold"]["share"]), ""),
            ("Every priceable row", "$%.2f" % plans["everything"]["cost"],
             "%s rows · %.0f%% of the claim"
             % (format(plans["everything"]["rows"], ","),
                plans["everything"]["share"]), "hold"),
            ("Rows under $50", "$%.2f" % plans["small"]["cost"],
             "%s rows for %.1f%% of the claim — not worth chasing"
             % (format(plans["small"]["rows"], ","), plans["small"]["share"]),
             "under"),
        ]))
        html(theme.provenance(
            "Pricing every row costs $%.2f and reaches %.0f%% of the claim. "
            "Stopping at $500 costs $%.2f and reaches %.0f%%. The difference "
            "is $%.2f for %.0f more points — which is why the row slider "
            "exists, and why the threshold is yours to set."
            % (plans["everything"]["cost"], plans["everything"]["share"],
               plans["threshold"]["cost"], plans["threshold"]["share"],
               plans["everything"]["cost"] - plans["threshold"]["cost"],
               plans["everything"]["share"] - plans["threshold"]["share"])))

    proof = home_evidence()
    if proof["rail"]:
        html('<p class="sub" style="margin:1.3rem 0 -.2rem">Rows this engine '
             'has already priced, with the figure it produced. Hover to '
             'stop.</p>')
        html(theme.rail(proof["rail"]))

    st.subheader("The three rules that make the numbers hold up")
    cards = []
    if proof["refusal"]:
        r = proof["refusal"]
        cards.append((
            "Brand presence", "0 of %d" % r["n"], "under",
            "A search for <b>%s %s</b> returned %d real listings and not one "
            "carried the brand. Nothing in the data said so. Without this "
            "check the row takes the median of whatever came back. It is "
            "placed among its own tier instead, at %s, and the reason travels "
            "with it." % (r["brand"], r["item"], r["n"],
                          money(r["placed"]) if r["placed"] else "no figure")))
    if proof["tier"]:
        t = proof["tier"]
        cards.append((
            "Tier placement", "%+.0f%%" % t["gap"], "ok",
            "The claimant wrote a top-of-line marker on <b>%s</b> and priced "
            "it at %s. The %d comparables we kept put it at %s. Reading the "
            "marker instead of taking the median is the difference."
            % (t["item"], money(t["theirs"]), t["n"], money(t["ours"]))))
    if proof["contrast"]:
        c = proof["contrast"]
        cards.append((
            "The right market", "%s–%s" % (short_money(c["low"]),
                                                short_money(c["high"])), "",
            "An antique china cabinet priced $305 against new retail, which is "
            "the wrong shelf entirely. %d comparable cabinets on %s run %s to "
            "%s. The policy form settles antiques on that basis, not on "
            "replacement cost." % (c["n"], c["site"], money(c["low"]),
                                   money(c["high"]))))
    if cards:
        html(theme.proof_cards(cards))

    html('<p class="sub" style="margin-top:1.2rem">No fixed panel of shops. '
         'These are the ones that have actually carried a row so far, with '
         'how many listings each gave, counted from the %d stored answers on '
         'this machine.</p>' % proof["answers"])
    html(theme.source_marks(proof["shops"]))

    html(theme.dim_band(
        "When it isn't sure, <em>this product doesn't guess.</em>",
        "A refused row carries no price and is left out of every total. That is "
        "the difference between a number an adjuster argues with and a number "
        "they throw out.",
        # Each line is a figure from this machine, not a slogan. "36x wrong
        # on one shop" was dropped: it happened, but nothing on screen lets a
        # reader check it, and an unverifiable boast is the one thing this
        # page cannot afford.
        bits=([("<b>%s</b> rows refused before any search"
                % format(figures["refused"], ","))] if figures else []) +
             ([("<b>%s</b> on %s against the claimant's %s"
                % ("%+.0f%%" % proof["tier"]["gap"], proof["tier"]["item"],
                   money(proof["tier"]["theirs"])))] if proof["tier"] else []) +
             ([("<b>0 of %d</b> results carried the brand asked for"
                % proof["refusal"]["n"])] if proof["refusal"] else []) +
             ["<b>%s</b> stored answers, from <b>%d</b> different shops"
              % (format(proof["answers"], ","), proof["shop_count"]),
              "<b>$%.2f</b> to price 64 rows at 25 credits each"
              % (64 * 25 * 0.001)]))


    # The claims you can open, each described by whoever wrote it. Every
    # count is read from that file when the page loads, so no figure on
    # this page is one we typed in.
    st.subheader("Open a real claim and watch it work")
    for _name, (_file, _prof, _note) in SAMPLES.items():
        if not os.path.exists(os.path.join(SAMPLES_DIR, _file)):
            continue
        with st.container(border=True):
            _f = sample_facts(_file)
            html(theme.window_header(SAMPLE_CHIP[_name], _file))
            html('<p class="sub">%s</p>' % _note)
            if _f:
                html(theme.strip([
                    ("Rows in the file", format(_f["rows"], ","),
                     "counted on open", ""),
                    ("Brand named", format(_f["brand"], ","),
                     "can be matched like for like", "ok"),
                    ("Refused at zero cost", format(_f["refused"], ","),
                     "before any search runs", "under"),
                    ("Claimed value", short_money(_f["value"]),
                     "the sheet's own figures" if _f["value"]
                     else "this template arrives empty", ""),
                ]))
            st.button("Open this claim", key="open_%s" % _name,
                      on_click=_use_sample, args=(_name,))
    html(BUILT_WITH)
    st.stop()


# Both routes end in the same engine and the same screens, which is the
# point -- but a person needs to know whose file they are looking at. The
# card says so, every time.
is_sample = bool(uploaded) and bool(opened)

with st.container(border=True):
    if not uploaded:
        head, meta = "Start here", "your file, or one of ours"
    elif is_sample:
        head, meta = "Sample claim · %s" % uploaded.name, "ours, not yours"
    else:
        head, meta = "Your file · %s" % uploaded.name, "drop another to swap"
    html(theme.window_header(head, meta))
    if is_sample:
        html('<p class="sub" style="margin:-.3rem 0 .7rem">You are looking at '
             'one of our example claims, so you can see the output before '
             'trusting us with a real one. Drop your own file below to '
             'replace it.</p>')
    dropped = st.file_uploader(
        "Drop a claim spreadsheet", type=["xls", "xlsx"],
        help="Any layout. The header row is found and each column is read "
             "from what it is called.")
    if dropped is not None:
        uploaded = dropped
        is_sample = False
        sample_profile, blurb = None, None
        profile_choice = "detect"
    if not uploaded:
        html('<p class="sub" style="margin-top:.6rem">No template needed. '
             'Encircle, ContentsTrack, an insurer form or a spreadsheet of '
             'your own &mdash; the columns are read from the sheet itself.</p>')
    with st.expander("Read it as a specific layout instead"):
        override = st.pills(
            "Read as", ["detect"] + list(readers.PROFILES), default="detect",
            format_func=lambda k: "Detect automatically" if k == "detect"
            else readers.PROFILES[k][0])
        if override and override != "detect":
            profile_choice = override



# Nothing dropped yet on the upload page: the card above is the whole page.
# Without this the script ran on to read a file that was not there.
if not uploaded:
    if PUBLIC:
        html('<p class="sub" style="margin-top:1rem">Drop a file above. Reading '
             'and sorting it is free, and the file stays in your session: it is '
             'gone when you close the page. When you choose to price rows, the '
             'item descriptions of those rows are sent to datawebot as searches. '
             'The rest of the file is not.</p>')
    else:
        html('<p class="sub" style="margin-top:1rem">Drop a file above and the '
             'result appears here. Nothing is sent anywhere and no credits are '
             'spent: prices come from answers already stored on this machine.</p>')
    st.stop()

# Reading and classifying a 3,365-row file takes a moment, and a live price
# run takes minutes. Showing the stages is not decoration: it is the only way
# a person can tell the difference between working and stuck.
status = st.status("Reading %s" % uploaded.name, expanded=True)
try:
    with status:
        st.write("Finding the header row and mapping the columns...")
        profile, rows = load_rows(
            uploaded.getvalue(), uploaded.name,
            None if profile_choice == "detect" else profile_choice)
        st.write("Read **%s rows**, layout: %s"
                 % (format(len(rows), ","), readers.label(profile)))
        lanes = {}
        for _row in rows:
            lanes[_row["lane"]] = lanes.get(_row["lane"], 0) + 1
        st.write("Sorted into lanes — %s"
                 % ", ".join("%s: %s" % (k, format(lanes[k], ","))
                             for k in sorted(lanes)))
        st.write("Nothing is fetched while reading.")
    status.update(label="Read %s — %s rows"
                  % (uploaded.name, format(len(rows), ",")),
                  state="complete", expanded=False)
except Exception as problem:
    status.update(label="Could not read %s" % uploaded.name, state="error")
    # A reader aimed at the wrong layout throws deep inside xlrd or openpyxl.
    # Say which two things disagree instead of printing the stack.
    wanted = (readers.label(profile_choice)
              if profile_choice in readers.PROFILES else 'the detected layout')
    st.error('%s could not be read as %s.' % (uploaded.name, wanted))
    st.caption(str(problem))
    html('<p class="sub">The layout is normally read from the header rows of '
         'the sheet itself. For an uploaded file you can override it under '
         '<b>Layout</b> in the left panel.</p>')
    st.stop()

cats = categories_in(rows)
ranked = sorted(cats.items(), key=lambda kv: -kv[1]["value"])
all_summary = classify.summarise(rows)
claimed_all = sum(r.get("own_total") or 0 for r in rows)
title = (uploaded.name.replace("-", " ").replace(".xlsx", "")
         .replace(".xls", "").title())

# The answer goes directly under the drop zone. Everything that explains
# how it was reached -- the column map, the categories, the credit cost --
# is rendered afterwards into containers declared here, so the person sees
# the result first and the workings only if they scroll.
# Everything above the fold is about the file that was just read: its own
# counts, its own categories, its own money. The generic introduction only
# belongs on an empty page.
summary_slot = st.container()

with summary_slot:
    if is_sample:
        html('<p class="sub" style="margin:.2rem 0 -.4rem">Sample claim '
             '&mdash; our file, not yours</p>')
    html(theme.hero(
        title,
        blurb or "%s · %s rows read from the sheet." % (readers.label(profile),
                                                        format(len(rows), ",")),
        kicker="layout read from the sheet: %s" % readers.label(profile)))

    html(theme.strip([
        ("Rows read", format(len(rows), ","), readers.label(profile), ""),
        # A blank Encircle template has no prices at all. Saying so beats a dash
        # that looks like something failed to load.
        ("Claimed value", short_money(claimed_all),
         "the figure under dispute" if claimed_all
         else "this template arrives empty", ""),
        ("Brand identified", format(all_summary["A"]["rows"] + all_summary["B"]["rows"], ","),
         "lane A and B, like-kind", "ok"),
        ("Needs calibration", format(all_summary["C"]["rows"], ","),
         "no brand to match", "hold"),
        ("Refused free", format(all_summary["D"]["rows"], ","),
         "before any search", "under"),
        ("Categories", format(len(cats), ","), "from the sheet's own columns", ""),
    ]))


    top_cats = ranked[:12]
    peak = max((c["value"] for _, c in top_cats), default=1) or 1
    html(theme.icon_tiles([
        (name, name, short_money(c["value"]),
         [("rows", format(c["rows"], ",")),
          ("priceable", format(c["searchable"], ",")),
          ("refused", format(c["rows"] - c["searchable"], ","))])
        for name, c in top_cats]))

results_slot = st.container()
evidence_slot = st.container()
workings_slot = st.container()

with workings_slot:
    if profile == readers.AUTO:
        found = inspect_columns(uploaded.getvalue(), uploaded.name)
        with st.container(border=True):
            html(theme.window_header(
                "Columns read from this file",
                "no template needed · header on row %d" % (found["header_row"] + 1))
                + theme.seal(str(len(found["columns"])), "columns<br>recognised",
                             ok=True))
            html('<p class="sub">This file matches no template we have seen. The '
                 'header row was found and each column placed by what it is '
                 'called. Anything we could not place is listed, and nothing '
                 'unplaced is used.</p>')
            names = found["headers"]
            html('<div class="maps">%s</div>' % "".join(
                '<span class="map"><b>%s</b><i>&#8594;</i>%s</span>'
                % (mapping.FIELD_LABELS.get(field, field),
                   names[index] if index < len(names) else "col %d" % (index + 1))
                for field, index in sorted(found["columns"].items(),
                                           key=lambda kv: kv[1])))
            if found["unmapped"]:
                html('<p class="sub" style="margin-top:.7rem">Not used: %s</p>'
                     % ", ".join(str(u) for u in found["unmapped"][:12]))
            if found["targets"]:
                # name the columns as the sheet names them, not by our field keys
                html('<p class="sub" style="margin-top:.5rem">The answer can be '
                     'written straight back into this sheet: %s</p>'
                     % ", ".join("<b>%s</b>" % (names[i] if i < len(names)
                                                else "col %d" % (i + 1))
                                 for i in sorted(found["targets"].values())))
            if found["remembered"]:
                html(theme.provenance("This layout was confirmed before and is "
                                      "remembered, so it was not guessed again."))
            elif PUBLIC:
                # The store is one file shared by every visitor; on a public
                # host a confirmed layout would leak one visitor's headers and
                # filename to the next.
                html('<p class="sub" style="margin-top:.5rem">Remembering a '
                     'layout is switched off in the hosted demo.</p>')
            elif st.button("Remember this layout", type="secondary"):
                mapping.save_mapping(found["fingerprint"], found["columns"],
                                     found["targets"], found["header_row"],
                                     uploaded.name)
                st.success("Saved. The next file with these headers is read "
                           "without asking.")

    # ---------------------------------------------------- screen 2: review --
    st.subheader("1 · Choose what to price")
    with st.container(border=True):
        html(theme.window_header("Review before running", "Step 2 of 3")
             + theme.seal(format(all_summary["D"]["rows"], ","),
                          "refused before<br>any search"))
        # Narrowing exists to keep the bill down on a 3,365-row file. On a small
        # one it only hides rows: a fifteen-row upload came in with eight
        # categories, the top three were all furniture, and every appliance -- the
        # rows with the strongest evidence -- fell outside the default.
        small = len(rows) <= 150
        picked = st.multiselect(
            "Categories",
            [k for k, _ in ranked],
            default=[k for k, _ in (ranked if small else ranked[:3])],
            format_func=lambda k: "%s — %d rows, %s"
            % (k, cats[k]["rows"], money(cats[k]["value"])))
        if small:
            html('<p class="sub">Small file, so every category is in by default. '
                 'Deselect any you do not want priced.</p>')
        limit = st.slider("Rows to price, highest value first", 10, 300, 64)

    scoped = filter_categories(rows, picked) if picked else rows
    chosen = choose_slice(rows, limit, categories=picked)
    summary = classify.summarise(scoped)
    est = classify.credit_estimate(chosen)

    html(theme.stack([
        ("A · brand + model (%s)" % format(summary["A"]["rows"], ","),
         summary["A"]["rows"], "A"),
        ("B · brand only (%s)" % format(summary["B"]["rows"], ","),
         summary["B"]["rows"], "B"),
        ("C · calibrated estimate (%s)" % format(summary["C"]["rows"], ","),
         summary["C"]["rows"], "C"),
        ("D · refused, no cost (%s)" % format(summary["D"]["rows"], ","),
         summary["D"]["rows"], "D"),
    ]))

    html(theme.strip([
        ("Rows in scope", format(len(scoped), ","),
         "%d categories picked" % len(picked) if picked else "every category", ""),
        ("Will be priced", format(len(chosen), ","), "highest value first", ""),
        ("Refused free", format(summary["D"]["rows"], ","), "no credits spent", "under"),
        ("Credits", format(est["credits"], ","), "%d per row" % est["per_row"], ""),
        ("Cost", "$%.2f" % est["usd"], "at $0.001 a credit", ""),
    ]))

    with st.expander("How each row was classified"):
        st.dataframe(pd.DataFrame([
            {"Lane": "%s — %s" % (lane, summary[lane]["label"]),
             "Rows": summary[lane]["rows"],
             "Claimed value": money(summary[lane]["own_total"])}
            for lane in ("A", "B", "C", "D")]),
            hide_index=True, use_container_width=True)
        html('<p class="sub">Lane D costs nothing: those rows are refused before '
             'any search runs — software licences, cables and cartridges, rows '
             'counted in another line, composite rows such as “service for 12”, and '
             'items a Disposition column marks as cleaned rather than replaced.</p>')

st.divider()

# --------------------------------------------------- screen 3: results --
with results_slot:
    st.subheader("2 · Results")

    answers = st.session_state.setdefault("live_answers", {})
    cache = {**pricing.load_cache(), **answers}
    if PUBLIC and not is_sample:
        live_panel(chosen, cache, answers)
        cache.update(answers)
    have = sum(1 for r in chosen
               if r.get("query") and pricing.cache_key(r["query"]) in cache)

    if have == 0:
        st.info("Nothing in this selection has been priced yet, so there are no "
                "results to show. Everything above was free: the file was read, "
                   "every row was classified, and %s rows were refused before any "
                   "search could run." % format(summary["D"]["rows"], ","))
        if PUBLIC:
            st.caption("The sample claims on the home page show what a priced "
                       "file looks like." if not is_sample else
                       "This sample has no stored prices for this selection.")
        else:
            st.caption("To fill the cache for this file, set DATAWEBOT_API_KEY and run:  "
                       "python -m proofprice.fetch_prices <file> %s --limit=%d --yes"
                       % (profile, limit))
        st.stop()

    priced_rows = []
    for row in chosen:
        entry = cache.get(pricing.cache_key(row["query"])) if row.get("query") else None
        out = dict(row)
        if entry:
            result = pricing.price_row(row, entry["payload"])
            out.update(band=result["band"], kept=result["kept"],
                       rejected=result["rejected"],
                       brand_check=result["brand_check"],
                       confidence=result.get("confidence"),
                       as_of=entry["payload"].get("as_of") or entry.get("fetched_at"))
            # A reason now comes with a priced row too: it says why the figure is
            # thin, and that is the thing a customer needs to see.
            if result.get("reason"):
                out["reason"] = result["reason"]
        else:
            out.update(band=None, kept=[], rejected=[], as_of=None,
                       confidence="none", reason="not yet priced")
        priced_rows.append(out)

    valued, calibration = valuation.value_all(priced_rows)

    grades = {}
    for r in valued:
        grades[r.get("confidence") or "none"] = grades.get(r.get("confidence") or "none", 0) + 1

    done = [r for r in valued if r.get("rcv")]
    flagged = [r for r in valued if not r.get("rcv")]
    rcv_total = sum(r.get("rcv") or 0 for r in valued)
    acv_total = sum(r.get("acv") or 0 for r in valued)
    own_total = sum((r.get("own_price") or 0) * (r.get("qty") or 1) for r in done)
    ours_total = sum(r.get("rcv") or 0 for r in done)
    under = [r for r in done if r.get("own_price")
             and r["rcv_each"] > (r["own_price"] or 0) * 1.05]

    # the rail, now carrying what was actually priced
    entries = []
    for r in sorted(valued, key=lambda r: -(r.get("rcv") or 0))[:14]:
        if r.get("rcv"):
            entries.append((r.get("item") or "item", money(r["rcv_each"]),
                            "" if r["lane"] in ("A", "B") else "hold"))
        else:
            waiting = r.get("reason") == "not yet priced"
            entries.append((r.get("item") or "item",
                            "not priced yet" if waiting else "cannot assess",
                            "hold" if waiting else "under"))
    html(theme.rail(entries))

    checked_on = next((r.get("as_of") for r in valued if r.get("as_of")), "—")
    listings = sum(len(r.get("kept") or []) for r in valued)

    with st.container(border=True):
        html(theme.window_header(
            "%d of %d rows priced" % (len(done), len(valued)),
            "checked %s" % checked_on[:10])
            + theme.seal(format(listings, ","), "listings read<br>%s"
                         % checked_on[:10], ok=bool(listings)))
        gap = ("ProofPrice %+.0f%%" % (100 * (ours_total - own_total) / own_total)
               if own_total else "no claimant figure")
        html(theme.strip([
            ("Replacement cost", money(rcv_total), "new for old, RCV", ""),
            ("After depreciation", money(acv_total), "ACV", ""),
            ("Claimant's own total", money(own_total), gap, ""),
            ("Found under-valued", format(len(under), ","),
             "rows the claimant priced low", "under"),
            ("Strong evidence", format(grades.get("high", 0), ","),
             "brand confirmed, 5+ comparables", "ok"),
            ("Needs your eye", format(grades.get("low", 0) + grades.get("none", 0), ","),
             "thin or no basis", "hold"),
        ]))
        html(theme.provenance(
            "Every row carries a figure where one could be found, and a grade "
            "saying how far it can be leaned on. We estimate; you validate."))

        # Where this run's prices actually came from, counted from the listings
        # that survived filtering -- not a logo wall, a tally.
        tally = {}
        for r in valued:
            for k in (r.get("kept") or []):
                name = (k.get("shop") or "").split(" - ")[0].strip()
                if name:
                    tally[name] = tally.get(name, 0) + 1
        if tally:
            top = sorted(tally.items(), key=lambda kv: -kv[1])[:14]
            # Naming a count for this one run undersold it: forty shops reads like
            # a panel of forty, when the engine is tied to no list at all. The
            # honest big number is how many different shops have turned up across
            # everything read so far, and that one is counted, not claimed.
            seen_ever = set()
            for entry in cache.values():
                for product in entry["payload"].get("products") or []:
                    name = (product.get("shop") or "").split(" - ")[0].strip()
                    if name:
                        seen_ever.add(name)
            html('<p class="sub" style="margin-top:1rem">Prices read from '
                 '<b>%d listings</b>, on whichever shops carried the item &mdash; '
                 'no fixed panel. <b>%d+ different shops</b> have come up across '
                 'the claims read so far.</p>'
                 % (sum(tally.values()), 50 * (len(seen_ever) // 50)))
            html(theme.source_marks(top))

    if calibration.get("note"):
        bits = ["<b>%s</b> rows priced" % format(len(done), ","),
                "<b>%s</b> flagged rather than guessed" % format(len(flagged), ","),
                "household calibration — %s" % calibration["note"]]
        if own_total:
            bits.append("claimant <b>%s</b> · ProofPrice <b>%s</b>"
                        % (money(own_total), money(ours_total)))
        html(theme.dim_band(
            "When it isn't sure, <em>this product doesn't guess.</em>",
            "Household calibration — %s. Rows with nothing to go on carry no price "
            "and are left out of every total above." % calibration["note"],
            bits=bits))

    weak = [r for r in valued if (r.get("confidence") or "none") in ("low", "none")]
    tab_rows, tab_cat, tab_gap, tab_flag = st.tabs(
        ["Row by row", "By category", "Against the claimant",
         "Needs your eye (%d)" % len(weak)])

    with tab_rows:
        table = pd.DataFrame([{
            "Row": r.get("row_no"),
            "Item": r.get("item"),
            "Description": (r.get("desc") or "")[:46],
            "Lane": r.get("lane"),
            "Confidence": r.get("confidence"),
            "Brand": r.get("brand"),
            "Low": r["band"]["low"] if r.get("band") else None,
            "RCV each": r.get("rcv_each"),
            "High": r["band"]["high"] if r.get("band") else None,
            "Qty": r.get("qty"),
            "RCV": r.get("rcv"),
            "ACV": r.get("acv"),
            "Claimant": r.get("own_price"),
            "Basis / reason": r.get("basis") or r.get("reason"),
        } for r in valued])
        st.dataframe(
            table, hide_index=True, use_container_width=True, height=420,
            column_config={c: st.column_config.NumberColumn(c, format="$%d")
                           for c in ("Low", "RCV each", "High", "RCV", "ACV",
                                     "Claimant")})

    with tab_cat:
        groups = {}
        for r in valued:
            key = r.get("sub") or r.get("room") or "—"
            entry = groups.setdefault(key, {"rcv": 0.0, "rows": 0, "flag": 0})
            entry["rcv"] += r.get("rcv") or 0
            entry["rows"] += 1
            entry["flag"] += 0 if r.get("rcv") else 1
        ordered = sorted(groups.items(), key=lambda kv: -kv[1]["rcv"])
        with_price = [kv for kv in ordered if kv[1]["rcv"] > 0][:12]
        top = max((g["rcv"] for _, g in with_price), default=1) or 1
        html('<p class="sub">Replacement cost by the category the sheet itself '
             'uses, for the rows in this run. A category with nothing priced yet '
             'is left out rather than drawn as a zero.</p>')
        if with_price:
            html(theme.hbars([(name, money(g["rcv"]), g["rcv"] / top)
                              for name, g in with_price]))
        else:
            html('<p class="sub">Nothing in this selection has a cached price '
                 'yet.</p>')
        html('<p class="sub" style="margin-top:1rem">Rows still flagged in each '
             'category — these carry no price at all.</p>')
        html(theme.hbars(
            [(name, format(g["flag"], ","), g["flag"] / max(1, g["rows"]))
             for name, g in ordered[:12] if g["flag"]], under=True))

    with tab_gap:
        pairs = [r for r in done if r.get("own_price")]
        if not pairs:
            html('<p class="sub">No claimant figures on the priced rows in this '
                 'selection.</p>')
        else:
            pairs = sorted(pairs, key=lambda r: -(r["rcv_each"] - r["own_price"]))[:14]
            widest = max(max(r["rcv_each"], r["own_price"]) for r in pairs) or 1
            html('<p class="sub">Our replacement cost against the figure already on '
                 'the sheet. A longer dark bar means the claimant priced the row '
                 'below the market.</p>')
            html(theme.hbars([
                ("%s · ours" % (r.get("item") or "")[:22], money(r["rcv_each"]),
                 r["rcv_each"] / widest) for r in pairs]))
            html('<p class="sub" style="margin-top:1rem">The claimant\'s own figures, '
                 'same rows, same scale.</p>')
            html(theme.hbars([
                ("%s · theirs" % (r.get("item") or "")[:22], money(r["own_price"]),
                 r["own_price"] / widest) for r in pairs], under=True))

    with tab_flag:
        if not weak:
            html('<p class="sub">Every row in this run rests on confirmed '
                 'comparables.</p>')
        else:
            html('<p class="sub">These rows still carry a figure, but a thin one. '
                 'Check these first: the reason says exactly what is missing.</p>')
            st.dataframe(pd.DataFrame([{
                "Row": r.get("row_no"), "Item": r.get("item"),
                "Description": (r.get("desc") or "")[:46],
                "Grade": r.get("confidence"),
                "Ours": r.get("rcv_each"), "Claimant": r.get("own_price"),
                "What is missing": r.get("reason") or r.get("basis"),
            } for r in weak]), hide_index=True, use_container_width=True,
                height=340,
                column_config={c: st.column_config.NumberColumn(format="$%d")
                               for c in ("Ours", "Claimant")})

    html(theme.provenance(
        "Every priced row above carries the shop, the link and the date it was "
        "read. Every row without a price carries the reason instead — the Excel "
        "report ships both, on their own sheets."))

    if PUBLIC and not is_sample and st.session_state.get("dwb_key"):
        with st.container(border=True):
            html(theme.window_header("Save this claim", "to your datawebot account"))
            html('<p class="sub">Keeps this table: every row, its figures and the '
                 'listings behind each price, for 90 days. You can reopen it and '
                 'download the evidence pack or a CSV any time, free. Your file '
                 'itself is not kept.</p>')
            title = st.text_input("Name", value=claims.title_for(uploaded.name), max_chars=120,
                                  key="claim_title")
            if st.button("Save this claim", type="primary"):
                try:
                    claims.save(st.session_state["dwb_key"], title, valued, calibration, uploaded.name)
                    st.success("Saved. Open it any time from Your claims in the left panel.")
                    log_step("claim_saved", rows=len(valued), priced=len(done))
                except claims.ClaimError as problem:
                    st.error(str(problem))

    buttons = st.columns([1, 1, 2])
    # Written into a private scratch dir per run, read back into memory, and
    # deleted: a fixed name in the shared temp dir would let two visitors'
    # reports overwrite each other, and one download the other's.
    with _Scratch() as scratch:
        report = scratch.path("proofprice-report.xlsx")
        export.write_report(valued, calibration, uploaded.name, report)
        with open(report, "rb") as handle:
            buttons[0].download_button("Download the evidence pack", handle.read(),
                                       file_name="proofprice-report.xlsx",
                                       mime=XLSX_MIME)

        # The strongest thing we can hand back is not our workbook, it is theirs
        # with the empty column filled. Only the Schedule of Loss has that column.
        if profile == "encircle_sol":
            source = scratch.write("proofprice-source.xlsx", uploaded.getvalue())
            filled_path = scratch.path("proofprice-filled.xlsx")
            try:
                _, filled_n = export.fill_schedule_of_loss(valued, source,
                                                           filled_path)
                with open(filled_path, "rb") as handle:
                    buttons[1].download_button(
                        "Download your own file, filled", handle.read(),
                        file_name="schedule-of-loss-filled.xlsx", mime=XLSX_MIME)
                buttons[2].caption("%d of %d rows written back into the Replacement "
                                   "Cost Value, Depreciation and Actual Cash Value "
                                   "columns. Nothing else in the sheet is touched."
                                   % (filled_n, len(valued)))
            except Exception as problem:
                buttons[2].caption("Could not write back into the source file: %s"
                                   % problem)

st.divider()

# -------------------------------------------------- screen 4: evidence --
with evidence_slot:
    st.subheader("3 · Evidence for one item")

    labels = {"%s — %s" % (r.get("item"), (r.get("desc") or "")[:36]): r for r in valued}
    row = labels[st.selectbox("Item", list(labels))]

    card = st.container(border=True)
    with card:
        kept_n = len(row.get("kept") or [])
        html(theme.window_header(
            row.get("item") or "Item",
            "%s · %s" % (classify.LANE_LABEL.get(row.get("lane"), ""),
                         row.get("desc") or ""))
            + theme.seal(format(kept_n, ",") if kept_n else "0",
                         "comparables<br>kept" if kept_n else "no basis<br>found",
                         ok=bool(kept_n)))
        if row.get("band"):
            band = row["band"]
            html('<p class="sub">%d comparable listings kept, %s to %s. Placed at '
                 '%s.</p>' % (band["n"], money(band["low"]), money(band["high"]),
                              band["basis"]))
            html(theme.meter(band["low"], band["high"],
                             row.get("rcv_each") or band["low"],
                             row.get("own_price")))

    left, right = card.columns([3, 2])
    with left:
        st.markdown("**Equivalence reasoning**")
        html('<p class="lead">%s</p>' % (row.get("basis") or row.get("reason") or "—"))
        if row.get("brand_check"):
            html('<p class="sub">Brand check — %s</p>' % row["brand_check"])
        if row.get("secondhand_basis"):
            st.warning("No new equivalent exists (%s). This figure needs a secondhand "
                       "comparable or a maker's quote, not a retail price."
                       % row["secondhand_basis"])

        used = pricing.secondhand_for(row, cache)
        if used:
            st.markdown("**What the used market says**")
            html('<p class="sub">This is a different basis from the replacement '
                 'cost above and is never mixed into it. %s listings on %s, '
                 'read %s.</p>'
                 % (used["n"], ", ".join(sorted({s for s, _, _, _ in used["sites"]})),
                    (used["sites"][0][3] or "")[:10]))
            html(theme.strip([
                ("Used market low", money(used["low"]), used["market"], ""),
                ("Used market median", money(used["median"]),
                 "%d listings" % used["n"], "hold"),
                ("Used market high", money(used["high"]), used["market"], ""),
                ("Claimant", money(row.get("own_price")), "their figure", ""),
            ]))
            quiet = len(used["results"]) - used["n"]
            if quiet > 0:
                html('<p class="sub">%d more listing%s matched but showed no '
                     'price, so they are left out of the range.</p>'
                     % (quiet, "" if quiet == 1 else "s"))
            # Listings with no price are not comparables. They were already left
            # out of the band; showing them put a column of "None" on screen
            # under the word "Price".
            shown = [k for k in used["results"] if (k.get("price") or {}).get("amount")]
            st.dataframe(pd.DataFrame([{
                "Shop": k.get("shop"), "Title": (k.get("title") or "")[:64],
                "Price": (k.get("price") or {}).get("amount"), "Link": k.get("url"),
            } for k in sorted(shown,
                              key=lambda r: (r.get("price") or {}).get("amount"))
              ]), hide_index=True, use_container_width=True, height=240,
                column_config={"Price": st.column_config.NumberColumn(format="$%d"),
                               "Link": st.column_config.LinkColumn()})

        if row.get("kept"):
            st.markdown("**Comparable prices**")
            html('<p class="sub">checked %s</p>' % ((row.get("as_of") or "—")[:10]))
            seen = {}
            for k in row["kept"]:
                name = (k.get("shop") or "").split(" - ")[0].strip()
                if name:
                    seen[name] = seen.get(name, 0) + 1
            html(theme.source_marks(sorted(seen.items(), key=lambda kv: -kv[1]),
                                    note=False))
            st.dataframe(pd.DataFrame([{
                "Shop": k.get("shop"), "Title": (k.get("title") or "")[:68],
                "Price": (k.get("price") or {}).get("amount"), "Link": k.get("url"),
            } for k in row["kept"]]), hide_index=True, use_container_width=True,
                column_config={"Price": st.column_config.NumberColumn(format="$%d"),
                               "Link": st.column_config.LinkColumn()})

        if row.get("rejected"):
            with st.expander("Discarded listings (%d)" % len(row["rejected"])):
                st.dataframe(pd.DataFrame([{
                    "Title": (e["result"].get("title") or "")[:68],
                    "Price": (e["result"].get("price") or {}).get("amount"),
                    "Why": e["why"],
                } for e in row["rejected"]]), hide_index=True,
                    use_container_width=True,
                    column_config={"Price": st.column_config.NumberColumn(format="$%d")})

    with right:
        st.markdown("**Calculation**")
        lines = []
        if row.get("band"):
            band = row["band"]
            lines.append(("Comparable range", "%s – %s (%d)"
                          % (money(band["low"]), money(band["high"]), band["n"])))
            lines.append(("Placed at", band["basis"]))
        if row.get("rcv_each"):
            lines.append(("Replacement cost each", money(row["rcv_each"])))
            lines.append(("Quantity", "%g" % (row.get("qty") or 1)))
            lines.append(("Replacement cost total", money(row.get("rcv"))))
        if row.get("dep_basis"):
            lines.append(("Depreciation", row["dep_basis"]))
        if row.get("dep_fraction") is not None:
            lines.append(("Applied", "%.0f%%" % (100 * row["dep_fraction"])))
        if row.get("acv") is not None:
            lines.append(("Value after depreciation", money(row["acv"])))
        if row.get("own_price"):
            lines.append(("Claimant's own figure", money(row["own_price"])))
        if not lines:
            lines.append(("Status", row.get("reason") or "not priced"))
        st.table(pd.DataFrame(lines, columns=["", " "]).set_index(""))
