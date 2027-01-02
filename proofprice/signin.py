"""Sign in with datawebot on the hosted app (OAuth with PKCE), lasting 30 days.

The routes in proofprice/server.py run the sign-in, outside the Streamlit
script, because only they can set cookies:

  /auth/signin    starts it: the state and PKCE verifier go into a short-lived
                  HttpOnly cookie, then the browser goes to datawebot.
  /auth/callback  datawebot sends the browser back here with a one-time code,
                  swapped for a 24-hour key and a 30-day refresh token.
  /auth/refresh   swaps the refresh token for a new key (and a new refresh
                  token: datawebot's refresh tokens work once).
  /auth/signout   forgets both on this browser.

Both tokens live in HttpOnly cookies, so no script on the page can read them.
The Streamlit script reads the key from the cookie on its own connection
(st.context.cookies). Nothing is kept on the server, so it works on any
instance.
"""
import base64
import hashlib
import hmac
import json
import re
import secrets
import urllib.error
import urllib.parse
import urllib.request

APP = "https://proofprice.datawebot.dev"
AUTH = "https://mcp.datawebot.com"
CLIENT_ID = APP + "/oauth-client.json"
CALLBACK = APP + "/auth/callback"
# The tag lets datawebot count accounts that came from this app.
RESOURCE = AUTH + "/mcp?ref=proofprice"

# Served at CLIENT_ID by tools/seo_shell.py; datawebot reads it to learn the
# app's name and the only addresses it may send people back to.
CLIENT_DOCUMENT = {
    "client_id": CLIENT_ID,
    "client_name": "ProofPrice",
    "client_uri": APP + "/",
    "redirect_uris": [CALLBACK],
    "grant_types": ["authorization_code", "refresh_token"],
    "response_types": ["code"],
    "token_endpoint_auth_method": "none",
}

KEY_COOKIE = "pp_key"          # the 24-hour datawebot key
SESSION_COOKIE = "pp_session"  # the 30-day refresh token
START_COOKIE = "pp_signin"     # state and verifier while datawebot asks for the email
START_SECONDS = 15 * 60
SESSION_SECONDS = 30 * 86400
# The key cookie ends a little before the key, so a reload renews it in time.
KEY_MARGIN = 10 * 60

KEY_RE = re.compile(r"dwb_[A-Za-z0-9_\-]{8,200}")
REFRESH_RE = re.compile(r"dwr_[a-f0-9]{64}")


class SignInError(RuntimeError):
    """Said to the visitor as it is."""


def _b64(raw):
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def start():
    """(datawebot address to send the browser to, value for START_COOKIE)."""
    state, verifier = secrets.token_urlsafe(32), secrets.token_urlsafe(48)
    url = AUTH + "/authorize?" + urllib.parse.urlencode({
        "response_type": "code", "client_id": CLIENT_ID,
        "redirect_uri": CALLBACK, "state": state, "resource": RESOURCE,
        "code_challenge": _b64(hashlib.sha256(verifier.encode()).digest()),
        "code_challenge_method": "S256"})
    return url, state + "." + verifier


def finish(params, started):
    """Swap what datawebot sent back for tokens, if this browser started it."""
    state, _, verifier = (started or "").partition(".")
    if (not state or not verifier or params.get("iss") != AUTH
            or not hmac.compare_digest(state, params.get("state") or "")):
        raise SignInError("That sign-in could not be matched to this browser, "
                          "or it took too long. Please try again.")
    if not params.get("code"):
        raise SignInError("Sign-in was cancelled. You can try again.")
    return _token({"grant_type": "authorization_code", "code": params["code"],
                   "redirect_uri": CALLBACK, "code_verifier": verifier})


def refresh(token):
    """A new key and refresh token, or None if the sign-in has ended."""
    if not REFRESH_RE.fullmatch(token or ""):
        return None
    try:
        return _token({"grant_type": "refresh_token", "refresh_token": token})
    except SignInError:
        return None


def _token(form):
    body = urllib.parse.urlencode({"client_id": CLIENT_ID, **form}).encode()
    request = urllib.request.Request(AUTH + "/token", data=body, headers={
        "Content-Type": "application/x-www-form-urlencoded",
        "Accept": "application/json", "User-Agent": "proofprice/0.2"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            reply = json.load(response)
    except (urllib.error.URLError, TimeoutError, ValueError):
        reply = {}
    key, again = reply.get("access_token") or "", reply.get("refresh_token") or ""
    if not KEY_RE.fullmatch(key) or not REFRESH_RE.fullmatch(again):
        raise SignInError("Sign-in did not finish. Please try again.")
    return {"key": key, "refresh": again,
            "seconds": max(60, int(reply.get("expires_in") or 86400) - KEY_MARGIN)}
