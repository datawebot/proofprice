"""Sign in with datawebot on the hosted app (OAuth with PKCE).

The browser goes to datawebot, the visitor confirms their email there, and
datawebot sends them back with a one-time code that this server swaps for a
key. Coming back starts a new Streamlit session, so what the swap needs waits
in this process for a few minutes, tied to the browser that asked for it.

The key it returns is handed to the caller and kept nowhere here.
"""
import base64
import hashlib
import hmac
import json
import secrets
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

APP = "https://proofprice.datawebot.dev"
AUTH = "https://mcp.datawebot.com"
CLIENT_ID = APP + "/oauth-client.json"
RETURN_TO = APP + "/"
# The tag lets datawebot count accounts that came from this app.
RESOURCE = AUTH + "/mcp?ref=proofprice"

# Served at CLIENT_ID by tools/seo_shell.py; datawebot reads it to learn the
# app's name and the only address it may send people back to.
CLIENT_DOCUMENT = {
    "client_id": CLIENT_ID,
    "client_name": "ProofPrice",
    "client_uri": RETURN_TO,
    "redirect_uris": [RETURN_TO],
    "grant_types": ["authorization_code"],
    "response_types": ["code"],
    "token_endpoint_auth_method": "none",
}

PENDING_SECONDS = 15 * 60
PENDING_MAX = 2000


class SignInError(RuntimeError):
    """Said to the visitor as it is."""


def _digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def _b64(raw):
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def browser_token(cookie):
    """The part of Streamlit's cookie that stays the same for one browser.

    The cookie reads "2|mask|masked token|time", and every page load writes it
    again under a new mask, so the raw text never matches twice. "" if the
    cookie is missing or has another shape: then nobody can sign in with it.
    """
    try:
        version, mask, masked, _ = (cookie or "").split("|")
        mask, masked = bytes.fromhex(mask), bytes.fromhex(masked)
    except ValueError:
        return ""
    if version != "2" or len(mask) != 4 or len(masked) < 16:
        return ""
    return bytes(b ^ mask[i % 4] for i, b in enumerate(masked)).hex()


class Pending:
    """Sign-ins that have been started and not yet finished."""

    def __init__(self):
        self._items, self._lock = {}, threading.Lock()

    def start(self, browser):
        """The datawebot address to send this browser to.

        `browser` is a value only that browser holds (its Streamlit cookie),
        so a link started by one person cannot sign somebody else in.
        """
        state, verifier = secrets.token_urlsafe(32), secrets.token_urlsafe(48)
        now = time.time()
        with self._lock:
            self._items = {k: v for k, v in self._items.items() if v[2] > now}
            while len(self._items) >= PENDING_MAX:
                self._items.pop(next(iter(self._items)))
            self._items[state] = (verifier, _digest(browser), now + PENDING_SECONDS)
        return AUTH + "/authorize?" + urllib.parse.urlencode({
            "response_type": "code", "client_id": CLIENT_ID,
            "redirect_uri": RETURN_TO, "state": state, "resource": RESOURCE,
            "code_challenge": _b64(hashlib.sha256(verifier.encode()).digest()),
            "code_challenge_method": "S256"})

    def finish(self, params, browser):
        """Swap what datawebot sent back for a key. Each state works once."""
        with self._lock:
            item = self._items.pop(params.get("state") or "", None)
        if (not item or item[2] < time.time() or not browser
                or not hmac.compare_digest(item[1], _digest(browser))
                or params.get("iss") != AUTH):
            raise SignInError("That sign-in could not be matched to this "
                              "browser, or it took too long. Please try again.")
        if not params.get("code"):
            raise SignInError("Sign-in was cancelled. You can try again.")
        return _swap(params["code"], item[0])


def _swap(code, verifier):
    body = urllib.parse.urlencode({
        "grant_type": "authorization_code", "code": code,
        "client_id": CLIENT_ID, "redirect_uri": RETURN_TO,
        "code_verifier": verifier}).encode()
    request = urllib.request.Request(AUTH + "/token", data=body, headers={
        "Content-Type": "application/x-www-form-urlencoded",
        "Accept": "application/json", "User-Agent": "proofprice/0.1"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            key = json.load(response).get("access_token") or ""
    except (urllib.error.URLError, TimeoutError, ValueError):
        key = ""
    if not key.startswith("dwb_"):
        raise SignInError("Sign-in did not finish. Please try again.")
    return key
