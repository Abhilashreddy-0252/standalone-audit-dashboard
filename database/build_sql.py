"""Regenerate the MySQL scripts from the same schema the app uses."""

from sqlalchemy.schema import CreateTable, CreateIndex
from sqlalchemy.dialects import mysql
from db import meta, ISSUES, ROLES
from config import ROOT


def write():
    target = ROOT / "database"
    dialect = mysql.dialect()
    sql = [
        "CREATE DATABASE IF NOT EXISTS audit_portfolio CHARACTER SET utf8mb4",
        "USE audit_portfolio",
    ]
    for t in meta.sorted_tables:
        text = str(CreateTable(t, if_not_exists=True).compile(dialect=dialect)).strip()
        indexes = [
            "INDEX " + i.name + " (" + ", ".join(x.name for x in i.columns) + ")"
            for i in sorted(t.indexes, key=lambda i: i.name)
        ]
        if indexes:
            text = text.replace("\n)", " ,\n" + ",\n".join(indexes) + "\n)", 1)
        sql.append(text)
    (target / "schema.sql").write_text(";\n\n".join(sql) + ";\n", encoding="utf8")
    seed = ["USE audit_portfolio"] + [
        f"INSERT IGNORE INTO roles(name) VALUES ('{r}')" for r in ROLES
    ]
    seed += [
        "INSERT IGNORE INTO directorates(name) VALUES ('Unassigned')",
        "INSERT IGNORE INTO application_settings(id,organization,thresholds,version) VALUES(1,'Audit Office','[50,75,90]',1)",
    ]
    seed += [
        f"INSERT IGNORE INTO audit_parameters(code,title,weight) VALUES ('{k}','{t}',{w})"
        for k, t, w in ISSUES
    ]
    (target / "seed.sql").write_text(";\n".join(seed) + ";\n", encoding="utf8")


if __name__ == "__main__":
    write()
