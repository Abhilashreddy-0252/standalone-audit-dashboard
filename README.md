# Standalone Audit Dashboard

**Review Windows audit reports, assign follow-ups and verify what changed on the next audit.** This local Flask application turns JSON and CSV files into a searchable history for each computer.

[View the sample PDF](docs/sample-brief.pdf) · [Try the 90-second demo](DEMO.md) · [Explore the API](docs/api_documentation.md) · [See the architecture](docs/architecture.md)

![Dashboard with a six-month score trend, machine risk distribution and priority review list](docs/images/dashboard.png)

## What counts as a verified change?

In November, the public firewall profile on **LAB-003** was disabled. In December the next report showed it enabled. The dashboard labels the change **Cleared**. A missing field would leave the result **Unknown**. An auditor can also mark a finding resolved, but that decision stays separate from the original reading.

![Side-by-side comparison showing the public firewall changing from disabled to enabled](docs/images/compare.png)

## What you can try

| Question | Where to look |
| --- | --- |
| Which issues have returned? | Filter the review queue by **Repeat**, priority and directorate. |
| Which computers lack evidence? | Open **Demo cases** to compare reports with 17, 16 and 15 evaluated checks. |
| Who owns the next step? | Assign a reviewer, set a due date and record a follow-up without rewriting history. |
| What should I share at a review meeting? | Generate a one-page PDF or export the queue to Excel or CSV. |

<details>
<summary><strong>Explore the dark-mode posture map</strong></summary>

Each row is a computer. Each cell opens the evidence for one check.

![Posture map with individual check results and state key](docs/images/map.png)

</details>

## Run locally

Use Python 3.12 or 3.13. On Windows, extract the project and double-click **Start_Audit.cmd**. The first run installs dependencies and asks you to create an administrator. Press Enter to use the name `admin`, then choose a password of at least 12 characters.

On Linux or macOS, run the following commands from the repository root.

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python launch.py
```

Open [localhost](http://127.0.0.1:5000), sign in and choose **Sample data**. The demo generates 123 reports for 23 fictional computers. The imported workspace starts empty. Stop the server with Ctrl+C.

## How it works

```mermaid
flowchart TD
  A[JSON or CSV] --> B[Validate and deduplicate]
  B --> C[17 weighted checks]
  B --> D[8 review indicators]
  C --> E[(SQLite or MySQL)]
  D --> E
  E --> F[Compare latest two audits]
  F --> G[Review queue]
  F --> H[Reports and charts]
  G --> I[Follow-up history]
  I --> E
```

- **Backend** uses Python, Flask, SQLAlchemy and Waitress. SQLite runs by default. [MySQL setup](docs/setup.md) is optional.
- **Frontend** uses JavaScript, Bootstrap and Chart.js with bundled assets.
- **Evidence** stays attached to the audit and its scoring policy. The dashboard reads at most two detailed assessments per computer and a compact timeline for trends.
- **Reporting** uses ReportLab, openpyxl and python-docx. Credentials and generated databases stay outside the repository.

## Testing and design notes

```bash
python -m pytest -q
```

The suite covers permission checks, duplicate uploads, date boundaries, incomplete evidence, follow-up history, policy snapshots and downloads. [GitHub Actions](.github/workflows/tests.yml) is configured for Python 3.12 and 3.13.

[Score calculation](docs/audit_parameters.md) · [Review rules](docs/review.md) · [Database design](docs/database_design.md) · [User guide](docs/user_manual.md)

## Scope

This portfolio edition uses synthetic examples and illustrative rules. It reads reports selected by the user. It does not scan computers or apply fixes. All signed-in roles can see the same workspace. Use fictional data only. The local database is unencrypted. Keep credentials, private reports, exports and backups out of Git.

Bundled frontend libraries and fonts retain their [license notices](static/vendor).
