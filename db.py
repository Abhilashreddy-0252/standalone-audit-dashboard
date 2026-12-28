"""Shared schema for the local edition and MySQL."""

from sqlalchemy import (
    Table,
    Column as C,
    Integer as I,
    String as S,
    Float,
    Boolean,
    ForeignKey as FK,
    JSON,
    MetaData,
    UniqueConstraint,
    Index,
    event,
    create_engine,
    select,
)
from services.sections import SECTIONS
from services.example_rules import ISSUES
from datetime import datetime, timezone

meta = MetaData()


def table(name, *cols):
    return Table(
        name,
        meta,
        C("id", I, primary_key=True),
        *cols,
        mysql_engine="InnoDB",
        mysql_charset="utf8mb4"
    )


def field(name, t=S(128), **kw):
    return C(name, t, nullable=False, **kw)


def link(name, parent):
    return C(name, I, FK(parent + ".id"), nullable=False, index=True)


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


roles = table("roles", field("name", unique=True))
users = table(
    "users",
    field("name", unique=True),
    field("password", S(256)),
    link("role_id", "roles"),
    field("active", Boolean),
)
dirs = table("directorates", field("name", unique=True))
machines = table("machines", field("identity_key", S(255), unique=True))
audits = table(
    "audits",
    link("machine_id", "machines"),
    link("directorate_id", "directorates"),
    field("hostname", S(255)),
    field("serial", S(255)),
    field("ip", S(255)),
    field("os", S(255)),
    field("stamp", index=True),
    field("uploaded"),
    field("source"),
    field("metadata_json", JSON),
    field("snapshot", JSON),
    field("demo", Boolean),
)
Index(
    "ix_source_machine_stamp",
    audits.c.demo,
    audits.c.machine_id,
    audits.c.stamp,
    audits.c.id,
)
extended = table(
    "review_checks",
    link("audit_id", "audits"),
    field("checks", JSON),
    UniqueConstraint("audit_id"),
)
tasks = table(
    "review_actions",
    link("audit_id", "audits"),
    field("code"),
    field("owner"),
    field("due"),
    field("note", S(800)),
    field("stage"),
    field("actor"),
    field("stamp"),
)
files = table(
    "audit_files",
    link("audit_id", "audits"),
    field("filename", S(255)),
    field("digest", S(64), unique=True),
)
params = table(
    "audit_parameters",
    field("code", unique=True),
    field("title", S(255)),
    field("weight", I),
)
scores = table(
    "audit_scores",
    link("audit_id", "audits"),
    C("score", Float),
    field("risk"),
    field("coverage", I),
    field("deducted", I),
    field("possible", I),
    UniqueConstraint("audit_id"),
)
findings = table(
    "audit_findings",
    link("audit_id", "audits"),
    link("parameter_id", "audit_parameters"),
    field("result"),
    field("evidence", JSON),
    field("weight", I),
    UniqueConstraint("audit_id", "parameter_id"),
)
res = table(
    "resolutions",
    link("finding_id", "audit_findings"),
    field("resolved", Boolean),
    UniqueConstraint("finding_id"),
)
history = table(
    "resolution_history",
    link("finding_id", "audit_findings"),
    link("user_id", "users"),
    field("resolved", Boolean),
    field("note", S(1000)),
    field("stamp"),
)
settings = table(
    "application_settings",
    field("organization"),
    field("thresholds", JSON),
    field("version", I),
)
logs = table(
    "activity_logs",
    field("actor"),
    field("stamp"),
    field("action"),
    field("detail", JSON),
)
exports = {
    k: table(
        "generated_" + k,
        link("user_id", "users"),
        field("stamp"),
        field("options", JSON),
    )
    for k in ("reports", "letters")
}
sections = {
    k: table(
        "aud_" + k.lower(),
        link("audit_id", "audits"),
        field("payload", JSON),
        UniqueConstraint("audit_id"),
    )
    for k in SECTIONS
}
ROLES = ["Administrator", "Auditor", "Viewer"]


def connect(url):
    engine = create_engine(url, pool_pre_ping=True)
    if engine.dialect.name == "sqlite":

        @event.listens_for(engine, "connect")
        def enable(conn, _):
            conn.execute("PRAGMA foreign_keys=ON")

    return engine


def initialize(engine):
    meta.create_all(engine)
    with engine.begin() as c:
        for t, rows in [
            (roles, [dict(name=n) for n in ROLES]),
            (dirs, [dict(name="Unassigned")]),
            (
                settings,
                [dict(organization="Audit Office", thresholds=[50, 75, 90], version=1)],
            ),
            (params, [dict(code=k, title=n, weight=w) for k, n, w in ISSUES]),
        ]:
            if c.scalar(select(t.c.id).limit(1)) is None:
                c.execute(t.insert(), rows)


def log(c, actor, action, detail):
    c.execute(
        logs.insert().values(actor=actor, stamp=now(), action=action, detail=detail)
    )


def policy(c):
    cfg = dict(c.execute(select(settings)).mappings().one())
    cfg["weights"] = {
        p.code: p.weight for p in c.execute(select(params).order_by(params.c.id))
    }
    return cfg
