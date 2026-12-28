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


class SignIn(unittest.TestCase):
    def setUp(self):
        self.pending, self.sent = signin.Pending(), []

    def begin(self):
        return dict(urllib.parse.parse_qsl(self.pending.start("browser-a").split("?", 1)[1]))

    def finish(self, params, browser="browser-a"):
        def reply(request, timeout):
            self.sent.append(dict(urllib.parse.parse_qsl(request.data.decode())))
            return io.BytesIO(json.dumps({"access_token": KEY}).encode())
        with mock.patch("urllib.request.urlopen", reply):
            return self.pending.finish(params, browser)

    def test_swaps_the_code_once(self):
        asked = self.begin()
        back = {"state": asked["state"], "code": "c", "iss": signin.AUTH}
        self.assertEqual(self.finish(back), KEY)
        digest = hashlib.sha256(self.sent[0]["code_verifier"].encode()).digest()
        self.assertEqual(asked["code_challenge"], base64.urlsafe_b64encode(digest).decode().rstrip("="))
        with self.assertRaises(signin.SignInError):
            self.finish(back)

    def test_knows_the_browser_after_the_cookie_is_masked_again(self):
        # one browser's cookie before and after a page load, from Streamlit 1.68
        before = signin.browser_token("2|4955c436|e5c89452e66c916728bae76aa4595a25|1798450360")
        after = signin.browser_token("2|721f4f66|de821f02dd261a3713f06c3a9f13d175|1798450360")
        self.assertTrue(before)
        self.assertEqual(before, after)
        for odd in (None, "", "abc", "2|zz|zz|1", "1|4955c436|e5c89452e66c916728bae76aa4595a25|1"):
            self.assertEqual(signin.browser_token(odd), "")

    def test_refuses_what_it_did_not_start(self):
        for change, browser in (({}, "browser-b"), ({}, ""), ({"iss": "https://evil.example"}, "browser-a"),
                                ({"state": "other"}, "browser-a"), ({"code": ""}, "browser-a")):
            back = {"state": self.begin()["state"], "code": "c", "iss": signin.AUTH, **change}
            with self.assertRaises(signin.SignInError):
                self.finish(back, browser)
        self.assertEqual(self.sent, [])


if __name__ == "__main__":
    unittest.main()
