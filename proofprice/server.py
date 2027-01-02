"""The hosted app: ProofPrice's Streamlit script plus the sign-in routes.

    streamlit run proofprice/server.py

Streamlit can read cookies but not set them, so the routes that set the
sign-in cookies live here, beside the script, in the same process (st.App).
See proofprice/signin.py for the flow.

A page load ("/") also renews an ended key from the 30-day refresh token
before the page connects, and remembers the ad or link tags it arrived with
(utm_source, utm_campaign) for an hour, so the steps after sign-in can be
counted against the campaign.
"""
import re
import urllib.parse

import streamlit as st
from starlette.concurrency import run_in_threadpool
from starlette.middleware import Middleware
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import RedirectResponse
from starlette.routing import Route

from proofprice import signin

TAGS_COOKIE = "pp_tags"
TAG_RE = re.compile(r"[\w.-]{1,60}")


def _cookie(response, name, value, seconds, path="/"):
    response.set_cookie(name, value, max_age=seconds, path=path, secure=True,
                        httponly=True, samesite="lax")


def _forget(response):
    for name in (signin.KEY_COOKIE, signin.SESSION_COOKIE):
        response.delete_cookie(name, path="/", secure=True, httponly=True, samesite="lax")


def _keep(response, tokens):
    _cookie(response, signin.KEY_COOKIE, tokens["key"], tokens["seconds"])
    _cookie(response, signin.SESSION_COOKIE, tokens["refresh"], signin.SESSION_SECONDS)


def _back(note=None):
    return RedirectResponse("/" + ("?" + urllib.parse.urlencode(note) if note else ""), status_code=303)


async def begin(request):
    url, started = signin.start()
    response = RedirectResponse(url, status_code=303)
    _cookie(response, signin.START_COOKIE, started, signin.START_SECONDS, path="/auth")
    return response


async def callback(request):
    params = dict(request.query_params)
    started = request.cookies.get(signin.START_COOKIE)
    try:
        tokens = await run_in_threadpool(signin.finish, params, started)
    except signin.SignInError as problem:
        response = _back({"signin_error": str(problem)[:200]})
    else:
        response = _back({"signed_in": "1"})
        _keep(response, tokens)
    response.delete_cookie(signin.START_COOKIE, path="/auth", secure=True, httponly=True, samesite="lax")
    return response


async def renew(request):
    tokens = await run_in_threadpool(signin.refresh, request.cookies.get(signin.SESSION_COOKIE))
    if not tokens:
        response = _back({"signin_error": "Your sign-in has ended. Sign in again."})
        _forget(response)
        return response
    response = _back()
    _keep(response, tokens)
    return response


async def signout(request):
    response = _back()
    _forget(response)
    return response


class PageLoad(BaseHTTPMiddleware):
    """On a page load, renew an ended key and remember the campaign tags."""

    async def dispatch(self, request, call_next):
        if request.method != "GET" or request.url.path != "/":
            return await call_next(request)
        tokens = None
        if (not request.cookies.get(signin.KEY_COOKIE)
                and request.cookies.get(signin.SESSION_COOKIE)):
            tokens = await run_in_threadpool(signin.refresh, request.cookies.get(signin.SESSION_COOKIE))
        response = await call_next(request)
        if tokens:
            _keep(response, tokens)
        elif tokens is None and request.cookies.get(signin.SESSION_COOKIE) and not request.cookies.get(signin.KEY_COOKIE):
            _forget(response)
        tags = {k: request.query_params.get("utm_" + k, "") for k in ("source", "campaign")}
        tags = {k: v for k, v in tags.items() if TAG_RE.fullmatch(v)}
        if tags:
            _cookie(response, TAGS_COOKIE, urllib.parse.urlencode(tags), 3600)
        return response


app = st.App(
    "app.py",
    routes=[Route("/auth/signin", begin), Route("/auth/callback", callback),
            Route("/auth/refresh", renew), Route("/auth/signout", signout)],
    middleware=[Middleware(PageLoad)],
)
