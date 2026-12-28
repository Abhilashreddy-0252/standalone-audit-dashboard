# Setup and troubleshooting

## Quick start on Windows

1. Extract the ZIP completely into a writable folder. Install Python 3.12 or 3.13 with pip and the Python launcher. First-time package installation requires internet access.
2. Double-click **Start_Audit.cmd**. The first launch sets up a local Python environment. At the username prompt press Enter for admin. Choose a new password of at least 12 characters and type it twice. The password stays invisible as you type.
3. Keep the window open. Visit http://127.0.0.1:5000 and sign in. Select **Sample data** in the top bar to see 23 fictional machines, 123 reports and six groups. Imported data starts empty by design.
4. Open **Posture map**, select a red cell and enter a review note. Mark it resolved. The cell turns yellow and the original score stays unchanged. Reopen it by clicking again.
5. Under **Import audits** select sample_data/json/LAB-021.json, click Preview, then Import verified selection. For CSV choose CSV and select all files in sample_data/csv together. These are practice files. Upload them into a disposable database before starting real work.
6. Press Ctrl+C in the terminal to stop. Start_Audit.cmd restarts the same installation. Keep the instance folder private. It stores the local database and session key. Back up the stopped application database before changing versions.

The default quick start uses SQLite. Both database engines share the same tables. Choose MySQL before your first launch if you want to start there. Switching engines selects separate data and accounts.

## MySQL 8 setup

Open MySQL Workbench with an account authorized to create a fresh database. Run database/schema.sql and then database/seed.sql. Both scripts are repeatable on a matching schema. The scripts create audit_portfolio and basic policy records. Use a new database for this demonstration.

Create a dedicated local account using your own unique password, replacing the example placeholder below. Do not use an existing production database.

```sql
CREATE USER 'audit_portfolio_user'@'127.0.0.1' IDENTIFIED BY 'REPLACE_WITH_PRIVATE_PASSWORD';
GRANT SELECT, INSERT, UPDATE ON audit_portfolio.* TO 'audit_portfolio_user'@'127.0.0.1';
```

In PowerShell inside the extracted folder, create the settings file once and edit it. Put the same password in DB_PASSWORD, quoted if it contains spaces or #. Keep .env private.

```powershell
Copy-Item .env.example .env
notepad.exe .env
.\Start_Audit.cmd
```

The launcher checks the schema. The limited account requires all tables to exist first. If using the CLI to initialize an empty database instead, use an authorized setup account with CREATE and INDEX privileges for that step and switch back to the limited account afterward.

## Manual PowerShell setup

Use this alternative if you want to run each step yourself. The application reads .env automatically. Without .env it uses SQLite.

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m flask --app app init-db
.\.venv\Scripts\python.exe -m flask --app app create-admin admin
.\.venv\Scripts\python.exe -m flask --app app seed-demo
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe app.py
```

Use create-admin only for a new username. Running seed-demo again skips identical demo files. For a clean installation without sample data omit seed-demo and use app.py after creating the account. Dependencies install once. Fonts, Bootstrap, icons and Chart.js are bundled for offline use.

## Where to look

- app.py handles authentication and program startup. launch.py handles interactive first-run setup.
- templates and static hold the browser interface. routes/api.py handles browser requests.
- services/parser.py validates input. services/example_rules.py defines the demo checks. services/scoring_engine.py checks evidence quality and computes scores.
- db.py defines the tables. repositories/audits.py links reports, scores, evidence and history. services/reports.py streams downloads from memory.
- database contains the MySQL scripts. Run python -m database.build_sql to regenerate them in a development copy.
- docs covers architecture, database relationships, scoring, user instructions and APIs.

## Troubleshooting and scope

- Blank dashboard after login means the current workspace has no imports. Select Sample data or import a report. If the samples are missing, run seed-demo.
- Connection refused means the MySQL service, host or port needs checking. Access denied means you should verify the local MySQL account, its host and grants. Workbench is a client and requires the MySQL server.
- If port 5000 is busy, close the earlier instance. Reload the page after a session or CSRF timeout.
- If package setup fails, check Python and internet access, then use the manual installation commands. Reinstall dependencies after replacing requirements.txt.
- Use a trusted single-user workstation with controlled disk access. Local storage is unencrypted. Restrict the project folder and backups. Only load data permitted for this machine. The three roles share one installation and all its directorates. This is a local development build, without production security certification, TLS termination or multi-tenant isolation.
- No original audit files, database passwords or internal letterhead are bundled. The synthetic files are for learning. Avoid publishing the project or internal reports without authorization.
