# Local API

Sign in through the browser. Calls use the Flask session cookie. Send the current data-token value from the page body in X-CSRFToken for every write, including downloads. Keep the token private. GET requests use query parameter demo=1 for samples, default 0 for imports. Numeric report IDs identify individual audits, while machine IDs link several dates.

| HTTP request | Purpose and fields |
| --- | --- |
| GET /api/dashboard, /api/machines, /api/posture | Shared dashboard response with latest machines, checks, timeline, counts, policy, units and review queue |
| GET /api/machines/{id}, /api/audit-history/{id} | Machine history ordered newest first |
| GET /api/report/{id} | One audit, metadata, policy snapshot, section rows and review log |
| POST /api/brief | Download one PDF for the workspace selected with demo=1 or demo=0 |
| POST /api/actions | Pass aid, code, stage, owner, due (YYYY-MM-DD) and note in JSON. Include demo=1 for sample reports. Auditors and administrators only |
| POST /api/upload | Multipart files, optional directorate, audit_date and preview=1 |
| POST /api/upload-csv | Same fields with named section CSVs for a single audit per folder |
| GET /api/resolutions | Workspace action log |
| POST /api/resolutions | JSON with finding_id, resolved boolean and note |
| GET /api/parameters | Rule IDs, codes, evidence section, weight and action |
| PUT /api/parameters/{id} | Administrator JSON with integer weight |
| GET /api/settings | Administrator user list and recent activity |
| POST /api/settings | Administrator actions policy, directory, user and update |
| GET /api/reports | Available report types and formats |
| POST /api/reports/generate | kind (including Review queue), format, optional unit, audit ID for Individual |
| POST /api/letters/generate | audit, reference, text and format pdf or docx |

Uploads return results per JSON or CSV group, with preview, inserted, duplicate or failed status. A failed group does not undo a separate successful one. CSV file names are section names, for example systemInfo.csv. The first row contains headers. Use one consistent machine and audit period. The original attachment files and optional roster PDFs are outside this importer.

Example in your signed-in local browser console to read samples

```js
const summary = await fetch('/api/dashboard?demo=1').then(r=>r.json())
console.table(summary.machines.map(({hostname,score,risk})=>({hostname,score,risk})))
```

Errors include 400 for invalid input or expired CSRF, 401 for an expired session, 403 for insufficient role, 404 for missing records, 409 for conflicts, 413 for oversized requests and 503 for database errors.
