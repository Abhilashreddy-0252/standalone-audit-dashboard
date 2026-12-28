# The 42 tables

A machine is a computer identity. An audit is one point-in-time examination. A finding is one check result for one audit. This separation lets a new audit keep the previous score and review history.

```mermaid
erDiagram
 roles ||--o{ users : assigns
 machines ||--o{ audits : receives
 directorates ||--o{ audits : owns
 audits ||--|| review_checks : evaluates
 audits ||--o{ review_actions : tracks
 audits ||--|| audit_files : identifies
 audits ||--|| audit_scores : has
 audits ||--o{ audit_findings : contains
 audits ||--o| aud_systeminfo : stores
 audit_parameters ||--o{ audit_findings : defines
 audit_findings ||--o| resolutions : tracks
 audit_findings ||--o{ resolution_history : records
 users ||--o{ resolution_history : reviews
```

| Table | Responsibility |
| --- | --- |
| roles, users | Three permission levels and hashed passwords |
| machines | Unique identity using the serial number, falling back to the computer name |
| directorates | Shared directory of units |
| audits | Machine snapshot, dates, policy, metadata, source and sample flag |
| audit_files | File label and unique digest. Raw uploads are discarded after parsing |
| audit_parameters | Rule code, title and current weight |
| audit_findings | Result, evidence and historical weight for each check |
| audit_scores | Coverage, risk, score and weight totals |
| review_checks | Eight unscored observations and supporting text per audit |
| review_actions | Follow-up history by audit and check, including owner, due date, actor and stage |
| resolutions | Current state of each reviewed finding |
| resolution_history | Who changed each finding, when, with what note |
| application_settings | Current organization, thresholds and version |
| activity_logs | Login, import, settings and resolution events |
| generated_reports, generated_letters | Export metadata. Files are streamed directly to the browser |

The remaining 25 tables are named aud_ plus the lower-case section name. Each has an audit ID and one JSON array of the original rows, including additional fields. This differs from the earlier per-column section layout. It is a new database and does not migrate the old tables in place.

| Source sections | Contents |
| --- | --- |
| timestamps, functionmap, ErrorMessages | Collection timing, modules and errors |
| systemInfo, currentUser, localAdmins, localUsers | System identity and accounts |
| NetAdapters, Interfaces, EstablishedConnections, OpenPorts | Network inventory captured at audit time |
| PortableDevices, portabledevices2 | Portable device history |
| InstalledPrograms, RunningProcesses, StartUpPrograms, scheduledtasks | Software and process records |
| PasswordPolicy, AutoPlay, LastUpdate, AppliedGPO | Policies, update history and automatic media actions |
| SharedFolders, ConnectedShares | Hosted and connected shares |
| ServiceStatus, Status | Services, antivirus status, remote desktop and firewall fields |

For the full list of expected column names read services/sections.py. Review identities when reusing hardware, renaming machines or importing records with missing serial numbers. Equal fallback names link to the same history. Most recent means greatest audit timestamp, then greatest audit ID.
