import os, secrets, click
from flask import Flask, render_template, request, redirect, jsonify, abort
from flask_login import LoginManager, login_user, logout_user, current_user, UserMixin
from flask_wtf import CSRFProtect
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.exceptions import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
import db as d
from config import DATA, url
from services.demo import seed
from routes.api import api


class User(UserMixin):
    def __init__(self, row):
        self.id, self.name, self.role = row.id, row.name, row.role


def lookup(c, where):
    return c.execute(
        select(d.users, d.roles.c.name.label("role"))
        .select_from(d.users.join(d.roles))
        .where(where, d.users.c.active == True)
    ).first()


def create_app(engine=None):
    app = Flask(__name__)
    if engine is None:
        DATA.mkdir(exist_ok=True)
        key = DATA / "secret.key"
        if not key.exists():
            key.write_bytes(secrets.token_bytes(32))
        app.secret_key = key.read_bytes()
        engine = d.connect(url())
    else:
        app.secret_key = secrets.token_bytes(32)
    app.config.update(
        MAX_CONTENT_LENGTH=32 * 1024**2,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_HTTPONLY=True,
    )
    app.engine = engine
    login = LoginManager(app)

    @login.user_loader
    def load(uid):
        with engine.connect() as c:
            user = lookup(c, d.users.c.id == int(uid))
            return User(user) if user else None

    @app.before_request
    def protect():
        if request.path.startswith("/api/") and not current_user.is_authenticated:
            abort(401)

    CSRFProtect(app)
    app.register_blueprint(api, url_prefix="/api")

    @app.route("/", methods=["GET", "POST"])
    def home():
        if current_user.is_authenticated:
            return render_template("index.html", database=engine.dialect.name)
        error = ""
        if request.method == "POST":
            with engine.begin() as c:
                u = lookup(c, d.users.c.name == request.form.get("name", "").strip())
                if u and check_password_hash(
                    u.password, request.form.get("password", "")
                ):
                    login_user(User(u))
                    d.log(c, u.name, "Login", {})
                    return redirect("/")
                error = "Check your username and password."
        return render_template("login.html", error=error)

    @app.post("/logout")
    def out():
        logout_user()
        return redirect("/")

    @app.errorhandler(HTTPException)
    def http_error(e):
        return jsonify(error=e.description), e.code

    @app.errorhandler(ValueError)
    def invalid(e):
        return jsonify(error=str(e)), 400

    @app.errorhandler(IntegrityError)
    def conflict(e):
        return jsonify(error="Duplicate or invalid record. Refresh and retry."), 409

    @app.errorhandler(SQLAlchemyError)
    def failed(e):
        return jsonify(error="Database unavailable. Check setup and connection."), 503

    @app.cli.command("init-db")
    def init():
        d.initialize(engine)
        click.echo("Database ready: " + engine.dialect.name)

    @app.cli.command("create-admin")
    @click.argument("name")
    @click.password_option()
    def admin(name, password):
        if not 1 <= len(name.strip()) <= 80 or len(password) < 12:
            raise click.ClickException(
                "Use a name and at least 12 password characters."
            )
        with engine.begin() as c:
            role = c.scalar(
                select(d.roles.c.id).where(d.roles.c.name == "Administrator")
            )
            if c.scalar(select(d.users.c.id).where(d.users.c.name == name.strip())):
                raise click.ClickException("Name already exists.")
            c.execute(
                d.users.insert().values(
                    name=name.strip(),
                    password=generate_password_hash(password),
                    role_id=role,
                    active=True,
                )
            )

    @app.cli.command("seed-demo")
    def demo():
        with engine.begin() as c:
            seed(c)
        click.echo("Sample workspace ready.")

    return app


if __name__ == "__main__":
    from waitress import serve

    app = create_app()
    print("Open http://127.0.0.1:5000")
    serve(app, host="127.0.0.1", port=5000)
