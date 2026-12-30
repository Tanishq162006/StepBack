"""Exploratory rerun of the same two report prompts with an extended thinking budget."""
from study import ROOT, api, DIRECT, OPTIONS, work, parse
import json
import sys

FILE = ROOT / "cases" / "report-follow-up.json"
MODEL = "qwen3.5:9b"


def check():
    tasks = [x for x in work("direct") if x[2]["family"] == "report"]
    if "--run" in sys.argv:
        if FILE.exists():
            raise ValueError("Pass a new --output file for a fresh run")
        cfg = dict(
            model=MODEL,
            format=DIRECT,
            options=OPTIONS | {"num_predict": 2700},
            think=True,
            stream=False,
            keep_alive="2m",
        )
        digest = next(x["digest"] for x in api("tags")["models"] if x["name"] == MODEL)
        data = dict(
            digest=digest, config=cfg, ollama=api("version")["version"], rows=[]
        )
        for cid, message, _ in tasks:
            res = api(
                "chat", dict(**cfg, messages=[dict(role="user", content=message)])
            )
            data["rows"].append(
                dict(
                    id=cid,
                    prompt=message,
                    raw=res["message"]["content"],
                    stop=res.get("done_reason"),
                    tokens=res.get("eval_count"),
                )
            )
            print(
                "Saved final response",
                len(data["rows"]),
                res.get("done_reason"),
                flush=True,
            )
        FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    rows = json.loads(FILE.read_text())["rows"]
    assert len(rows) == len(tasks) == 2
    for (cid, message, k), r in zip(tasks, rows):
        assert (r["id"], r["prompt"]) == (cid, message)
        print(k["facts"]["year"], parse(r["raw"]), k["target"], r["stop"])


if __name__ == "__main__":
    if "--output" in sys.argv:
        from pathlib import Path

        FILE = Path(sys.argv[sys.argv.index("--output") + 1])
    check()
