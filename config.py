import os
from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import URL

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")
DATA = ROOT / "instance"


def url():
    if os.getenv("DB_ENGINE", "sqlite") == "mysql":
        return URL.create(
            "mysql+pymysql",
            username=os.getenv("DB_USER", "audit_portfolio_user"),
            password=os.getenv("DB_PASSWORD"),
            host=os.getenv("DB_HOST", "127.0.0.1"),
            port=int(os.getenv("DB_PORT", "3306")),
            database=os.getenv("DB_NAME", "audit_portfolio"),
            query={"charset": "utf8mb4"},
        )
    if os.getenv("DB_ENGINE", "sqlite") != "sqlite":
        raise ValueError("Choose mysql or sqlite")
    return URL.create("sqlite", database=str(DATA / "audit.sqlite"))
