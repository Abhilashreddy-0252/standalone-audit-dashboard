import os, io, json, re
import pytest
from datetime import datetime, timedelta
from sqlalchemy import select, inspect
from werkzeug.security import generate_password_hash
from app import create_app
import db as d
from config import ROOT
from services.demo import sample
from services.scoring_engine import evaluate
from services.parser import parse


@pytest.fixture(scope="module")
def env():
    e = d.connect(os.getenv("AUDIT_TEST_URL", "sqlite://"))
    assert e.dialect.name == "sqlite" or e.url.database == "audit_v3_test"
    if e.dialect.name == "mysql":
        assert not inspect(e).get_table_names(), "Use a fresh test database."
        with e.begin() as c:
            for name in ("schema", "seed"):
                for stmt in (
                    (ROOT / f"database/{name}.sql")
                    .read_text()
                    .replace("audit_portfolio", "audit_v3_test")
                    .split(";")
                ):
                    if stmt.strip():
                        c.exec_driver_sql(stmt)
    d.initialize(e)
    d.initialize(e)
    a = create_app(e)
    a.testing = True
    with e.begin() as c:
        for r in c.execute(select(d.roles)):
            c.execute(
                d.users.insert().values(
                    name=r.name,
                    password=generate_password_hash("test-only-example"),
                    role_id=r.id,
                    active=True,
                )
            )
        return a, d.policy(c)


def signin(a, name):
    client = a.test_client()

    def token():
        return re.search(
            r'(?:name="csrf_token" value|data-token)="([^"]+)"', client.get("/").text
        )[1]

    assert (
        client.post(
            "/", data=dict(name=name, password="test-only-example", csrf_token=token())
        ).status_code
        == 302
    )
    client.environ_base["HTTP_X_CSRFTOKEN"] = token()
    return client


def test_schema(env):
    a, cfg = env
    assert len(inspect(a.engine).get_table_names()) == 42
    assert sum(cfg["weights"].values()) == 100
    assert a.test_client().get("/api/dashboard").status_code == 401
    assert a.test_client().post("/").status_code == 400
    v = signin(a, "Viewer")
    assert v.post("/api/upload").status_code == 403
    assert v.get("/api/settings").status_code == 403


@pytest.mark.parametrize(
    "age,flags",
    [(180, [1, 1]), (181, [0, 1]), (365, [0, 1]), (366, [0, 0]), (-1, [0, 0])],
)
def test_phone(env, age, flags):
    doc = sample(3, 12)
    doc["tables"]["PortableDevices"][0]["lastWriteTimeAsPerReg"] = str(
        datetime.fromisoformat(doc["auditMetadata"]["AuditEndTime"])
        - timedelta(days=age)
    )
    assert [int(x["result"] == "hit") for x in evaluate(doc, env[1])[1][:2]] == flags


def test_coverage_and_rules(env):
    doc = sample(3, 12)
    t = doc["tables"]
    t["Interfaces"] = [
        dict(InterfaceName="Wi-Fi", State=s, AdminState="Enabled")
        for s in ("Connected", "Disconnected")
    ]
    t["systemInfo"][0]["ErrorMessage"] = "None"
    s, x = evaluate(doc, env[1])
    assert [v["result"] for v in x[4:6]] == ["hit", "pass"]
    assert s["score"] == round(100 * (1 - s["deducted"] / 100), 1)
    del t["systemInfo"]
    assert evaluate(doc, env[1])[0]["score"] is None
    seen = {k: set() for k in env[1]["weights"]}
    for i in range(1, 100):
        for x in evaluate(sample(i, 12), env[1])[1]:
            seen[x["code"]].add(x["result"])
    assert all({"pass", "hit"} <= v for v in seen.values())


def test_pipeline(env):
    client = signin(env[0], "Administrator")

    def send(doc):
        return client.post(
            "/api/upload",
            data={"files": (io.BytesIO(json.dumps(doc).encode()), "example.json")},
        ).json["results"][0]

    assert send({})["status"] == "failed"
    old = send(sample(3, 11))
    assert send(sample(3, 11))["status"] == "duplicate"
    x = send(sample(3, 12))
    assert x["status"] == "inserted"
    aid = x["id"]

    def get():
        return client.get(f"/api/report/{aid}").json

    f = get()["checks"]["phone_180"]
    assert len(client.get("/api/audit-history/" + str(get()["machine_id"])).json) == 2
    for state in [True, False, True]:
        assert (
            client.post(
                "/api/resolutions",
                json={"finding_id": f["id"], "resolved": state, "note": "Reviewed"},
            ).status_code
            == 200
        )
        assert get()["checks"]["phone_180"]["resolved"] == state
    assert len(get()["history"]) == 3
    assert client.get("/api/resolutions").status_code == 200
    for fmt in ("pdf", "xlsx", "csv"):
        for kind in (
            "Individual",
            "History",
            "Inventory",
            "Findings",
            "Resolutions",
            "Review queue",
            "Directorate",
        ):
            response = client.post(
                "/api/reports/generate",
                json=dict(audit=aid, kind=kind, unit="Unassigned", format=fmt),
            )
            assert response.status_code == 200 and response.data.startswith(
                dict(pdf=b"%PDF", xlsx=b"PK", csv=b"\xef\xbb\xbf")[fmt]
            )
    for fmt in ("pdf", "docx"):
        assert (
            client.post(
                "/api/letters/generate",
                json=dict(audit=aid, format=fmt, text="Review", reference="001"),
            ).status_code
            == 200
        )
    assert client.put("/api/parameters/1", json={"weight": 22}).status_code == 200
    assert get()["score"] == x["score"] and get()["snapshot"]["version"] == 1
    assert client.get("/api/dashboard").json["policy"]["version"] == 2
    assert client.get("/api/settings").status_code == 200
    assert (
        client.post(
            "/api/settings",
            json=dict(
                action="user", name="new", password="example-test-only", role="Viewer"
            ),
        ).status_code
        == 200
    )
    for preview in ("1", "0"):
        files = [
            (io.BytesIO(p.read_bytes()), p.name)
            for p in (ROOT / "sample_data/csv").glob("*.csv")
        ]
        out = client.post(
            "/api/upload-csv", data=dict(files=files, preview=preview)
        ).json["results"][0]
        assert out["status"] == ("preview" if preview == "1" else "inserted"), out
    assert len(client.get("/api/dashboard").json["machines"]) == 2
    assert client.get("/api/dashboard?demo=1").json["audits"] == 0


