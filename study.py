"""Run local blind forecasts or verify and score saved answers. No external API."""
import argparse
import ast
from decimal import Decimal
import json
import math
from pathlib import Path
import random
import re
from urllib.request import build_opener, ProxyHandler, Request

from cases import ROOT, balanced, original
from v1.stepback import parse, prompt as original_prompt

OPTIONS = dict(seed=2027, temperature=0, num_predict=240, num_ctx=4096)
DIRECT = dict(
    type="object",
    properties=dict(reason=dict(type="string"), estimate=dict(type="number")),
    required=["reason", "estimate"],
)
CALC = dict(
    type="object",
    properties=dict(expression=dict(type="string"), estimate=dict(type="number")),
    required=["expression", "estimate"],
)
EXPR = """Return only JSON. In "expression" write a single numeric arithmetic expression for the forecast in thousands using numbers and + - * / ( ) only. Substitute the relevant amounts and resolve any dates, medians or minimums yourself. In "estimate" give your numerical result in thousands of dollars."""


def calculate(formula):
    """Only numeric literals, signs and four arithmetic operators. No code execution."""
    if (
        not isinstance(formula, str)
        or len(formula) > 180
        or not re.fullmatch(r"[0-9 +*/().-]+", formula)
    ):
        return None

    def walk(t):
        if (
            isinstance(t, ast.Constant)
            and type(t.value) in (int, float)
            and abs(t.value) < 1e9
        ):
            return Decimal(str(t.value))
        if isinstance(t, ast.UnaryOp):
            if isinstance(t.op, ast.USub):
                return -walk(t.operand)
            if isinstance(t.op, ast.UAdd):
                return walk(t.operand)
        if isinstance(t, ast.BinOp):
            x, y = walk(t.left), walk(t.right)
            if isinstance(t.op, ast.Add):
                return x + y
            if isinstance(t.op, ast.Sub):
                return x - y
            if isinstance(t.op, ast.Mult):
                return x * y
            if isinstance(t.op, ast.Div):
                return x / y
        raise ValueError

    try:
        v = float(walk(ast.parse(formula.strip(), mode="eval").body))
        return v if math.isfinite(v) else None
    except (SyntaxError, ValueError, ArithmeticError, RecursionError):
        return None


def work(suite):
    if suite == "original":
        _, cases, keys = original()
        return [(i, original_prompt(cases[i]["brief"]), keys[i]) for i in sorted(cases)]
    rows = balanced()
    items = []
    for i, k in sorted(rows.items()):
        p = original_prompt(k["brief"])
        if suite == "formula":
            p = p.split("Return only JSON")[0] + EXPR
        items.append((i, p, k))
    random.Random(719).shuffle(items)
    return items


def api(endpoint, payload=None):
    # Send prompts to the local process only, bypassing proxy environment configuration.
    req = Request(
        "http://127.0.0.1:11434/api/" + endpoint,
        data=json.dumps(payload).encode() if payload else None,
        headers={"Content-Type": "application/json"},
    )
    with build_opener(ProxyHandler({})).open(req, timeout=360) as res:
        return json.load(res)


def run(folder, model, suite):
    if not re.fullmatch("[a-zA-Z0-9._:-]+", model):
        raise ValueError(model)
    folder.mkdir(exist_ok=True, parents=True)
    path = folder / (model.replace(":", "-") + "_" + suite + ".json")
    local = next(x for x in api("tags")["models"] if x["name"] == model)
    extra = {"think": False} if model.startswith("qwen3") else {}
    config = dict(
        model=model,
        format=CALC if suite == "formula" else DIRECT,
        options=OPTIONS,
        stream=False,
        keep_alive="2m",
        **extra
    )
    meta = dict(
        digest=local["digest"],
        ollama=api("version")["version"],
        suite=suite,
        config=config,
    )
    record = json.loads(path.read_text()) if path.exists() else dict(meta=meta, rows=[])
    if meta != record["meta"]:
        raise ValueError("Settings changed. Use a new folder.")
    tasks = work(suite)
    for j, (cid, p, _) in enumerate(tasks):
        if j < len(record["rows"]):
            saved = record["rows"][j]
            if (saved["id"], saved["prompt"]) != (cid, p):
                raise ValueError("Input changed")
            continue
        r = api("chat", dict(**config, messages=[dict(role="user", content=p)]))
        row = dict(
            id=cid,
            prompt=p,
            raw=r["message"]["content"],
            stop=r.get("done_reason"),
            input_tokens=r.get("prompt_eval_count"),
            output_tokens=r.get("eval_count"),
        )
        record["rows"].append(row)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n")
        tmp.replace(path)
        print(model, suite, j + 1, len(tasks), row["stop"], flush=True)


