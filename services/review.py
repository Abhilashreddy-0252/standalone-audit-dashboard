"""Review-only indicators for imported evidence. Never change the reference score."""

from datetime import datetime
from services.example_rules import parse_when

STAGES = ("Assigned", "In progress", "Awaiting recheck")
PROFILES = ("Domain", "Private", "Public")
RULES = {
    **{
        "fw_"
        + p.lower(): (
            p + " firewall disabled",
            7,
            "Check the applicable firewall profile against the approved baseline.",
        )
        for p in PROFILES
    },
    "storage": (
        "USB storage enabled",
        5,
        "Check whether a removable media exception is authorized.",
    ),
    "updates": (
        "Update record older than 30 days",
        5,
        "Compare installed updates with the approved patch list.",
    ),
    "guest": (
        "Guest account enabled",
        7,
        "Verify the account identity and access approval.",
    ),
    "errors": (
        "Collection errors reported",
        4,
        "Inspect ErrorMessages and request a fresh report.",
    ),
    "identity": (
        "Missing serial number",
        3,
        "Confirm the asset identity before comparing reports.",
    ),
}


def has_error(row):
    return str(row.get("ErrorMessage")).strip().lower() not in ("", "none", "null")


def flag(value):
    text = str(value).lower().strip()
    if text in ("true", "enabled", "1", "yes", "on"):
        return True
    if text in ("false", "disabled", "0", "no", "off"):
        return False


def indicators(doc, row):
    t = doc["tables"]
    out = {}

    def add(code, hit, evidence):
        out[code] = dict(
            result="unknown" if hit is None else "hit" if hit else "pass",
            evidence=(
                evidence
                if hit is not None
                else "Missing, invalid or ambiguous evidence"
            ),
        )

    status = t.get("Status", [])
    info = status[0] if len(status) == 1 and not has_error(status[0]) else {}
    for profile in PROFILES:
        key = "Firewall" + profile + "Profile"
        value = flag(info.get(key))
        add(
            "fw_" + profile.lower(),
            None if value is None else not value,
            key + " = " + str(info.get(key)),
        )
    add(
        "storage",
        flag(info.get("USBStorStatus")),
        "USBStorStatus = " + str(info.get("USBStorStatus")),
    )

    end = datetime.fromisoformat(row["stamp"]).date()
    days = []
    for record in t.get("LastUpdate", []):
        text = str(record.get("InstalledOn", "")).strip()
        try:
            date = datetime.fromisoformat(text).date()
        except ValueError:
            parsed = parse_when(text)
            date = parsed.date() if parsed else None
        if not date or date > end or has_error(record):
            days = []
            break
        days.append((end - date).days)
    age = min(days) if days else None
    add(
        "updates",
        age > 30 if days else None,
        f"Newest recorded update was {age} days before audit",
    )
    guests = [
        r
        for r in t.get("localUsers", [])
        if str(r.get("Username")).strip().casefold() == "guest"
    ]
    guest = guests[0] if len(guests) == 1 and not has_error(guests[0]) else {}
    add(
        "guest",
        flag(guest.get("Enabled")),
        "Guest enabled = " + str(guest.get("Enabled")),
    )
    errors = t.get("ErrorMessages")
    count = sum(has_error(r) for r in errors or [])
    add(
        "errors",
        True if count else False if errors == [] else None,
        f"{count} error messages",
    )
    add(
        "identity",
        not row["serial"],
        "Serial recorded" if row["serial"] else "Hostname only",
    )
    return out


def compare(records, params, actions):
    rules = {p["code"]: (p["title"], p["weight"], p["fix"]) for p in params}
    rules.update(RULES)
    machines = {}
    older = {}
    for record in records:
        mid = record["machine_id"]
        if mid in machines:
            older[mid] = record
        else:
            machines[mid] = record
    queue = []
    for mid, r in machines.items():
        old = older.get(mid)
        if old and (
            not r["serial"]
            or old["stamp"] >= r["stamp"]
            or r["serial"].casefold() != old["serial"].casefold()
        ):
            old = None
        r["prior"] = old["stamp"] if old else None
        r["prior_id"] = old["id"] if old else None
        before = {**old["checks"], **old["extra"]} if old else {}
        for code, check in {**r["checks"], **r["extra"]}.items():
            prev = before.get(code, {}).get("result")
            result = check["result"]
            if result == "hit":
                change = {"hit": "Repeat", "pass": "New"}.get(prev, "Unconfirmed")
            elif result == "pass" and prev == "hit":
                change = "Cleared"
            elif result == "unknown":
                change = "Unknown"
            else:
                continue
            title, weight, fix = rules[code]
            weight = check.get("weight", weight)
            priority = (
                "P1"
                if weight >= 7 or (change == "Repeat" and weight >= 4)
                else "P2" if weight >= 4 else "P3"
            )
            queue.append(
                dict(
                    aid=r["id"],
                    code=code,
                    change=change,
                    previous=prev,
                    priority=priority if result == "hit" else None,
                    task=actions.get((r["id"], code)),
                    resolved=bool(check.get("resolved")),
                    title=title,
                    fix=fix,
                    extra=code in RULES,
                )
            )
    queue.sort(
        key=lambda x: (x["priority"] or "ZZ", x["change"] != "Repeat", x["title"])
    )
    return list(machines.values()), queue
