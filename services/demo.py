import json, random, csv
from datetime import datetime, timedelta
from services.parser import parse
from services.sections import SECTIONS
from repositories.audits import save
from config import ROOT

UNITS = ["Engineering", "Operations", "Finance", "Research", "Administration"]


def sample(i, m):
    end = datetime(2026, m, 1 + i % 22, 10, 15)
    rand = random.Random(i * 123 + m)

    def flag():
        return rand.random() < ([0.08, 0.17, 0.33, 0.55, 0.85][i % 5] + (12 - m) * 0.03)

    host = f"LAB-{i:03}"
    ip = f"192.0.2.{i}"
    t = {k: [] for k in SECTIONS}
    t["systemInfo"] = [
        dict(
            Hostname=host,
            PrimaryIP=ip,
            SerialNumber=f"TEST-{i:04}",
            OSName="Windows 11 Pro" if i % 4 else "Windows 10 Pro",
            LicenseStatus="Not Licensed" if flag() else "Licensed",
            auditTimestamp=str(end),
        )
    ]
    t["timestamps"] = [dict(Hostname=host, AuditEndTime=str(end))]
    t["InstalledPrograms"] = [dict(ProgramName="Editor" if flag() else "Defender")]
    if flag():
        t["InstalledPrograms"].append(dict(ProgramName="AnyDesk"))
    t["Interfaces"] = [
        dict(InterfaceName="Ethernet", AdminState="Enabled", State="Connected")
    ]
    if flag():
        t["Interfaces"].append(
            dict(
                InterfaceName="Wi-Fi",
                AdminState="Enabled",
                State="Connected" if flag() else "Disconnected",
            )
        )
    if flag():
        t["Interfaces"] += [
            dict(
                InterfaceName="LAN " + str(n),
                AdminState="Enabled",
                State="Disconnected",
            )
            for n in range(2)
        ]
    t["localUsers"] = [
        dict(Username="staff", Enabled=True),
        dict(Username="support", Enabled=flag()),
    ]
    t["localAdmins"] = [dict(Name=x["Username"]) for x in t["localUsers"]]
    if flag() or i == 3:
        t["PortableDevices"] = [
            dict(
                FriendlyName="Android phone",
                DeviceName="Mock handset",
                lastWriteTimeAsPerReg=str(
                    end - timedelta(days=45 if i == 3 or flag() else 218)
                ),
            )
        ]
    if flag():
        t["PortableDevices"] += [
            dict(FriendlyName="Flash disk", DeviceName="Demo" + str(n))
            for n in range(10)
        ]
    t["PasswordPolicy"] = [
        dict(PolicyName="Minimum password length", PolicyValue="6" if flag() else "12"),
        dict(PolicyName="Lockout threshold", PolicyValue="Never" if flag() else "5"),
    ]
    t["ServiceStatus"] = [
        dict(ServiceName="bthserv", InitialStatus="Running" if flag() else "Stopped")
    ]
    if flag():
        t["SharedFolders"] = [dict(ShareName="Example", EveryoneAccess="Read")]
    t["Status"] = [dict(RDPStatus="Yes" if flag() else "No")]
    t["AutoPlay"] = [dict(Status="Enabled" if flag() else "Disabled")]
    t["Status"][0].update(
        FirewallDomainProfile="Disabled" if i % 9 == 0 else "Enabled",
        FirewallPrivateProfile="Enabled" if i % 8 else "Disabled",
        FirewallPublicProfile=(
            "Disabled" if (i == 3 and m == 11) or i % 7 == 0 else "Enabled"
        ),
        USBStorStatus="Enabled" if i % 4 == 0 else "Disabled",
    )
    t["localUsers"].append(dict(Username="Guest", Enabled=i % 11 == 0))
    t["LastUpdate"] = [
        dict(InstalledOn=(end - timedelta(days=(i * 7 + m) % 45)).date().isoformat())
    ]
    if i % 13 == 0:
        t["ErrorMessages"] = [
            dict(FunctionName="Example", ErrorMessage="Demo collection interrupted")
        ]
    if i == 20 and m == 12:
        del t["Status"]
    return dict(
        auditMetadata=dict(
            Hostname=host,
            AuditEndTime=str(end),
            PreferredIP=ip,
            ToolVersion="Synthetic",
        ),
        tables=t,
    )


def demo_cases():
    for i in (31, 32, 33):
        doc = sample(i, 12)
        if i == 32:
            del doc["tables"]["localUsers"]
        if i == 33:
            del doc["tables"]["PasswordPolicy"]
        yield doc["auditMetadata"]["Hostname"] + ".json", doc


def seed(c):
    for name, doc in demo_cases():
        save(
            c,
            parse([(name, json.dumps(doc).encode())], "JSON"),
            name,
            "Demo cases",
            "demo",
            True,
        )

    for m in range(7, 13):
        for i in range(1, 21):
            name = f"demo-{i}-{m}.json"
            save(
                c,
                parse([(name, json.dumps(sample(i, m)).encode())], "JSON"),
                name,
                UNITS[(i // 5 + i) % 5],
                "demo",
                True,
            )


def examples():
    for i in (21, 22, 23):
        (ROOT / f"sample_data/json/LAB-{i:03}.json").write_text(
            json.dumps(sample(i, 12), indent=2), encoding="utf8"
        )
    for section, rows in sample(24, 12)["tables"].items():
        with (ROOT / f"sample_data/csv/{section}.csv").open(
            "w", newline="", encoding="utf8"
        ) as file:
            writer = csv.DictWriter(file, fieldnames=SECTIONS[section])
            writer.writeheader()
            writer.writerows(rows)
