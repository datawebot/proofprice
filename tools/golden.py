"""Jalankan mesin Python atas tiap sampel, simpan hasilnya sebagai acuan.

    python tools/golden.py

Keluarannya dipakai untuk membuktikan port TypeScript menghasilkan angka
yang identik. Deterministik: kunci diurutkan, float dibulatkan ke 10 desimal
supaya beda presisi tampilan tidak dianggap beda hasil.
"""
import hashlib
import io
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from proofprice import pipeline

SAMPLES = "proofprice/samples"
OUT = "golden"


def clean(v):
    if isinstance(v, float):
        if v != v or v in (float("inf"), float("-inf")):
            return None
        return round(v, 10)
    if isinstance(v, dict):
        return {k: clean(v[k]) for k in sorted(v)}
    if isinstance(v, (list, tuple)):
        return [clean(x) for x in v]
    return v


# Baris tak-terharga hanya menyimpan field yang memang jadi kontraknya.
# Sisanya selalu null, jadi menyimpannya cuma menggemukkan fixture.
THIN = ("row_no", "item", "desc", "room", "qty", "lane", "reason", "query",
        "brand", "model", "own_price")


def slim(rows):
    out = []
    for r in rows:
        if r.get("rcv"):
            out.append(r)
        else:
            out.append({k: r.get(k) for k in THIN if r.get(k) is not None})
    return out


def main():
    os.makedirs(OUT, exist_ok=True)
    index = []
    for name in sorted(os.listdir(SAMPLES)):
        path = os.path.join(SAMPLES, name)
        stem = os.path.splitext(name)[0]
        try:
            profile, rows, calibration = pipeline.run(path)
            full = json.dumps(clean({"profile": profile, "rows": rows,
                                     "calibration": calibration}),
                              sort_keys=True, ensure_ascii=False)
            digest = hashlib.sha256(full.encode("utf-8")).hexdigest()
            data = clean({"profile": profile, "rows": slim(rows),
                          "calibration": calibration,
                          "sha256_keluaran_penuh": digest})
            dest = os.path.join(OUT, stem + ".json")
            io.open(dest, "w", encoding="utf-8", newline="\n").write(
                json.dumps(data, indent=1, sort_keys=True, ensure_ascii=False))
            priced = [r for r in rows if r.get("rcv")]
            rcv = sum(r.get("rcv") or 0 for r in rows)
            index.append({"sample": name, "rows": len(rows), "priced": len(priced),
                          "rcv_total": round(rcv, 2)})
            print("%-38s baris %5d  terharga %4d  RCV %12s"
                  % (name, len(rows), len(priced), format(rcv, ",.2f")))
        except Exception as e:
            print("%-38s GAGAL  %s" % (name, str(e)[:70]))
            index.append({"sample": name, "error": str(e)[:200]})
    io.open(os.path.join(OUT, "_index.json"), "w", encoding="utf-8", newline="\n").write(
        json.dumps(index, indent=1, sort_keys=True))
    print()
    print("acuan ditulis ke %s/" % OUT)


if __name__ == "__main__":
    main()
