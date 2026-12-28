from services.example_rules import (
    score_machine,
    ISSUES,
    first_row,
    parse_when,
    policy_value,
    is_phone,
)
import re

# A missing or unreadable input is separate from a negative finding.
SOURCES = [
    "PortableDevices",
    "PortableDevices",
    "InstalledPrograms",
    "InstalledPrograms",
    "Interfaces",
    "Interfaces",
    "localAdmins",
    "Interfaces",
    "Interfaces",
    "PortableDevices",
    "systemInfo",
    "PasswordPolicy",
    "PasswordPolicy",
    "ServiceStatus",
    "SharedFolders",
    "Status",
    "AutoPlay",
]
FIX = ["Review device authorization and record the decision."] * 2 + [
    "Verify endpoint protection with the system owner.",
    "Review approval for remote support software.",
    "Review wireless connectivity.",
    "Review the idle wireless adapter.",
    "Review local privileged memberships.",
    "Confirm the need for multiple connections.",
    "Review unused adapters.",
    "Review the device inventory.",
    "Verify Windows activation.",
    "Review the minimum length policy.",
    "Review account lockout settings.",
    "Confirm the need for running wireless services.",
    "Review Everyone permissions.",
    "Review remote desktop approval.",
    "Review removable media AutoPlay settings.",
]


def evaluate(doc, policy):
    t = doc["tables"]
    checks = score_machine(doc)
    system = first_row(t, "systemInfo")

    def ok_row(r):
        return str(r.get("ErrorMessage")).strip().lower() in ("", "none", "null")

    def valid(section, *fields):
        return section in t and all(
            ok_row(r)
            and all(
                str(r.get(f) if r.get(f) is not None else "").strip() for f in fields
            )
            for r in t[section]
        )

    devices = [k for k in ("PortableDevices", "portabledevices2") if k in t]
    known = bool(devices) and all(valid(k, "FriendlyName") for k in devices)
    dates = bool(
        parse_when(doc["auditMetadata"].get("AuditEndTime"))
        or parse_when(system.get("auditTimestamp"))
    )
    dates = dates and all(
        not is_phone(r.get("FriendlyName"))
        or parse_when(r.get("lastWriteTimeAsPerReg"))
        for k in devices
        for r in t[k]
    )
    programs = valid("InstalledPrograms", "ProgramName")
    network = valid("Interfaces", "InterfaceName", "AdminState", "State")
    users = (
        valid("localAdmins", "Name")
        and valid("localUsers", "Username", "Enabled")
        and bool(t.get("localUsers"))
    )
    available = [
        known and dates,
        known and dates,
        programs,
        programs,
        network,
        network,
        users,
        network,
        network,
        known,
        valid("systemInfo", "LicenseStatus")
        and str(system.get("LicenseStatus")).strip().lower()
        in ("licensed", "not licensed"),
        valid("PasswordPolicy")
        and bool(re.search(r"\d+", policy_value(t, "minimum password length"))),
        valid("PasswordPolicy")
        and bool(
            re.fullmatch(r"never|\d+.*", policy_value(t, "lockout threshold"), re.I)
        ),
        valid("ServiceStatus", "ServiceName", "InitialStatus")
        and bool(t.get("ServiceStatus")),
        valid("SharedFolders", "EveryoneAccess"),
        valid("Status")
        and str(first_row(t, "Status").get("RDPStatus")).lower() in ("yes", "no"),
        valid("AutoPlay")
        and str(first_row(t, "AutoPlay").get("Status")).lower()
        in ("enabled", "disabled"),
    ]
    items = []
    for i, (key, _, _) in enumerate(ISSUES):
        hit, evidence = checks[key]
        ok = (
            (available[i] or (i in (0, 1) and hit and known))
            and any(system.get(k) for k in ("Hostname", "SerialNumber", "OSName"))
            and ok_row(system)
        )
        items.append(
            dict(
                code=key,
                weight=policy["weights"][key],
                result=("hit" if hit else "pass") if ok else "unknown",
                evidence=(
                    evidence[:3000]
                    if ok
                    else "Missing or unusable evidence. Review " + SOURCES[i] + "."
                ),
            )
        )
    total = sum(x["weight"] for x in items if x["result"] != "unknown")
    loss = sum(x["weight"] for x in items if x["result"] == "hit")
    count = sum(x["result"] != "unknown" for x in items)
    score = (
        round(100 * (1 - loss / total), 1) if total and count == len(items) else None
    )
    risk = (
        "Incomplete"
        if score is None
        else ["Critical", "High", "Moderate", "Low"][
            sum(score >= n for n in policy["thresholds"])
        ]
    )
    return (
        dict(score=score, risk=risk, coverage=count, deducted=loss, possible=total),
        items,
    )
