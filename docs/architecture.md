# How a report becomes a dashboard row

The browser sends an existing file to Flask. The parser translates it into two parts. The metadata describes the computer and date. The tables contain observations such as installed software. A check turns those observations into a finding, a pass or an unknown result. The repository saves all the related rows together. A failed transaction leaves the earlier reports intact.

## System architecture

```mermaid
flowchart TD
 B[Browser] --> W[Flask and login]
 W --> U[Import and preview]
 W --> Q[Reports and review]
 U --> E[Checks and scoring]
 E --> R[Audit repository]
 Q --> R
 R --> D[(MySQL or SQLite)]
```

## Data flow

```mermaid
flowchart TD
 J[JSON] --> P[Validate]
 C[CSV group] --> P
 P --> M[Metadata and tables]
 M --> A[Assessment]
 M --> S[(Audit history)]
 A --> S
 S --> V[Dashboard and exports]
 S --> F[Finding review]
 F --> L[(Resolution log)]
```

## Import activity

```mermaid
flowchart TD
 I[Choose files] --> V{Valid report?}
 V -->|No| X[Show error]
 V -->|Yes| P[Preview]
 P --> U[Confirm import]
 U --> D{Known digest?}
 D -->|Yes| K[Skip duplicate]
 D -->|No| C[Score and store]
 C --> R[Refresh inventory]
```

## Resolution sequence

```mermaid
sequenceDiagram
 participant A as Auditor
 participant B as Browser
 participant F as Flask
 participant D as Database
 A->>B: Enter review note
 B->>F: Submit finding ID and status
 F->>D: Check finding and prior state
 D-->>F: Current state
 F->>D: Save status and append history
 F-->>B: Confirm transaction
 B->>F: Reload dashboard
 F-->>B: Updated counts
```

## Components

```mermaid
flowchart TD
 App[app.py] --> API[routes/api.py]
 API --> Parser[services/parser.py]
 API --> Repo[repositories/audits.py]
 API --> Docs[services/reports.py]
 API --> Brief[services/brief.py]
 Repo --> Review[services/review.py]
 Docs --> Repo
 Repo --> Scores[services/scoring_engine.py]
 Scores --> Ref[services/example_rules.py]
 Repo --> DB[db.py]
```

The dashboard loads a compact history for charts and selects at most two detailed assessments per machine. It batches the 25 section reads into a single SQL UNION ALL when an individual report opens. A separate row stores the eight new observations for each imported audit. Review actions are appended without rewriting the observations.

## Deployment

```mermaid
flowchart TD
 subgraph Local workstation
 Browser -->|Loopback port 5000| Waitress
 Waitress --> Flask
 Flask -->|Quick start| SQLite[(Private instance file)]
 Flask -->|MySQL mode| Server[(MySQL 8)]
 Flask --> Resources[Local CSS, JS and fonts]
 end
```

Keep the service bound to 127.0.0.1. There is no remote agent, email delivery, internet analytics or external document processing. The launch script uses the internet only to install packages on first setup.
