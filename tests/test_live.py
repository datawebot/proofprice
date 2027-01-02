"""Sign-in and live pricing, against a stand-in for datawebot.

    python -m unittest discover tests
"""
import base64
import hashlib
import io
import json
import threading
import time
import unittest
import urllib.parse
from unittest import mock

from proofprice import fetch_prices, live, pricing, signin

KEY = "dwb_test1234567890"


def answer(data=None, error=None):
    body = {"error": error} if error else {"data": data, "meta": {"as_of": "2026-12-28T00:00:00Z"}}
    return io.BytesIO(json.dumps({"result": {"structuredContent": body,
                                             "isError": bool(error)}}).encode())


def rows(n):
    return [{"query": "item %d" % i, "item": "item %d" % i} for i in range(n)]


class LivePricing(unittest.TestCase):
    def setUp(self):
        for name in ("BUSY_SECONDS", "POLL_SECONDS"):
            patch = mock.patch.object(fetch_prices, name, 0.01)
            patch.start()
            self.addCleanup(patch.stop)

    def run_with(self, reply, n=8):
        answers = {}
        with mock.patch("urllib.request.urlopen", lambda request, timeout: reply(json.loads(request.data)["params"])):
            return (answers,) + live.price(rows(n), KEY, answers)

    def test_stays_within_a_free_account(self):
        lock, state = threading.Lock(), {"now": 0, "peak": 0}

        def reply(params):
            with lock:
                state["now"] += 1
                state["peak"] = max(state["peak"], state["now"])
            time.sleep(0.02)
            with lock:
                state["now"] -= 1
            return answer({"products": [{"title": "x"}]})
        answers, failed, fatal = self.run_with(reply, 12)
        self.assertEqual((len(answers), failed, fatal), (12, [], None))
        self.assertLessEqual(state["peak"], 5)

    def test_waits_when_the_account_is_busy(self):
        refusals = iter([True] * 5)
        answers, failed, _ = self.run_with(lambda p: answer(error={"code": "job_limit"})
                                           if next(refusals, False) else answer({"products": []}))
        self.assertEqual((len(answers), failed), (8, []))

    def test_a_failed_search_is_not_an_empty_answer(self):
        answers, failed, fatal = self.run_with(lambda p: answer(error={"code": "source_unavailable"}), 3)
        self.assertEqual((answers, len(failed), fatal), ({}, 3, None))

    def test_stops_when_credits_run_out_and_keeps_what_was_paid_for(self):
        calls = []

        def reply(params):
            calls.append(params["arguments"]["query"])
            if len(calls) <= 4:
                return answer({"products": [{"title": "x"}]})
            time.sleep(0.05)
            return answer(error={"code": "insufficient_credits"})
        answers, failed, fatal = self.run_with(reply, 30)
        self.assertEqual((len(answers), len(failed), fatal), (4, 26, "insufficient_credits"))
        self.assertLess(len(calls), 15)

    def test_a_search_that_never_finishes_fails(self):
        with mock.patch.object(fetch_prices, "POLL_TRIES", 2):
            answers, failed, _ = self.run_with(lambda p: answer({"status": "working", "request_id": "r"}), 1)
        self.assertEqual((answers, len(failed)), ({}, 1))

    def test_only_rows_without_an_answer_are_offered(self):
        three = rows(3) + [{"query": "Item 1"}, {"query": None}]
        left = live.unpriced(three, {pricing.cache_key("item 0"): {}})
        self.assertEqual([r["query"] for r in left], ["item 1", "item 2"])


TOKENS = {"access_token": "dwb_" + "k" * 64, "refresh_token": "dwr_" + "a" * 64, "expires_in": 86400}


class SignIn(unittest.TestCase):
    def setUp(self):
        self.sent = []

    def reply(self, body=TOKENS):
        def answer(request, timeout):
            self.sent.append(dict(urllib.parse.parse_qsl(request.data.decode())))
            return io.BytesIO(json.dumps(body).encode())
        return mock.patch("urllib.request.urlopen", answer)

    def begin(self):
        url, started = signin.start()
        return dict(urllib.parse.parse_qsl(url.split("?", 1)[1])), started

    def test_swaps_the_code_for_a_key_and_a_refresh_token(self):
        asked, started = self.begin()
        self.assertEqual(asked["redirect_uri"], signin.CALLBACK)
        with self.reply():
            tokens = signin.finish({"state": asked["state"], "code": "c", "iss": signin.AUTH}, started)
        self.assertEqual(tokens["key"], TOKENS["access_token"])
        self.assertEqual(tokens["refresh"], TOKENS["refresh_token"])
        self.assertLess(tokens["seconds"], 86400, "the key cookie ends before the key")
        digest = hashlib.sha256(self.sent[0]["code_verifier"].encode()).digest()
        self.assertEqual(asked["code_challenge"], base64.urlsafe_b64encode(digest).decode().rstrip("="))
        self.assertEqual(self.sent[0]["client_id"], signin.CLIENT_ID)

    def test_refuses_what_this_browser_did_not_start(self):
        asked, started = self.begin()
        _, other = self.begin()
        for params, cookie in (({"state": asked["state"], "code": "c", "iss": signin.AUTH}, other),
                               ({"state": asked["state"], "code": "c", "iss": signin.AUTH}, None),
                               ({"state": asked["state"], "code": "c", "iss": "https://evil.example"}, started),
                               ({"state": asked["state"], "code": "", "iss": signin.AUTH}, started)):
            with self.reply(), self.assertRaises(signin.SignInError):
                signin.finish(params, cookie)
        self.assertEqual(self.sent, [])

    def test_refresh_gives_new_tokens_or_none(self):
        with self.reply():
            self.assertEqual(signin.refresh("dwr_" + "1" * 64)["key"], TOKENS["access_token"])
        self.assertEqual(self.sent[0]["grant_type"], "refresh_token")
        with self.reply({"error": "invalid_grant"}):
            self.assertIsNone(signin.refresh("dwr_" + "1" * 64))
        self.assertIsNone(signin.refresh("not-a-token"))

    def test_the_client_document_allows_refresh_and_only_the_callback(self):
        self.assertEqual(signin.CLIENT_DOCUMENT["redirect_uris"], [signin.CALLBACK])
        self.assertIn("refresh_token", signin.CLIENT_DOCUMENT["grant_types"])


if __name__ == "__main__":
    unittest.main()
