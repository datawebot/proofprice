"""Give Streamlit's HTML shell a real title, description and crawlable text.

Streamlit serves the same static index.html for every page and sets the title
from st.set_page_config only once JavaScript runs, so crawlers and link
previews that read the raw HTML see "Streamlit" and an empty page. The
Dockerfile runs this once at build time to patch that file in the image.

It also adds oauth-client.json, the file datawebot reads to recognise the app
when someone signs in.

    python tools/seo_shell.py            # patch the installed Streamlit
    python tools/seo_shell.py --check    # exit 1 if not patched
"""
import html
import json
import os
import re
import sys

import streamlit

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from proofprice.signin import CLIENT_DOCUMENT  # noqa: E402

URL = "https://proofprice.datawebot.dev/"
TITLE = "ProofPrice: replacement-cost pricing for contents claims"
DESC = ("Open-source tool that prices a home contents claim spreadsheet against "
        "real listings, with a source and date for every price, and refuses rows "
        "it can't prove.")
GUIDE = ("https://www.datawebot.com/apps/replacement-cost-estimator"
         "?utm_source=datawebot.dev&amp;utm_medium=referral&amp;utm_campaign=proofprice")
MARK = "<!-- proofprice-seo -->"

HEAD = f"""{MARK}
    <title>{html.escape(TITLE)}</title>
    <meta name="description" content="{html.escape(DESC)}" />
    <link rel="canonical" href="{URL}" />
    <meta property="og:type" content="website" />
    <meta property="og:site_name" content="ProofPrice" />
    <meta property="og:url" content="{URL}" />
    <meta property="og:title" content="{html.escape(TITLE)}" />
    <meta property="og:description" content="{html.escape(DESC)}" />
    <meta name="twitter:card" content="summary" />"""

NOSCRIPT = f"""<noscript>
      <h1>ProofPrice: replacement-cost pricing for home contents claims</h1>
      <p>A contents claim arrives as a spreadsheet with the replacement-cost
        column empty. ProofPrice reads the claim file (Encircle, ContentsTrack,
        Xactimate or plain Excel), prices what it can against real listings, and
        refuses the rows it cannot price rather than inventing a number. Every
        priced row carries its comparable listings, the date they were read, the
        discarded listings and the arithmetic.</p>
      <p>The free demo opens a real 3,365-row fire claim. This app needs
        JavaScript to run.</p>
      <p><a href="{GUIDE}">How it works, on datawebot.com</a> ·
        <a href="https://datawebot.dev/proofprice/">ProofPrice on datawebot.dev</a> ·
        <a href="https://github.com/datawebot/proofprice">Code on GitHub (MIT)</a></p>
    </noscript>"""


def main():
    path = os.path.join(os.path.dirname(streamlit.__file__), "static", "index.html")
    client = os.path.join(os.path.dirname(path), "oauth-client.json")
    doc = open(path, encoding="utf-8").read()
    if "--check" in sys.argv:
        sys.exit(0 if MARK in doc and os.path.exists(client) else 1)
    with open(client, "w", encoding="utf-8") as handle:
        json.dump(CLIENT_DOCUMENT, handle, indent=2)
    if MARK in doc:
        print("already patched:", path)
        return
    doc, n_title = re.subn(r"<title>.*?</title>", HEAD, doc, count=1, flags=re.S)
    doc, n_ns = re.subn(r"<noscript>.*?</noscript>", NOSCRIPT, doc, count=1, flags=re.S)
    if not (n_title and n_ns):
        sys.exit(f"Streamlit's index.html changed shape (title={n_title}, noscript={n_ns}): {path}")
    open(path, "w", encoding="utf-8").write(doc)
    print("patched:", path)


if __name__ == "__main__":
    main()
