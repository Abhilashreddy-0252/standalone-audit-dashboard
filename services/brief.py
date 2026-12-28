"""One-page report for a local review meeting, with no individual machine details."""

from collections import Counter, defaultdict
from io import BytesIO
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4


def brief(data, demo):
    out = BytesIO()
    c = Canvas(out, pagesize=A4)
    c.setTitle("Standalone Audit | Management brief")
    ink = "#112947"
    blue = "#1C60C7"
    teal = "#08756B"
    muted = "#516782"
    red = "#B6374B"

    def rect(x, y, w, h, color, r=0):
        c.setFillColor(HexColor(color))
        c.roundRect(x, 842 - y - h, w, h, r, fill=1, stroke=0)

    def label(x, y, value, size=10, color=ink, b=False, width=500, right=False):
        font = "Helvetica-Bold" if b else "Helvetica"
        c.setFont(font, size)
        c.setFillColor(HexColor(color))
        text = (
            str(value).replace("\n", " ").encode("cp1252", "replace").decode("cp1252")
        )
        while c.stringWidth(text, font, size) > width:
            text = text[:-4] + "..."
        (c.drawRightString if right else c.drawString)(x, 842 - y, text)

    rows = data["machines"]
    checks = data["review"]
    hits = [x for x in checks if x["priority"]]
    counts = Counter(x["change"] for x in checks)
    incomplete = data["distribution"].get("Incomplete", 0)
    rect(0, 0, 596, 131, ink)
    rect(38, 28, 26, 4, "#44DFBF")
    label(74, 34, "STANDALONE AUDIT    /    V3", 10, "#A3DFFF", True)
    label(
        555,
        34,
        "SYNTHETIC DATA" if demo else "IMPORTED DATA",
        10,
        "#67E6CE",
        True,
        right=True,
    )
    label(38, 79, "Audit management brief", 27, "#FFFFFF", True)
    latest = rows[0]["stamp"][:10] if rows else "No reports"
    label(
        39,
        108,
        f"Latest audit   {latest}      /      {data['audits']} reports on file      /      One latest report per computer",
        10,
        "#C6D9F3",
    )
    for i, (name, n, color) in enumerate(
        [
            ("Computers", len(rows), ink),
            ("Mean score", data["average"] if data["average"] != None else "-", blue),
            ("P1 findings", sum(x["priority"] == "P1" for x in hits), red),
            ("Incomplete", incomplete, ink),
        ]
    ):
        x = 38 + 132 * i
        rect(x, 151, 122, 68, "#EFF4FB", 7)
        label(x + 13, 173, name, 10, muted, True)
        label(x + 13, 204, n, 22, color, True)
    label(
        38,
        240,
        f"Scores use the original 17 checks. {len(rows)-incomplete} of {len(rows)} computers have a complete score.",
        10,
        muted,
    )
    label(38, 277, "Changes since each computer's previous audit", 14, ink, True)
    for i, k in enumerate(["New", "Repeat", "Cleared", "Unconfirmed", "Unknown"]):
        x = 38 + 105 * i
        label(x, 304, k, 10, muted, True)
        label(x, 329, counts[k], 19, teal if k == "Cleared" else ink, True)
    label(
        38,
        350,
        "Unconfirmed means no comparable prior result. Unknown means current evidence is insufficient.",
        9,
        muted,
    )
    label(38, 385, "Most frequent findings", 14, ink, True)
    label(555, 385, "AFFECTED COMPUTERS", 8, muted, True, right=True)
    for i, (name, n) in enumerate(Counter(x["title"] for x in hits).most_common(5)):
        y = 411 + i * 24
        label(38, y, name, 10, width=318)
        rect(369, y - 7, 147, 7, "#E2ECF9", 3)
        rect(369, y - 7, 147 * n / len(rows), 7, blue, 2)
        label(555, y, n, 10, ink, True, right=True)
    if not hits:
        label(38, 414, "No findings recorded in this selection.", 10, muted)
    label(38, 550, "Directorates with the most P1 findings", 14, ink, True)
    grouped = defaultdict(list)
    p1 = Counter(x["aid"] for x in hits if x["priority"] == "P1")
    for r in rows:
        grouped[r["unit"]].append(r)

    def total(unit):
        return sum(p1[r["id"]] for r in grouped[unit])

    for i, k in enumerate(["Directorate", "Computers", "Incomplete", "P1 findings"]):
        label([38, 355, 455, 555][i], 574, k, 9, muted, True, right=i > 0)
    for i, k in enumerate(sorted(grouped, key=lambda k: (-total(k), k))[:5]):
        y = 598 + i * 21
        rect(38, y - 15, 519, 20, "#F1F6FC" if i % 2 == 0 else "#FFFFFF")
        label(43, y, k, 10, width=216)
        for x, value in zip(
            [355, 455, 555],
            [len(grouped[k]), sum(r["score"] == None for r in grouped[k]), total(k)],
        ):
            label(x, y, value, 10, ink, True, right=True)
    rect(38, 702, 519, 73, "#E4F6F1", 6)
    label(51, 724, "Review decisions", 11, teal, True)
    unassigned = sum(x["priority"] == "P1" and not x["task"] for x in hits)
    label(
        51,
        744,
        f"Confirm owners for {unassigned} unassigned P1 findings. Request new evidence for incomplete reports.",
        10,
    )
    label(
        51,
        761,
        "Confirm exceptions before acting. A reviewer note does not change the recorded detection.",
        9,
        muted,
    )
    label(
        38,
        800,
        "Counts include 8 proposed checks. Priorities are illustrative. Cleared means a later reported pass.",
        9,
        muted,
    )
    label(38, 818, "Local prototype   /   For review only", 9, muted, True)
    label(555, 818, "01   /   01", 9, muted, True, right=True)
    c.showPage()
    c.save()
    out.seek(0)
    return out
