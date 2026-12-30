"""Assemble the two-page case and a single answer sheet from the verified run logs."""
from io import BytesIO
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph
from pypdf import PdfReader, PdfWriter
import sys
from study import ROOT, scored, outcomes, parse
import json
from pathlib import Path


def write(output):
    buf = BytesIO()
    c = Canvas(buf, pagesize=(612, 792))
    c.setFont("Helvetica", 9)
    c.drawString(60, 748, "STEPBACK     /     ANSWER KEY")
    c.drawRightString(552, 748, "LOCAL PILOT")
    c.setLineWidth(0.5)
    c.line(60, 738, 552, 738)
    c.line(60, 48, 552, 48)
    c.drawString(60, 31, "Birch Quay Packaging     /     Supplementary material")
    c.drawRightString(552, 31, "3")
    y = 718

    def line(text, font="Times-Roman", sz=12, lead=16, after=10):
        nonlocal y
        p = Paragraph(
            text, ParagraphStyle("p", fontName=font, fontSize=sz, leading=lead)
        )
        y -= p.wrap(492, 740)[1]
        p.drawOn(c, 60, y)
        y -= after

    def heading(text):
        line(text, "Times-Bold", 14, 18, 5)

    def grid(head, body, positions):
        nonlocal y
        for i, row in enumerate([head] + body):
            y -= 13
            c.setFont("Helvetica-Bold" if not i else "Helvetica", 10.4)
            for j, (x, t) in enumerate(zip(positions, row)):
                (c.drawString if not j else c.drawRightString)(x, y, str(t))
            c.setLineWidth(0.3 if i else 0.6)
            c.line(60, y - 5, 552, y - 5)
            y -= 6
        y -= 10

    line("What changes the forecast?", "Times-Bold", 21, 26)
    line(
        "The report on the previous two pages is version A. For version B, change one date in note 3. The amended loan B falls due on 31 December 2026 instead of 31 December 2027. All other facts, including the year-end accounts and the draft forecast, stay the same."
    )
    heading("How much can the company repay from cash?")
    line(
        "The balance sheet includes $420,000 in escrow. That leaves $1.4 million available at the start of the year. Add $3.8 million from operations, then deduct $3 million for equipment, $300,000 for dividends and $900,000 for the minimum reserve. The company can use $1 million to repay principal."
    )
    grid(
        ["Amounts in $000", "Version A", "Version B"],
        [
            ["Principal due on loan A", "2,800", "2,800"],
            ["Principal due on loan B in 2026", "0", "1,600"],
            ["Less cash available for principal", "(1,000)", "(1,000)"],
            ["Minimum draw", "1,800", "3,400"],
            ["Decision on the draft", "Reduce by 1,600", "Keep 3,400"],
        ],
        [60, 415, 552],
    )
    heading("What the models estimated")
    direct = []
    main = []
    for path in sorted((ROOT / "records").glob("*.json")):
        rows = list(scored(path))
        model = rows[0]["model"]
        name = {"qwen2.5vl:7b": "Qwen2.5-VL 7B", "qwen3.5:9b": "Qwen3.5 9B"}[model]
        suite = rows[0]["suite"]
        if suite == "original":
            continue
        versions = sorted(
            [r for r in rows if r["family"] == "report"],
            key=lambda x: -x["facts"]["year"],
        )
        briefs = [r for r in rows if r["family"] != "report"]
        field = "estimate" if suite == "direct" else "computed"
        label = name + (
            " direct" if suite == "direct" else " formula evaluated by Python"
        )

        def amount(x):
            return f"{x:,.3f}".rstrip("0").rstrip(".") if x is not None else "No answer"

        direct.append([label] + [amount(r[field]) for r in versions])
        main.append([label] + [f"{x}/12" for x in outcomes(briefs, field)[:3]])
    follow = json.loads((ROOT / "cases/report-follow-up.json").read_text())["rows"]
    assert len(follow) == 2 and "December 2027" in follow[0]["prompt"]
    direct.append(
        ["Qwen3.5 9B extended reasoning"] + [amount(parse(r["raw"])) for r in follow]
    )
    grid(["Report forecasts in $000", "Version A", "Version B"], direct, [60, 415, 552])
    heading("The separate test on twelve short pairs")
    grid(["Method", "Fixed", "Kept", "Both"], main, [60, 416, 486, 552])
    line(
        "Fixed and Kept count correct revisions and correct drafts left alone. Both requires both answers. Each version ran once per setting as text. Python evaluated formulas from a separate prompt. Eleven of the 24 Qwen3.5 formulas used unsupported notation and failed that check. Both extended runs stopped at the 2,700-token limit without an answer. No model was trained.",
        sz=10.9,
        lead=14,
    )
    print("Answer sheet bottom", y)
    assert y >= 45
    c.showPage()
    c.save()
    writer = PdfWriter()
    writer.append(PdfReader(ROOT / "cases/Birch-Quay-A.pdf"))
    writer.append(PdfReader(buf))
    writer.add_metadata(
        {
            "/Title": "StepBack | Birch Quay case and pilot findings",
            "/Author": "Tanishq Jain",
        }
    )
    writer.write(output)


if __name__ == "__main__":
    write(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "Birch-Quay-pilot.pdf")
