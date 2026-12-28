"""Illustrative, deterministic checks on synthetic report rows. No host access."""

from datetime import datetime
import re

ISSUES = [
    ("phone_180", "Phone record within 180 days", 10),
    ("phone_365", "Phone record within 365 days", 5),
    ("no_antivirus", "Protection product missing from inventory", 10),
    ("remote_tools", "Remote support software listed", 8),
    ("wifi_connected", "Active Wi-Fi connection", 6),
    ("wifi_enabled", "Idle Wi-Fi adapter enabled", 4),
    ("local_admins", "Multiple active administrator accounts", 8),
    ("ifaces_connected", "Multiple active network adapters", 5),
    ("ifaces_idle", "Multiple idle adapters enabled", 4),
    ("usb_traces", "At least ten portable devices recorded", 4),
    ("unlicensed", "Windows licensing needs review", 3),
    ("weak_password", "Password length setting below 10", 8),
    ("no_lockout", "No account lockout threshold", 7),
    ("wireless_services", "Wireless service active", 4),
    ("open_shares", "Share visible to Everyone", 7),
    ("rdp", "Remote desktop allowed", 4),
    ("autoplay", "Automatic media playback allowed", 3),
]


def first_row(tables, section):
    return next(iter(tables.get(section, [])), {})


def parse_when(value):
    if value:
        try:
            return datetime.fromisoformat(str(value).strip()).replace(tzinfo=None)
        except ValueError:
            return None


def policy_value(tables, label):
    for row in tables.get("PasswordPolicy", []):
        if label == str(row.get("PolicyName")).strip().casefold():
            return str(row.get("PolicyValue", "")).strip()
    return ""


def is_phone(label):
    return bool(re.search(r"phone|handset|android", str(label), re.I))


def score_machine(doc):
    t = doc["tables"]
    now = parse_when(doc["auditMetadata"].get("AuditEndTime")) or parse_when(
        first_row(t, "systemInfo").get("auditTimestamp")
    )
    hardware = t.get("PortableDevices", []) + t.get("portabledevices2", [])
    ages = []
    for row in hardware:
        recorded = parse_when(row.get("lastWriteTimeAsPerReg"))
        if now and recorded and is_phone(row.get("FriendlyName")) and recorded <= now:
            ages.append((now - recorded).days)
    matches = {}
    for days in (180, 365):
        count = sum(a <= days for a in ages)
        matches[f"phone_{days}"] = (
            count > 0,
            f"{count} phone records within {days} days of the audit.",
        )
    software = [str(r.get("ProgramName", "")) for r in t.get("InstalledPrograms", [])]
    for key, regex, expected in [
        ("no_antivirus", r"Defender|Sophos|Bitdefender", True),
        ("remote_tools", r"AnyDesk|TeamViewer|RustDesk", False),
    ]:
        products = [name for name in software if re.search(regex, name, re.I)]
        matches[key] = (
            bool(products) != expected,
            ", ".join(products) or "No matches in software inventory.",
        )
    adapters = [
        item
        for item in t.get("Interfaces", [])
        if str(item.get("AdminState")).casefold() == "enabled"
    ]
    for active, kind in [(True, "connected"), (False, "idle")]:
        names = [
            str(x.get("InterfaceName", ""))
            for x in adapters
            if (str(x.get("State")).casefold() == "connected") == active
        ]
        wifi = [
            name for name in names if re.search(r"wi[- ]?fi|wlan|wireless", name, re.I)
        ]
        matches["ifaces_" + kind] = (
            len(names) > 1,
            f"{len(names)} enabled adapters {kind}.",
        )
        key = "wifi_connected" if active else "wifi_enabled"
        matches[key] = (
            bool(wifi) and (active or not matches["wifi_connected"][0]),
            f"{len(wifi)} Wi-Fi adapters {kind}.",
        )
    accounts = {
        str(r.get("Username")).casefold()
        for r in t.get("localUsers", [])
        if str(r.get("Enabled")).casefold() in ("true", "1", "yes")
    }
    admins = accounts.intersection(
        str(r.get("Name", "")).split("\\")[-1].casefold()
        for r in t.get("localAdmins", [])
    )
    matches["local_admins"] = (
        len(admins) > 1,
        f"{len(admins)} active administrator accounts.",
    )
    devices = {r.get("DeviceName") or r.get("FriendlyName") for r in hardware}
    matches["usb_traces"] = (
        len(devices) >= 10,
        f"{len(devices)} distinct portable devices.",
    )
    length = policy_value(t, "minimum password length")
    limit = policy_value(t, "lockout threshold")
    digits = re.search(r"\d+", length)
    matches["weak_password"] = (
        bool(digits and int(digits[0]) < 10),
        f"Minimum password length = {length}",
    )
    matches["no_lockout"] = (
        limit.casefold() in {"never", "0"},
        f"Lockout threshold = {limit}",
    )
    for key, section, field, trigger in [
        ("unlicensed", "systemInfo", "LicenseStatus", "not licensed"),
        ("rdp", "Status", "RDPStatus", "yes"),
        ("autoplay", "AutoPlay", "Status", "enabled"),
    ]:
        value = str(first_row(t, section).get(field, ""))
        matches[key] = (value.casefold() == trigger, f"{field} = {value}")
    wireless = sum(
        str(r.get("ServiceName")).casefold() in {"bthserv", "wlansvc"}
        and str(r.get("InitialStatus")).casefold() == "running"
        for r in t.get("ServiceStatus", [])
    )
    matches["wireless_services"] = (
        wireless > 0,
        f"{wireless} wireless services active.",
    )
    public = sum(
        str(r.get("EveryoneAccess", "")).casefold()
        in {"read", "write", "full", "full control", "change"}
        for r in t.get("SharedFolders", [])
    )
    matches["open_shares"] = (public > 0, f"{public} shares with Everyone permissions.")
    return matches
