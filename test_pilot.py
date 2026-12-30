import unittest
import json
from collections import Counter
from cases import accounts, balanced, text_report, ROOT
from study import calculate, unpack, scored, outcomes, work


class Pilot(unittest.TestCase):
    def test_reports(self):
        # Independent reconciliation of all three statements and equity roll-forward.
        for col in (1, 2):
            income, bs, cf = ([r[col] for r in rows] for _, rows in accounts)
            self.assertEqual(income[0] - sum(income[1:4]), income[4])
            self.assertEqual(income[4] - income[5] - income[6], income[7])
            self.assertEqual(bs[4], sum(bs[:4]))
            self.assertEqual(bs[4], bs[-1])
            self.assertEqual(bs[4], sum(bs[5:9]))
            self.assertEqual(income[7], cf[0])
            self.assertEqual(sum(cf[:3]), cf[3])
            self.assertEqual(sum(cf[3:7]), cf[7])
            self.assertEqual(cf[7] + cf[8], cf[9])
            self.assertEqual(cf[9], bs[0])
        old = [r[1] for r in accounts[1][1]]
        self.assertEqual(old[0], cf[8])
        self.assertEqual(old[3] - cf[4] - cf[1], bs[3])
        self.assertEqual(sum(old[6:8]) + cf[5], sum(bs[6:8]))
        self.assertEqual(old[8] + cf[0] + cf[6], bs[8])
        self.assertEqual(old[1] + old[2] - old[5] - bs[1] - bs[2] + bs[5], cf[2])
        self.assertEqual(bs[6], 2800 + 1600)
        self.assertEqual(bs[7], 3200)

    def test_single_change(self):
        rows = balanced()
        self.assertEqual(26, len(rows))
        for i in range(1, 14):
            a, b = [r for r in rows.values() if r["pair"] == i]
            self.assertEqual(a["draft"], b["draft"])
            self.assertNotEqual(a["flawed"], b["flawed"])
            left, right = a["brief"].split(), b["brief"].split()
            self.assertEqual(len(left), len(right))
            self.assertEqual(1, sum(x != y for x, y in zip(left, right)))
        self.assertEqual(
            text_report(2027).replace("31 December 2027", "31 December 2026"),
            text_report(2026),
        )

    def test_balance(self):
        rows = list(balanced().values())
        for family in ["pricing", "liquidity"]:
            group = [r for r in rows if r["family"] == family]
            self.assertEqual(
                Counter(
                    (r["target"] > r["draft"]) - (r["target"] < r["draft"])
                    for r in group
                ),
                Counter({0: 6, 1: 3, -1: 3}),
            )
            self.assertTrue(all(r["target"] > 0 for r in group))

    def test_key(self):
        for seed in range(20):
            for r in balanced(seed).values():
                f = r["facts"]
                if r["family"] == "pricing":
                    inc = f["increases"]
                    med = sum(inc) - min(inc) - max(inc)
                    result = f["ebit"] - f["volume"] * (
                        f["own"] - med * f["share"] / 100
                    )
                elif r["family"] == "liquidity":
                    out = (
                        f["capex"]
                        + f["a"]
                        + f["reserve"]
                        + f["b"] * (f["year"] == 2026)
                    )
                    result = max(0, out - f["cash"] - f["cfo"])
                else:
                    due = 4400 if f["year"] == 2026 else 2800
                    result = due + 3000 + 300 + 900 - (1820 - 420 + 3800)
                    self.assertLessEqual(result, 4500)
                self.assertEqual(result, r["target"])
                self.assertEqual(result != r["draft"], r["flawed"])

    def test_safe_math(self):
        for bad in (
            "",
            None,
            "x + 1",
            "2**9999",
            "4//2",
            "99/0",
            "foo(3)",
            "1,000",
            "2" * 300,
        ):
            self.assertIsNone(calculate(bad))
        self.assertEqual(
            calculate("900 + 2800 - (1820 - 420 + 3800 - 3000 - 300)"), 1800
        )
        self.assertEqual(calculate("15 * .2 + 3"), 6)
        self.assertEqual(
            unpack('{"estimate":100,"expression":"1/0"}', "formula"), (100, None)
        )
        self.assertEqual(
            unpack('{"estimate":null,"expression":"3-1"}', "formula"), (None, 2)
        )

    def test_prompts(self):
        data = json.loads((ROOT / "cases/briefs.json").read_text())
        keys = json.loads((ROOT / "cases/key.json").read_text())
        for suite in ("direct", "formula"):
            for cid, p, k in work(suite):
                self.assertTrue(data[cid] in p)
                self.assertNotIn(k["hint"], p)
                self.assertNotIn(cid, p)
                self.assertEqual(
                    keys[cid], {a: b for a, b in k.items() if a != "brief"}
                )
        self.assertEqual(
            {i for i, _, _ in work("original")},
            set(json.loads((ROOT / "v1/data/briefs.json").read_text())),
        )

    def test_controls(self):
        rs = [r for r in balanced().values() if r["family"] != "report"]
        self.assertEqual(outcomes(rs, "draft"), [0, 12, 0, 0, 0])
        self.assertEqual(outcomes(rs, "target"), [12, 12, 12, 0, 0])

    def test_archive(self):
        paths = sorted((ROOT / "records").glob("*.json"))
        self.assertEqual(len(paths), 5)
        self.assertEqual(sum(len(list(scored(p))) for p in paths), 124)
        for p in paths:
            rec = json.loads(p.read_text())
            self.assertTrue(all(x["input_tokens"] < 4096 for x in rec["rows"]))


if __name__ == "__main__":
    unittest.main()
