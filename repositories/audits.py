from sqlalchemy import select, literal, union_all
from collections import Counter
from services.review import indicators, compare, RULES
import db as d
from services.scoring_engine import evaluate, FIX, SOURCES


def directory(c, name):
    name = name.strip() or "Unassigned"
    if len(name) > 100:
        raise ValueError("Directorate name too long.")
    found = c.scalar(select(d.dirs.c.id).where(d.dirs.c.name == name))
    return found or c.execute(d.dirs.insert().values(name=name)).inserted_primary_key[0]


def save(c, parsed, filename, unit, actor, demo=False):
    doc, row, digest = parsed
    if c.scalar(select(d.files.c.id).where(d.files.c.digest == digest)):
        return {"status": "duplicate"}
    identity = ("demo/" if demo else "local/") + (
        "s/" + row["serial"] if row["serial"] else "h/" + row["hostname"]
    ).casefold()
    mid = c.scalar(select(d.machines.c.id).where(d.machines.c.identity_key == identity))
    if not mid:
        mid = c.execute(
            d.machines.insert().values(identity_key=identity)
        ).inserted_primary_key[0]
    cfg = d.policy(c)
    score, checks = evaluate(doc, cfg)
    aid = c.execute(
        d.audits.insert().values(
            **row,
            machine_id=mid,
            directorate_id=directory(c, unit),
            uploaded=d.now(),
            metadata_json=doc["auditMetadata"],
            snapshot=cfg,
            demo=demo
        )
    ).inserted_primary_key[0]
    c.execute(
        d.files.insert().values(audit_id=aid, filename=filename[:250], digest=digest)
    )
    c.execute(d.scores.insert().values(audit_id=aid, **score))
    c.execute(d.extended.insert().values(audit_id=aid, checks=indicators(doc, row)))
    ids = {p.code: p.id for p in c.execute(select(d.params))}
    c.execute(
        d.findings.insert(),
        [dict(audit_id=aid, parameter_id=ids[x.pop("code")], **x) for x in checks],
    )
    for key, rows in doc["tables"].items():
        c.execute(d.sections[key].insert().values(audit_id=aid, payload=rows))
    d.log(c, actor, "Import", dict(audit=aid))
    return {"status": "inserted", "id": aid, **score}


def inventory(c, demo=False, aid=None, mid=None, recent=None, include_checks=True):
    a, s, f, p, r = d.audits.c, d.scores.c, d.findings.c, d.params.c, d.res.c
    q = (
        select(
            a.id,
            a.machine_id,
            a.hostname,
            a.serial,
            a.ip,
            a.os,
            a.stamp,
            a.uploaded,
            a.source,
            d.dirs.c.name.label("unit"),
            s.score,
            s.coverage,
            s.risk,
            s.deducted,
            s.possible,
        )
        .select_from(d.audits.join(d.scores).join(d.dirs))
        .order_by(a.stamp.desc(), a.id.desc())
    )
    if recent is not None:
        q = q.where(a.id.in_(recent))
    elif aid:
        q = q.where(a.id == aid)
    elif mid:
        q = q.where(a.machine_id == mid)
    else:
        q = q.where(a.demo == demo)
    rows = {x.id: dict(x._mapping, checks={}) for x in c.execute(q)}
    if rows and include_checks:
        q = (
            select(f.audit_id, f.id, p.code, f.result, r.resolved, f.weight)
            .select_from(d.findings.join(d.params).outerjoin(d.res))
            .where(f.audit_id.in_(rows.keys()))
            .order_by(p.id)
        )
        if aid:
            q = q.add_columns(f.evidence)
        for x in c.execute(q):
            record = dict(x._mapping)
            record["state"] = "resolved" if x.resolved else x.result
            rows[x.audit_id]["checks"][x.code] = record
    return list(rows.values())


def detail(c, aid):
    rows = inventory(c, aid=aid)
    if not rows:
        return None
    row = rows[0]
    a = c.execute(select(d.audits).where(d.audits.c.id == aid)).one()
    row.update(
        snapshot=a.snapshot, auditMetadata=a.metadata_json, tables={}, demo=a.demo
    )
    row["extra"] = (
        c.scalar(select(d.extended.c.checks).where(d.extended.c.audit_id == aid)) or {}
    )
    query = union_all(
        *(
            select(literal(k).label("section"), t.c.payload).where(t.c.audit_id == aid)
            for k, t in d.sections.items()
        )
    )
    row["tables"] = {x.section: x.payload for x in c.execute(query)}
    row["indicator_names"] = {key: val[0] for key, val in RULES.items()}
    row["actions"] = [
        dict(x._mapping)
        for x in c.execute(
            select(d.tasks)
            .where(d.tasks.c.audit_id == aid)
            .order_by(d.tasks.c.id.desc())
        )
    ]
    h = d.history.c
    row["history"] = [
        dict(x._mapping)
        for x in c.execute(
            select(h.stamp, h.note, h.resolved, d.users.c.name, d.params.c.code)
            .select_from(d.history.join(d.users).join(d.findings).join(d.params))
            .where(d.findings.c.audit_id == aid)
            .order_by(h.id.desc())
        )
    ]
    return row


def parameters(c):
    return [
        dict(
            x._mapping,
            fix=FIX[i],
            section=SOURCES[i],
            severity="High" if x.weight >= 7 else "Medium" if x.weight >= 4 else "Low",
        )
        for i, x in enumerate(c.execute(select(d.params).order_by(d.params.c.id)))
    ]


def overview(c, demo):
    a, s, f = d.audits.c, d.scores.c, d.findings.c
    phone = (
        select(d.params.c.id).where(d.params.c.code == "phone_180").scalar_subquery()
    )
    q = (
        select(
            a.id,
            a.machine_id,
            a.hostname,
            d.dirs.c.name.label("unit"),
            a.stamp,
            s.score,
            s.risk,
            a.os,
            (f.result == "hit").label("phone"),
        )
        .select_from(d.audits.join(d.scores).join(d.dirs).join(d.findings))
        .where(a.demo == demo, f.parameter_id == phone)
        .order_by(a.stamp.desc(), a.id.desc())
    )
    timeline = [dict(x) for x in c.execute(q).mappings()]
    seen = Counter()
    recent = []
    for row in timeline:
        mid = row["machine_id"]
        seen[mid] += 1
        if seen[mid] <= 2:
            recent.append(row["id"])
    records = inventory(c, recent=recent) if recent else []
    extras = {
        x.audit_id: x.checks
        for x in c.execute(select(d.extended).where(d.extended.c.audit_id.in_(recent)))
    }
    for r in records:
        r["extra"] = extras.get(r["id"], {})
    actions = {}
    for action in c.execute(
        select(d.tasks).where(d.tasks.c.audit_id.in_(recent)).order_by(d.tasks.c.id)
    ):
        actions[action.audit_id, action.code] = dict(action._mapping)
    params = parameters(c)
    machines, queue = compare(records, params, actions)
    scores = [x["score"] for x in machines if x["score"] is not None]
    return dict(
        machines=machines,
        parameters=params,
        policy=d.policy(c),
        audits=len(timeline),
        average=round(sum(scores) / len(scores), 1) if scores else None,
        distribution=Counter(x["risk"] for x in machines),
        units=c.scalars(select(d.dirs.c.name).order_by(d.dirs.c.name)).all(),
        timeline=timeline,
        review=queue,
    )
