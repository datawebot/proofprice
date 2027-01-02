"""Claims saved as a table in the visitor's datawebot account.

    python -m unittest discover tests
"""
import csv
import io
import json
import unittest
import urllib.parse
from unittest import mock

import openpyxl

from proofprice import claims

KEY = "dwb_test1234567890"


def rows():
    listing = {"title": "Sony 55in TV", "shop": "Best Buy", "url": "https://example.com/tv",
               "price": {"amount": 699.0}, "raw": "x" * 5000}
    return [
        {"row_no": 7, "room": "Living room", "item": "TV", "desc": "Sony Bravia 55", "qty": 1,
         "lane": "A", "band": {"low": 650, "mid": 699, "high": 749, "n": 3, "basis": "median of 3", "extra": "dropped"},
         "rcv_each": 699, "rcv": 699, "dep_fraction": 0.2, "acv": 559.2, "own_price": 800,
         "basis": "3 like-for-like listings", "confidence": "high", "as_of": "2026-12-02",
         "kept": [listing] * 3, "rejected": [{"result": listing, "why": "refurbished"}],
         "claimant_name": "must not be saved"},
        {"row_no": 8, "room": "Office", "item": "Cables", "desc": "assorted", "qty": 4,
         "lane": "D", "reason": "cannot assess: composite line", "kept": [], "rejected": []},
    ]


class Packing(unittest.TestCase):
    def test_keeps_the_table_and_drops_everything_else(self):
        report = claims.pack(rows(), {"note": "calibrated on 12 rows"}, "/tmp/x/Smith claim.xlsx")
        back, calibration, source = claims.unpack(report)
        self.assertEqual(source, "Smith claim.xlsx")
        self.assertEqual(calibration, {"note": "calibrated on 12 rows"})
        self.assertEqual([r["row_no"] for r in back], [7, 8])
        self.assertNotIn("claimant_name", back[0])
        self.assertNotIn("raw", back[0]["kept"][0])
        self.assertEqual(back[0]["band"], {"low": 650, "mid": 699, "high": 749, "n": 3, "basis": "median of 3"})
        self.assertEqual(back[1]["reason"], "cannot assess: composite line")

    def test_a_big_claim_is_compressed_and_one_too_big_is_refused(self):
        many = rows()[:1] * 2000
        self.assertLess(len(json.dumps(claims.pack(many, {}, "c.xlsx"))), claims.MAX_BYTES)
        with mock.patch.object(claims, "MAX_BYTES", 1000), self.assertRaises(claims.ClaimError):
            claims.pack(many, {}, "c.xlsx")

    def test_the_evidence_pack_and_csv_come_from_the_saved_table(self):
        back, calibration, source = claims.unpack(claims.pack(rows(), {}, "c.xlsx"))
        book = openpyxl.load_workbook(io.BytesIO(claims.evidence_pack(back, calibration, source)))
        self.assertEqual(book.sheetnames, ["Summary", "Items", "Sources", "Rejected"])
        self.assertEqual(book["Sources"].max_row, 4)   # header + 3 listings
        lines = list(csv.reader(io.StringIO(claims.items_csv(back).decode("utf-8-sig"))))
        self.assertEqual(lines[0][:3], ["Row", "Room / category", "Item"])
        self.assertEqual([l[0] for l in lines[1:]], ["7", "8"])

    def test_totals(self):
        t = claims.totals(rows())
        self.assertEqual((t["rows"], t["priced"], t["refused"], t["rcv"], t["claimed"]), (2, 1, 1, 699, 800))


class Account(unittest.TestCase):
    def setUp(self):
        self.calls, self.store = [], {}

    def api(self, status=None):
        def answer(request, timeout):
            url, method = request.full_url, request.get_method()
            body = json.loads(request.data) if request.data else None
            self.calls.append((method, url, request.get_header("Authorization"), body))
            if status:
                raise claims.urllib.error.HTTPError(url, status, "x", {}, io.BytesIO(b"{}"))
            path = urllib.parse.urlparse(url).path.rsplit("/v1/app-reports", 1)[1]
            if method == "POST" and not path:
                self.store["11111111-1111-4111-8111-111111111111"] = {**body, "created_at": "2027-01-02T00:00:00Z",
                                                                      "expires_at": "2027-04-02T00:00:00Z"}
                out, code = {"id": "11111111-1111-4111-8111-111111111111"}, 201
            elif path.endswith("/delete"):
                self.store.pop(path.split("/")[1], None)
                out, code = {"deleted": True}, 200
            elif path:
                out, code = self.store[path.strip("/")], 200
            else:
                out, code = {"reports": [{k: v for k, v in r.items() if k != "report"} for r in self.store.values()],
                             "next_cursor": None}, 200
            response = io.BytesIO(json.dumps(out).encode())
            response.status = code
            return response
        return mock.patch("urllib.request.urlopen", answer)

    def test_save_list_open_delete(self):
        with self.api():
            claim_id = claims.save(KEY, "Smith fire", rows(), {}, "smith.xlsx")
            method, url, auth, body = self.calls[0]
            self.assertEqual((method, url, auth), ("POST", claims.REPORTS, "Bearer " + KEY))
            self.assertEqual((body["app"], body["title"], body["summary"]["priced"]), ("proofprice", "Smith fire", 1))
            listed, _ = claims.list_claims(KEY)
            self.assertIn("app=proofprice", self.calls[1][1])
            self.assertEqual(listed[0]["title"], "Smith fire")
            opened = claims.get_claim(KEY, claim_id)
            self.assertEqual([r["row_no"] for r in opened["rows"]], [7, 8])
            claims.delete_claim(KEY, claim_id)
            self.assertEqual(self.calls[-1][0], "POST")
            self.assertTrue(self.calls[-1][1].endswith("/%s/delete" % claim_id))

    def test_errors_are_said_plainly(self):
        for status, words in ((401, "sign-in has ended"), (503, "aren't available"), (500, "Couldn't reach")):
            with self.api(status), self.assertRaises(claims.ClaimError) as seen:
                claims.list_claims(KEY)
            self.assertIn(words, str(seen.exception))

    def test_a_bad_id_never_reaches_datawebot(self):
        with self.api(), self.assertRaises(claims.ClaimError):
            claims.get_claim(KEY, "../../v1/account")
        self.assertEqual(self.calls, [])


if __name__ == "__main__":
    unittest.main()