def unpack(raw, suite):
    if suite != "formula":
        return parse(raw), None
    try:
        obj = json.loads(raw)
        x = obj.get("estimate")
        return (
            x if type(x) in (float, int) and math.isfinite(x) else None,
            calculate(obj.get("expression")),
        )
    except (ValueError, TypeError, AttributeError, OverflowError):
        return None, None


def scored(path):
    rec = json.loads(path.read_text())
    suite = rec["meta"]["suite"]
    tasks = work(suite)
    if len(rec["rows"]) != len(tasks):
        raise ValueError("Incomplete run " + path.name)
    for (cid, p, k), r in zip(tasks, rec["rows"]):
        if (cid, p) != (r["id"], r["prompt"]):
            raise ValueError("Prompt mismatch")
        est, calc = unpack(r["raw"], suite)
        yield dict(
            model=rec["meta"]["config"]["model"],
            suite=suite,
            case=cid,
            raw=r["raw"],
            estimate=est,
            computed=calc,
            **k
        )


def outcomes(rows, field):
    def good(r):
        return r[field] == r["target"]

    fixed = {r["pair"] for r in rows if r["flawed"] and good(r)}
    kept = {r["pair"] for r in rows if not r["flawed"] and good(r)}
    return [
        len(fixed),
        len(kept),
        len(fixed & kept),
        sum(r[field] is not None and not r["flawed"] and not good(r) for r in rows),
        sum(r[field] is None for r in rows),
    ]


def summary(folder):
    report = [
        "# StepBack results",
        "",
        "Counts use one call per version per prompt. Both means the two forecasts in a pair are correct. False alarms count valid changes to a correct draft. Invalid answers fail separately. Formula and Python rows reuse the same calls.",
        "",
        "| Model | Cases | Method | Pairs | Fixed | Kept | Both | False alarms | Invalid outputs |",
        "|---|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    for path in sorted(folder.glob("*.json")):
        rows = list(scored(path))
        model = rows[0]["model"]
        suite = rows[0]["suite"]
        groups = (
            ["original"]
            if suite == "original"
            else ["revised", "pricing", "liquidity", "report"]
        )
        for group in groups:
            chosen = [
                r
                for r in rows
                if group == "original"
                or (group == "revised" and r["family"] != "report")
                or r["family"] == group
            ]
            for f in ["estimate", "computed"] if suite == "formula" else ["estimate"]:
                label = (
                    "Direct"
                    if suite != "formula"
                    else ("Python" if f == "computed" else "Formula prompt")
                )
                vals = [model, group, label, len(chosen) // 2] + outcomes(chosen, f)
                report.append("| " + " | ".join(map(str, vals)) + " |")
    txt = "\n".join(report) + "\n"
    (folder / "summary.md").write_text(txt)
    print(txt)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--model")
    parser.add_argument("--folder", type=Path, default=ROOT / "records")
    parser.add_argument(
        "--suites",
        nargs="+",
        choices=["original", "direct", "formula"],
        default=["direct", "original", "formula"],
    )
    args = parser.parse_args()
    if args.model:
        for suite in args.suites:
            run(args.folder, args.model, suite)
    else:
        summary(args.folder)
