# Reading a score

Each check deducts its full weight once when triggered. The example weights sum to 100. For example, an audit with only remote desktop and AutoPlay enabled loses 7 points. Its score is 100 × (1 − 7/100) = 93. A higher score means fewer weighted findings. It is not a probability.

| Code | Weight | Trigger in collected data |
| --- | ---: | --- |
| phone_180 | 10 | Recognized phone timestamp 0 through 180 days before audit |
| phone_365 | 5 | Same through 365 days, overlapping the first window |
| no_antivirus | 10 | No known product keyword in the installed program list |
| remote_tools | 8 | TeamViewer, AnyDesk or RustDesk name match |
| wifi_connected | 6 | Enabled wireless interface connected |
| wifi_enabled | 4 | Enabled idle wireless interface and no connected Wi-Fi |
| local_admins | 8 | At least two administrator entries matched to enabled local users |
| ifaces_connected | 5 | At least two enabled and connected interfaces |
| ifaces_idle | 4 | At least two enabled interfaces without a connection |
| usb_traces | 4 | At least ten distinct device identifiers across portable device lists |
| unlicensed | 3 | LicenseStatus reports Not Licensed |
| weak_password | 8 | Minimum password length below ten |
| no_lockout | 7 | Lockout threshold reports Never or zero |
| wireless_services | 4 | bthserv or wlansvc initially running |
| open_shares | 7 | EveryoneAccess indicates read, write, change, full or full control |
| rdp | 4 | RDPStatus reports Yes |
| autoplay | 3 | AutoPlay status reports Enabled |

The example product list recognizes Defender, Sophos and Bitdefender. Product names and device timestamps are indicators that require review. A match alone cannot establish unauthorized use. Missing fields, failed collection, nonstandard spellings or incomplete inventories can affect results. Check the raw records in Computers. Time windows use whole days from the supplied local timestamps. Avoid mixing time zones.

The dashboard assigns a score only for all 17 evaluated checks. Unknown evidence is grey. Incomplete audits stay visible and are excluded from score averages. Empty arrays in inventory sections can mean the tool found no entries. Omit an uncollected section or report an error explicitly. An override date uses 23:59:59 local time for that day.

The new example thresholds are Critical below 50, High from 50, Moderate from 75 and Low from 90. The administrator can change boundaries and weights for future imports. Detection predicates live in services/example_rules.py. Evidence checks and suggested actions live in services/scoring_engine.py.

The dashboard counts one latest report per machine. Average score uses the complete subset. Monthly trends average complete audits per month. Issue exposure divides computers with that finding, including manually resolved ones, by computers with that check evaluated. Open counts exclude marked resolutions. A new audit starts its own review history.
