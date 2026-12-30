"""Render the two matched annual report excerpts from the exact model input blocks."""
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph
from reportlab.lib.colors import HexColor
from xml.sax.saxutils import escape
from cases import ROOT, accounts, report


def draw(year, file, only=None):
    c = Canvas(str(file), pagesize=(612, 792))
    c.setTitle("Birch Quay Packaging | Annual report extract")
    c.setAuthor("StepBack")
    dark = HexColor("#191919")
    mid = HexColor("#494949")
    light = HexColor("#cccccc")
    for i, page in enumerate(report(year), 1):
        if only and i != only:
            continue
        c.setFillColor(mid)
        c.setFont("Helvetica", 9)
        c.drawString(60, 748, "STEPBACK     /     FICTIONAL COMPANY")
        c.drawRightString(552, 748, "31 DECEMBER 2025")
        c.setLineWidth(0.5)
        c.setStrokeColor(mid)
        c.line(60, 738, 552, 738)
        c.line(60, 48, 552, 48)
        c.drawString(
            60, 31, "Birch Quay Packaging     /     Unaudited financial information"
        )
        c.drawRightString(552, 31, str(i))
        y = 720
        for kind, val in page:
            if kind == "table":
                title, rows = accounts[val]
                y -= 17
                c.setFont("Times-Bold", 13)
                c.setFillColor(dark)
                c.drawString(60, y, title)
                c.setFont("Helvetica-Bold", 9.5)
                for xx, yr in ((465, "2024"), (552, "2025")):
                    c.drawRightString(xx, y, yr)
                y -= 6
                c.setStrokeColor(mid)
                c.line(60, y, 552, y)
                for label, x, z in rows:
                    y -= 21 if i == 1 else 17
                    bold = label.startswith(
                        (
                            "Total",
                            "Operating profit",
                            "Cash from operations",
                            "Net income",
                            "Net change",
                            "Closing",
                        )
                    )
                    c.setFont(
                        "Helvetica-Bold" if bold else "Helvetica",
                        11 if i == 1 else 10.5,
                    )
                    c.drawString(60, y, label)
                    c.drawRightString(465, y, f"{x:,}")
                    c.drawRightString(552, y, f"{z:,}")
                    c.setStrokeColor(light)
                    c.line(60, y - 4, 552, y - 4)
                y -= 16
                continue
            face, sz, lead, top, after = {
                "title": ("Times-Bold", 21, 25, 0, 6),
                "sub": ("Times-Italic", 13, 16, 0, 11),
                "p": ("Times-Roman", 12, 15.5, 0, 8),
                "h": ("Times-Bold", 13, 16, 5, 4),
            }[kind]
            par = Paragraph(
                escape(val),
                ParagraphStyle(
                    "t", fontName=face, fontSize=sz, leading=lead, textColor=dark
                ),
            )
            y -= par.wrap(492, 720)[1] + top
            par.drawOn(c, 60, y)
            y -= after
        print(file.name, i, y)
        if y < 48:
            raise ValueError("Page overflow")
        c.showPage()
    c.save()


if __name__ == "__main__":
    for version, year in [("A", 2027), ("B", 2026)]:
        draw(year, ROOT / "cases" / f"Birch-Quay-{version}.pdf")
