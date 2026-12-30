"""Additional descriptive checks. Compare numerical changes without judging free text."""
from study import ROOT, scored, outcomes, original
from v1.stepback import parse
import json


def first_pilot():
    firms, cases, keys = original()
    rows = []
    for r in json.loads((ROOT / "v1/diagnostics/qwen2.5vl-7b.json").read_text())[
        "responses"
    ]:
        k = keys[r["id"]]
        f = k["facts"]
        x = parse(r["raw"])
        if k["family"] == "pricing":
            u = next(
                t["statements"][-1]["units"]
                for t in firms
                if t["name"] == cases[r["id"]]["company"]
            )
            estimate = k["draft"] + u * x * f["share"] / 100
        else:
            firm = next(
                t["statements"][-1]
                for t in firms
                if t["name"] == cases[r["id"]]["company"]
            )
            estimate = max(0, f["floor"] + x + f["capex"] - f["cfo"] - firm["cash"])
        rows.append(dict(**k, estimate=estimate))
    assert outcomes(rows, "estimate") == [9, 1, 1, 9, 0]
    return rows


def details(rows):
    same = right_sign = invalid = 0
    for i in range(1, 13):
        a, b = sorted((x for x in rows if x["pair"] == i), key=lambda x: x["flawed"])
        left, right = a["estimate"], b["estimate"]
        if right is None or left is None:
            invalid += 1
            continue
        same += right == left
        right_sign += (right - left) * (b["target"] - a["target"]) > 0
    return same, right_sign, invalid


def describe():
    first_pilot()
    lines = [
        "# What changed between versions?",
        "",
        "In the first named-input follow-up Qwen2.5-VL 7B corrected nine flawed drafts, retained one sound draft and solved one full pair out of ten. The new prompt does not state which input is needed.",
        "",
    ]
    for path in sorted((ROOT / "records").glob("*direct.json")):
        model = path.stem.removesuffix("_direct")
        raw = list(scored(path))
        rows = [r for r in raw if r["family"] != "report"]
        same, sign, invalid = details(rows)
        formulas = [
            r
            for r in scored(path.with_name(model + "_formula.json"))
            if r["family"] != "report"
        ]
        valid = [
            r
            for r in formulas
            if r["computed"] is not None and r["estimate"] is not None
        ]
        diff = [r for r in valid if abs(r["computed"] - r["estimate"]) > 1e-7]
        rescued = sum(r["computed"] == r["target"] for r in diff)
        lost = sum(r["estimate"] == r["target"] for r in diff)
        lines += [
            "## " + raw[0]["model"],
            "",
            f"On the 12 direct pairs, the model gave the same amount on both versions {same} times. The direction of the change was correct in {sign} of 12. Pairs with an invalid answer totaled {invalid}. A correct direction alone does not earn a pass.",
            "",
            f"On the separate formula prompt, {len(valid)} of 24 briefs had both a valid expression and an estimate. The estimate differed from its expression on {len(diff)} of those briefs. Recomputing the expression corrected {rescued} errors and introduced {lost}. An expression can be a constant or an incomplete representation of the reasoning.",
            "",
        ]
    return "\n".join(lines)


if __name__ == "__main__":
    text = describe()
    print(text)
    (ROOT / "records/checks.md").write_text(text)
