from flask import Blueprint, request, current_app as app, abort, jsonify
from flask_login import current_user as user
from sqlalchemy import select
from werkzeug.security import generate_password_hash
from pathlib import PurePosixPath
import csv
from datetime import date
from repositories.audits import overview
from services.review import STAGES
from services.brief import brief
from flask import send_file

import db as d
from repositories.audits import inventory, detail, directory, parameters, save
from services.parser import parse
from services.reports import generate

api = Blueprint("audit", __name__)


def permit(admin=False):
    if user.role == "Viewer" or (admin and user.role != "Administrator"):
        abort(403)


def body():
    obj = request.get_json()
    if not isinstance(obj, dict):
        abort(400)
    return obj


def sample():
    return request.args.get("demo") == "1"


@api.get("/dashboard")
@api.get("/machines")
@api.get("/posture")
def dashboard():
    with app.engine.connect() as c:
        return jsonify(overview(c, sample()))


@api.post("/brief")
def summary_pdf():
    with app.engine.begin() as c:
        doc = brief(overview(c, sample()), sample())
        d.log(c, user.name, "Brief", dict(sample=sample()))
        return send_file(
            doc,
            mimetype="application/pdf",
            as_attachment=True,
            download_name="Audit-Brief.pdf",
        )


@api.post("/actions")
def track():
    permit()
    data = body()
    aid = data.get("aid")
    values = {}
    for key, limit in dict(code=128, owner=80, due=10, stage=40, note=800).items():
        value = data.get(key)
        if not isinstance(value, str) or not 0 < len(value.strip()) <= limit:
            abort(400, "Invalid " + key)
        values[key] = value.strip()
    if type(aid) != int or values["stage"] not in STAGES:
        abort(400, "Invalid action.")
    try:
        if date.fromisoformat(values["due"]).isoformat() != values["due"]:
            raise ValueError
    except ValueError:
        abort(400, "Enter a valid due date.")
    with app.engine.begin() as c:
        a = d.audits.c
        row = c.execute(select(d.audits).where(a.id == aid, a.demo == sample())).first()
        if not row:
            abort(404)
        newest = c.scalar(
            select(a.id)
            .where(a.machine_id == row.machine_id)
            .order_by(a.stamp.desc(), a.id.desc())
            .limit(1)
        )
        if newest != aid:
            abort(409, "A newer report is available. Refresh and retry.")
        code = values["code"]
        extras = (
            c.scalar(select(d.extended.c.checks).where(d.extended.c.audit_id == aid))
            or {}
        )
        result = extras.get(code, {}).get("result") or c.scalar(
            select(d.findings.c.result)
            .join(d.params)
            .where(d.findings.c.audit_id == aid, d.params.c.code == code)
        )
        if result != "hit":
            abort(400, "Only detected findings can be assigned.")
        c.execute(
            d.tasks.insert().values(
                audit_id=aid, actor=user.name, stamp=d.now(), **values
            )
        )
        d.log(c, user.name, "Action", dict(audit=aid, code=code, stage=values["stage"]))
    return jsonify(saved=True)


@api.get("/machines/<int:mid>")
@api.get("/audit-history/<int:mid>")
def machine(mid):
    with app.engine.connect() as c:
        return jsonify(inventory(c, mid=mid) or abort(404))


@api.get("/report/<int:aid>")
def report(aid):
    with app.engine.connect() as c:
        return jsonify(detail(c, aid) or abort(404))


@api.post("/upload")
@api.post("/upload-csv")
def upload():
    permit()
    kind = "CSV" if request.path.endswith("csv") else "JSON"
    groups = {}
    for i, f in enumerate(request.files.getlist("files")):
        path = PurePosixPath(f.filename.replace("\\", "/"))
        groups.setdefault(str(path.parent) if kind == "CSV" else i, []).append(
            (path.name, f.read())
        )
    if not groups:
        abort(400, "Select audit files.")
    results = []
    for group, parts in groups.items():
        label = parts[0][0] if kind == "JSON" else f"{group} ({len(parts)} CSV files)"
        try:
            parsed = parse(parts, kind, request.form.get("audit_date", ""))
            with app.engine.begin() as c:
                if request.form.get("preview") == "1":
                    result = dict(
                        status="preview",
                        sections=list(parsed[0]["tables"]),
                        **parsed[1],
                    )
                else:
                    result = save(
                        c, parsed, label, request.form.get("directorate", ""), user.name
                    )
        except (
            ValueError,
            TypeError,
            AttributeError,
            IndexError,
            RecursionError,
            csv.Error,
            OverflowError,
        ) as exc:
            result = dict(
                status="failed",
                message=(
                    str(exc)[:180]
                    if type(exc) == ValueError
                    else "Invalid file data or encoding."
                ),
            )
        results.append(dict(file=label, **result))
    return jsonify(results=results)


