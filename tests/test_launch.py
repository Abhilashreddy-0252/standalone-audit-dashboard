from launch import setup
from app import create_app
import db
from repositories.audits import inventory


def test_launcher(monkeypatch):
    a = create_app(db.connect("sqlite://"))
    replies = iter([r".\Start_Audit.cmd", ""])
    monkeypatch.setattr("builtins.input", lambda _: next(replies))
    monkeypatch.setattr("getpass.getpass", lambda _: "example-only-setup")
    setup(a)
    setup(a)
    with a.engine.connect() as c:
        reports = inventory(c, True)
        assert len(reports) == 123
        assert sorted(r["coverage"] for r in reports if r["unit"] == "Demo cases") == [
            15,
            16,
            17,
        ]
        assert not inventory(c)
        assert c.execute(db.users.select()).one().name == "admin"