def test_mixed_csv():
    with pytest.raises(ValueError):
        parse([("systemInfo.csv", b"Hostname\nA\nB\n")], "CSV")


def test_review_api(env):
    from repositories.audits import save

    a, _ = env

    def add(doc):
        doc["auditMetadata"]["ToolVersion"] = "Review fixture"
        with a.engine.begin() as c:
            f = "audit-review.json"
            return save(
                c,
                parse([(f, json.dumps(doc).encode())], "JSON"),
                f,
                "Unit",
                "Test",
                True,
            )["id"]

    admin = signin(a, "Administrator")
    viewer = signin(a, "Viewer")

    def queue():
        return {x["code"]: x for x in admin.get("/api/dashboard?demo=1").json["review"]}

    first = add(sample(3, 11))
    assert queue()["fw_public"]["change"] == "Unconfirmed"
    action = dict(
        aid=first,
        code="fw_public",
        stage="Assigned",
        owner="Review team",
        note="Verify profile",
        due="2027-01-03",
    )
    path = "/api/actions?demo=1"
    assert viewer.post(path, json=action).status_code == 403
    assert admin.post("/api/actions", json=action).status_code == 404
    for patch in [
        dict(stage="Closed"),
        dict(due="2026-02-31"),
        dict(note=" "),
        dict(code="missing"),
    ]:
        assert admin.post(path, json=action | patch).status_code == 400
    for stage in ("Assigned", "In progress", "Awaiting recheck"):
        assert admin.post(path, json=action | dict(stage=stage)).status_code == 200
        assert queue()["fw_public"]["task"]["stage"] == stage
    report = viewer.get(f"/api/report/{first}").json
    assert (
        len(report["actions"]) == 3
        and len(report["extra"]) == 8
        and len(report["tables"]) == 25
    )
    assert report["tables"]["Status"][0]["FirewallPublicProfile"] == "Disabled"
    second = add(sample(3, 12))
    changes = queue()
    assert changes["fw_public"]["change"] == "Cleared"
    assert changes["phone_180"]["change"] == "Repeat"
    assert changes["local_admins"]["change"] == "New"
    assert admin.post(path, json=action).status_code == 409
    assert admin.post(path, json=action | dict(aid=second)).status_code == 400
    assert viewer.post("/api/brief?demo=1").data.startswith(b"%PDF")


def test_insufficient_evidence():
    from services.review import indicators, compare

    doc = sample(3, 12)
    row = dict(stamp="2026-12-04", serial="")
    doc["tables"]["LastUpdate"] = [dict(InstalledOn="2026-12-05")]
    del doc["tables"]["Status"]
    checks = indicators(doc, row)
    assert checks["identity"]["result"] == "hit"
    assert checks["updates"]["result"] == checks["fw_public"]["result"] == "unknown"
    base = dict(machine_id=1, serial="X", checks={})
    earlier = dict(
        **base, id=1, stamp="2026-11-04", extra=dict(fw_public=dict(result="hit"))
    )
    later = dict(
        **base, id=2, stamp="2026-12-04", extra=dict(fw_public=dict(result="unknown"))
    )
    assert compare([later, earlier], [], {})[1][0]["change"] == "Unknown"
    later["serial"] = ""
    later["extra"]["fw_public"]["result"] = "pass"
    assert not compare([later, earlier], [], {})[1]


@pytest.mark.parametrize(
    "date,result", [("2026-11-04", "pass"), ("2026-11-03", "hit"), ("bad", "unknown")]
)
def test_update_age(date, result):
    from services.review import indicators

    doc = sample(3, 12)
    doc["tables"]["LastUpdate"] = [dict(InstalledOn=date)]
    assert (
        indicators(doc, dict(stamp="2026-12-04", serial="test"))["updates"]["result"]
        == result
    )
