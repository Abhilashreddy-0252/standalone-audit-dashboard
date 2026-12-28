"""Normalize a single JSON report or one folder of related legacy CSVs."""

import csv, io, hashlib, json
from datetime import date, datetime
from pathlib import PurePosixPath
from services.sections import SECTIONS
from services.example_rules import first_row, parse_when


def decode(raw):
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        return raw.decode("utf-16")
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return raw.decode("cp1252")


def reject(message):
    raise ValueError(message)


def parse(parts, kind, override=""):
    tables = {}
    meta = {}
    digest = hashlib.sha256()
    if not parts or len(parts) > 26:
        reject("Select a report or one CSV group.")
    for name, raw in sorted(parts):
        path = PurePosixPath(name.replace("\\", "/"))
        if len(path.name) > 240 or not raw or len(raw) > 12 * 1024 * 1024:
            reject("Empty or oversized file or name.")
        if kind == "JSON":
            if len(parts) != 1 or path.suffix.lower() != ".json":
                reject("Expected one JSON report.")
            doc = json.loads(
                decode(raw), parse_constant=lambda _: reject("Invalid number")
            )
            if not isinstance(doc, dict):
                reject("Expected a JSON object.")
            tables = doc.get("tables")
            meta = doc.get("auditMetadata", {})
            digest.update(raw)
        else:
            key = next((k for k in SECTIONS if k.lower() == path.stem.lower()), None)
            if not key or path.suffix.lower() != ".csv" or key in tables:
                reject("Use one CSV per section, named after the section.")
            reader = csv.DictReader(io.StringIO(decode(raw)), strict=True)
            if (
                not reader.fieldnames
                or not set(SECTIONS[key]).intersection(reader.fieldnames)
                or len(set(reader.fieldnames)) != len(reader.fieldnames)
            ):
                reject("Unknown or duplicate CSV headers in " + key)
            tables[key] = list(reader)
            digest.update(key.encode() + hashlib.sha256(raw).digest())
    if (
        not isinstance(meta, dict)
        or not isinstance(tables, dict)
        or not tables
        or set(tables) - set(SECTIONS)
    ):
        reject("Use auditMetadata and tables with recognized sections.")
    for k, rows in tables.items():
        if not isinstance(rows, list) or any(
            not isinstance(row, dict)
            or None in row
            or not set(row).intersection(SECTIONS[k])
            for row in rows
        ):
            reject("Invalid rows or unknown headers in " + k)
    system = first_row(tables, "systemInfo")
    stamp = first_row(tables, "timestamps")
    if kind == "CSV":
        days = {
            dt.date()
            for rows in tables.values()
            for row in rows
            if (dt := parse_when(row.get("auditTimestamp")))
        }
        if len(days) > 1:
            reject("CSV files span more than one date. Import one audit at a time.")
    for key in ("Hostname", "Month", "Year", "SerialNumber"):
        vals = {
            str(r[key]).strip().casefold()
            for rows in tables.values()
            for r in rows
            if r.get(key)
        }
        if meta.get(key):
            vals.add(str(meta[key]).strip().casefold())
        if len(vals) > 1:
            reject("Conflicting " + key + " values. Import a single audit at a time.")
    host = meta.get("Hostname") or system.get("Hostname") or stamp.get("Hostname")
    if not isinstance(host, str) or not host.strip():
        reject("Missing hostname.")
    when = (
        meta.get("AuditEndTime")
        or stamp.get("AuditEndTime")
        or system.get("auditTimestamp")
    )
    if override:
        when = date.fromisoformat(override).isoformat() + " 23:59:59"
    parsed = parse_when(when)
    if not parsed and isinstance(when, str):
        try:
            parsed = datetime.fromisoformat(when).replace(tzinfo=None)
        except ValueError:
            pass
    if not parsed:
        reject("Missing or invalid audit timestamp. Supply an audit date.")
    serial = str(system.get("SerialNumber") or "").strip()
    if serial.lower() in (
        "unknown",
        "none",
        "n/a",
        "default string",
        "to be filled by o.e.m.",
    ):
        serial = ""
    summary = dict(
        hostname=host.strip(),
        ip=str(
            meta.get("PreferredIP") or system.get("PrimaryIP") or system.get("IP") or ""
        ),
        serial=serial,
        os=str(system.get("OSName") or "Unknown"),
        stamp=str(parsed),
        source=kind,
    )
    if any(len(s) > 240 or "\x00" in s for s in summary.values()):
        reject("Invalid machine details.")
    if override and when:
        meta["DateOverride"] = override
    meta.update(Hostname=host, AuditEndTime=str(parsed))
    return dict(auditMetadata=meta, tables=tables), summary, digest.hexdigest()