@api.route("/resolutions", methods=["GET", "POST"])
def resolve():
    f, r, h = d.findings.c, d.res.c, d.history.c
    with app.engine.begin() as c:
        if request.method == "GET":
            return jsonify(
                [
                    dict(x._mapping)
                    for x in c.execute(
                        select(
                            h.stamp,
                            h.resolved,
                            h.note,
                            d.users.c.name,
                            f.audit_id,
                            d.audits.c.hostname,
                            d.params.c.code,
                        )
                        .select_from(
                            d.history.join(d.users)
                            .join(d.findings)
                            .join(d.params)
                            .join(d.audits)
                        )
                        .where(d.audits.c.demo == sample())
                        .order_by(h.id.desc())
                    )
                ]
            )
        permit()
        b = body()
        note = str(b.get("note", "")).strip()
        key = b.get("finding_id")
        state = b.get("resolved")
        if not 1 <= len(note) <= 1000 or type(state) != bool or type(key) != int:
            abort(400, "Enter a resolution note and valid status.")
        if not c.scalar(
            select(f.id).where(f.id == key, f.result == "hit").with_for_update()
        ):
            abort(404)
        old = c.execute(select(d.res).where(r.finding_id == key)).first()
        if bool(old and old.resolved) == state:
            abort(409, "Status already changed.")
        if old:
            c.execute(d.res.update().where(r.finding_id == key).values(resolved=state))
        else:
            c.execute(d.res.insert().values(finding_id=key, resolved=state))
        c.execute(
            d.history.insert().values(
                finding_id=key,
                user_id=user.id,
                stamp=d.now(),
                resolved=state,
                note=note,
            )
        )
        d.log(c, user.name, "Resolution", dict(finding_id=key, resolved=state))
        return jsonify(ok=True)


@api.get("/parameters")
def rules():
    with app.engine.connect() as c:
        return jsonify(parameters(c))


@api.route("/settings", methods=["GET", "POST"])
@api.put("/parameters/<int:pid>")
def settings(pid=None):
    permit(True)
    with app.engine.begin() as c:
        if request.method == "GET":
            return jsonify(
                users=[
                    dict(x._mapping)
                    for x in c.execute(
                        select(
                            d.users.c.name,
                            d.users.c.id,
                            d.users.c.active,
                            d.roles.c.name.label("role"),
                        ).select_from(d.users.join(d.roles))
                    )
                ],
                logs=[
                    dict(x._mapping)
                    for x in c.execute(
                        select(d.logs).order_by(d.logs.c.id.desc()).limit(40)
                    )
                ],
            )
        b = body()
        action = "policy" if pid else b.get("action")
        name = str(b.get("name", "")).strip()
        if action == "policy":
            cfg = d.policy(c)
            weights = b.get("weights", cfg["weights"])
            if pid:
                key = c.scalar(select(d.params.c.code).where(d.params.c.id == pid))
                if not key:
                    abort(404)
                weights[key] = b.get("weight")
            cuts = b.get("thresholds", cfg["thresholds"])
            org = str(b.get("organization", cfg["organization"])).strip()
            if (
                not isinstance(weights, dict)
                or set(weights) != set(cfg["weights"])
                or any(type(w) != int or not 1 <= w <= 1000 for w in weights.values())
            ):
                abort(400, "Weights must be integers from 1 to 1000.")
            if (
                not isinstance(cuts, list)
                or len(cuts) != 3
                or not all(type(x) == int for x in cuts)
                or not 0 < cuts[0] < cuts[1] < cuts[2] <= 100
                or not 1 <= len(org) <= 100
            ):
                abort(400, "Enter an organization and three increasing thresholds.")
            for k, v in weights.items():
                c.execute(
                    d.params.update().where(d.params.c.code == k).values(weight=v)
                )
            c.execute(
                d.settings.update().values(
                    organization=org, thresholds=cuts, version=d.settings.c.version + 1
                )
            )
            detail_log = d.policy(c)
        elif action == "directory" and name:
            directory(c, name)
            detail_log = dict(name=name)
        elif action in ("user", "update"):
            role = c.scalar(select(d.roles.c.id).where(d.roles.c.name == b.get("role")))
            if not role:
                abort(400)
            values = dict(role_id=role, active=b.get("active", True) is True)
            if b.get("password"):
                if not isinstance(b["password"], str) or len(b["password"]) < 12:
                    abort(400, "Use at least 12 characters.")
                values["password"] = generate_password_hash(b["password"])
            if action == "user":
                if not 1 <= len(name) <= 80 or "password" not in values:
                    abort(400)
                c.execute(d.users.insert().values(name=name, **values))
            else:
                if type(b.get("id")) != int or b["id"] == user.id:
                    abort(400, "Cannot modify your own access.")
                c.execute(
                    d.users.update().where(d.users.c.id == b["id"]).values(**values)
                )
            detail_log = dict(
                name=name, role=b["role"], id=b.get("id"), active=values["active"]
            )
        else:
            abort(400)
        d.log(c, user.name, action, detail_log)
        return jsonify(ok=True)


@api.get("/reports")
def reports():
    return jsonify(
        types=[
            "Inventory",
            "Directorate",
            "Findings",
            "Resolutions",
            "Review queue",
            "History",
            "Individual",
        ],
        formats=["pdf", "xlsx", "csv"],
    )


@api.post("/reports/generate")
@api.post("/letters/generate")
def export():
    if "letters" in request.path:
        permit()
    with app.engine.begin() as c:
        return generate(c, body(), sample(), user, "letters" in request.path)
