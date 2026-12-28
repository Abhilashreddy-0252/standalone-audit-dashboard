import csv, io
from datetime import date
from xml.sax.saxutils import escape
from flask import abort, send_file
from docx import Document
from openpyxl import Workbook
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    LongTable,
    TableStyle,
)
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.pagesizes import A4, landscape
import db as d
from repositories.audits import inventory, detail, overview
from sqlalchemy import select


def cell(x):
    s = str(x if x is not None else "N/A")
    return "'" + s if s.lstrip().startswith(("=", "+", "-", "@")) else s


def generate(c, b, demo, user, letter):
    kind = "Letter" if letter else b.get("kind", "Inventory")
    fmt = b.get("format", "pdf")
    if fmt not in (["docx", "pdf"] if letter else ["xlsx", "csv", "pdf"]):
        abort(400)
    cfg = d.policy(c)
    org = cfg["organization"]
    aid = b.get("audit")
    unit = str(b.get("unit", ""))
    heading = (
        org
        + "  /  "
        + str(date.today())
        + "  /  "
        + ("Sample data" if demo else "Imported data")
    )
    lines = []
    if kind in ("Individual", "Letter"):
        if type(aid) != int or aid <= 0:
            abort(400)
        x = detail(c, aid)
        if not x or x["demo"] != demo:
            abort(404)
        heading += f"  /  {x['unit']}  /  {x['hostname']}  /  {x['stamp']}"
        if letter:
            if x["checks"]["phone_180"]["result"] != "hit":
                abort(400)
            text = str(b.get("text", "")).strip()
            ref = str(b.get("reference", "")).strip()
            if not text or not ref or len(text) > 4000 or len(ref) > 80:
                abort(400)
            title = "Smartphone connection review"
            lines = [
                "Reference " + ref,
                "To the head of " + x["unit"],
                "System " + x["hostname"] + "   |   Serial " + x["serial"],
                "Audit date " + x["stamp"],
                x["checks"]["phone_180"]["evidence"],
                text,
                "Authorized signatory",
            ]
            rows = []
        else:
            title = f"Individual audit  /  {x['risk']}  /  Score {cell(x['score'])}  /  {x['coverage']}/17 evaluated"
            rows = [["Check", "Weight", "State", "Evidence"]] + [
                [k, v["weight"], v["state"], v["evidence"][:460]]
                for k, v in x["checks"].items()
            ]
            rows.extend(
                [
                    [x["indicator_names"][k], "Unscored", v["result"], v["evidence"]]
                    for k, v in x["extra"].items()
                ]
            )
    elif kind == "Review queue":
        summary = overview(c, demo)
        selected = {
            r["id"]: r for r in summary["machines"] if not unit or r["unit"] == unit
        }
        title = "Review queue  /  " + (unit or "All directorates")
        rows = [
            [
                "Computer",
                "Directorate",
                "Check",
                "Type",
                "Change",
                "Priority",
                "Owner",
                "Due",
                "Stage",
            ]
        ]
        for item in summary["review"]:
            if item["aid"] not in selected:
                continue
            r = selected[item["aid"]]
            task = item["task"] or {}
            rows.append(
                [
                    r["hostname"],
                    r["unit"],
                    item["title"],
                    "Proposed" if item["extra"] else "Scored",
                    item["change"],
                    item["priority"] or "-",
                    task.get("owner", "-"),
                    task.get("due", "-"),
                    task.get("stage", "Unassigned" if item["priority"] else "-"),
                ]
            )
    else:
        data = inventory(c, demo, include_checks=kind == "Findings")
        if kind != "History":
            data = list({x["machine_id"]: x for x in reversed(data)}.values())
        if unit:
            data = [x for x in data if x["unit"] == unit]
        if kind == "Directorate" and not unit:
            abort(400, "Select a directorate.")
        if kind in ("History", "Inventory", "Directorate"):
            rows = [
                ["Computer", "Directorate", "Audit date", "Score", "Risk", "Coverage"]
            ] + [
                [
                    x["hostname"],
                    x["unit"],
                    x["stamp"],
                    x["score"],
                    x["risk"],
                    str(x["coverage"]) + "/17",
                ]
                for x in data
            ]
        elif kind == "Findings":
            rows = [["Computer", "Directorate", "Date", "Check", "State"]] + [
                [x["hostname"], x["unit"], x["stamp"], k, v["state"]]
                for x in data
                for k, v in x["checks"].items()
                if v["result"] == "hit"
            ]
        elif kind == "Resolutions":
            rows = [["Computer", "Check", "Updated", "User", "Action", "Note"]]
            h = d.history.c
            names = {x["id"]: x["hostname"] for x in data}
            q = (
                select(
                    d.findings.c.audit_id,
                    d.params.c.code,
                    h.stamp,
                    d.users.c.name,
                    h.resolved,
                    h.note,
                )
                .select_from(d.history.join(d.users).join(d.findings).join(d.params))
                .where(d.findings.c.audit_id.in_(names.keys()))
                .order_by(h.id.desc())
            )
            for event in c.execute(q):
                rows.append(
                    [
                        names[event.audit_id],
                        event.code,
                        event.stamp,
                        event.name,
                        "Resolved" if event.resolved else "Reopened",
                        event.note[:300],
                    ]
                )
        else:
            abort(400)
        title = f"{kind}  /  {unit or 'All directorates'}  /  {len(data)} audits  /  {len(rows)-1} rows"
    buf = io.BytesIO()
    if fmt == "pdf":
        page = A4 if letter else landscape(A4)
        pdf = SimpleDocTemplate(
            buf,
            pagesize=page,
            leftMargin=40,
            rightMargin=40,
            topMargin=45,
            bottomMargin=45,
        )
        styles = getSampleStyleSheet()

        def p(t, style="BodyText"):
            return Paragraph(
                escape(str(t if t is not None else "N/A")).replace("\n", "<br/>"),
                styles[style],
            )

        story = [p(title, "Heading1"), p(heading), Spacer(1, 22)]
        for line in lines:
            story.extend([p(line), Spacer(1, 12)])
        if rows:
            table = LongTable(
                [[p(x) for x in row] for row in rows],
                repeatRows=1,
                colWidths=(
                    [160, 65, 85, 430]
                    if kind == "Individual"
                    else (
                        [82, 97, 148, 65, 80, 55, 71, 70, 72]
                        if kind == "Review queue"
                        else [740 / len(rows[0])] * len(rows[0])
                    )
                ),
            )
            table.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#CDE3FA")),
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                        (
                            "ROWBACKGROUNDS",
                            (0, 1),
                            (-1, -1),
                            [colors.white, colors.HexColor("#F3F6FA")],
                        ),
                    ]
                )
            )
            story.append(table)

        def footer(canvas, doc):
            canvas.drawString(40, 22, "Standalone Audit   /   " + str(doc.page))

        pdf.build(story, onFirstPage=footer, onLaterPages=footer)
    elif fmt == "docx":
        doc = Document()
        doc.add_heading(title, 0)
        for line in [heading] + lines:
            doc.add_paragraph(line)
        doc.save(buf)
    else:
        sheet = [[cell(x) for x in row] for row in [[title], [heading]] + rows]
        if fmt == "xlsx":
            wb = Workbook()
            for row in sheet:
                wb.active.append(row)
            wb.active.freeze_panes = "A4"
            for col in "ABCDEFGHI"[: len(rows[0])]:
                wb.active.column_dimensions[col].width = 30
            if kind == "Review queue":
                wb.active.auto_filter.ref = "A3:I" + str(len(sheet))
                wb.active.column_dimensions["C"].width = 55
            wb.save(buf)
        else:
            out = io.StringIO()
            csv.writer(out).writerows(sheet)
            buf.write(out.getvalue().encode("utf-8-sig"))
    buf.seek(0)
    c.execute(
        d.exports["letters" if letter else "reports"]
        .insert()
        .values(
            user_id=user.id,
            stamp=d.now(),
            options=dict(kind=kind, format=fmt, unit=unit, audit=aid, demo=demo),
        )
    )
    return send_file(buf, as_attachment=True, download_name=f"Audit-{kind}.{fmt}")
