"""Write a self-contained local case viewer that includes the graded responses."""
import json
from cases import ROOT, balanced
from study import scored, outcomes, parse


def build(folder):
    rows = balanced()
    totals = []
    for row in rows.values():
        row["answers"] = []
    for path in sorted(folder.glob("*.json")):
        results = list(scored(path))
        model = results[0]["model"]
        suite = results[0]["suite"]
        if suite == "original":
            continue
        for r in results:
            try:
                content = json.loads(r["raw"])
                detail = (
                    content["reason"] if suite == "direct" else content["expression"]
                )
            except (ValueError, KeyError, TypeError):
                detail = r["raw"]
            rows[r["case"]]["answers"].append(
                dict(
                    model=model,
                    method=suite,
                    estimate=r["estimate"],
                    computed=r["computed"],
                    detail=detail,
                )
            )
        main = [r for r in results if r["family"] != "report"]
        for field in ["estimate", "computed"] if suite == "formula" else ["estimate"]:
            name = (
                "Direct"
                if suite == "direct"
                else ("Python" if field == "computed" else "Formula")
            )
            totals.append([model, name, *outcomes(main, field)[:3]])
    for r in json.loads((ROOT / "cases/report-follow-up.json").read_text())["rows"]:
        x = parse(r["raw"])
        detail = (
            json.loads(r["raw"])["reason"]
            if x is not None
            else "No valid final response"
        )
        rows[r["id"]]["answers"].append(
            dict(
                model="qwen3.5:9b",
                method="extended",
                estimate=x,
                computed=None,
                detail=detail,
            )
        )
    data = json.dumps(dict(rows=rows, totals=totals), ensure_ascii=False).replace(
        "<", r"\u003c"
    )
    page = (ROOT / "viewer.html").read_text().replace("/*BUNDLE*/", data)
    (ROOT / "StepBack.html").write_text(page)


if __name__ == "__main__":
    build(ROOT / "records")
