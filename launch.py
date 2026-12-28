"""First-run setup and loopback-only Windows launcher."""

import getpass, webbrowser, threading
from sqlalchemy import select
from waitress import serve
from werkzeug.security import generate_password_hash
from app import create_app
from services.demo import seed
import db as d


def setup(app):
    d.initialize(app.engine)
    with app.engine.begin() as c:
        if not c.scalar(select(d.users.c.id).limit(1)):
            print("Create your first local administrator. Password input is hidden.")
            while True:
                name = input("Username (default admin): ").strip() or "admin"
                if name.lower().endswith(".cmd") or any(ch in name for ch in "/\\"):
                    print(
                        "Enter a username or press Enter for admin. The launcher is already running."
                    )
                    continue
                password = getpass.getpass(
                    "Choose a password of at least 12 characters: "
                )
                if (
                    len(name) <= 80
                    and len(password) >= 12
                    and getpass.getpass("Repeat password: ") == password
                ):
                    break
                print(
                    "Use a name of at most 80 characters and matching passwords of at least 12 characters."
                )
            c.execute(
                d.users.insert().values(
                    name=name,
                    password=generate_password_hash(password),
                    role_id=c.scalar(
                        select(d.roles.c.id).where(d.roles.c.name == "Administrator")
                    ),
                    active=True,
                )
            )
            print("Loading separate sample workspace...")
            seed(c)


if __name__ == "__main__":
    app = create_app()
    setup(app)
    print(
        "Open http://127.0.0.1:5000 and choose Sample data to explore the demo. Press Ctrl+C to stop."
    )
    threading.Timer(1.5, webbrowser.open, args=("http://127.0.0.1:5000",)).start()
    serve(app, host="127.0.0.1", port=5000)
