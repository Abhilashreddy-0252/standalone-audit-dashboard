# Audit review rules

Review an imported report against an earlier report from the same source. A serial number identifies a machine when present. A hostname fallback can group reports for browsing. Comparisons require matching nonempty serials and a strictly earlier timestamp. Validate serial uniqueness and local clock conventions before relying on comparisons.

## Five comparison results

| Latest | Prior | Name | Meaning |
| --- | --- | --- | --- |
| Hit | Pass | New | First observed since the previous report |
| Hit | Hit | Repeat | Detected on both dates |
| Pass | Hit | Cleared | A later report contains a pass |
| Hit | Unknown or no comparable audit | Unconfirmed | No defensible baseline for calling it new |
| Unknown | Any or none | Unknown | Missing or unreliable current evidence |

Other passes appear in the individual report. Counts describe checks, so one machine can appear many times. The 180-day and 365-day phone indicators can overlap. Time windows can also expire without human action. Cleared means the rule no longer fired on the reported evidence. Confirm remediation separately.

## Eight proposed checks

| Evidence | Detection | Priority weight |
| --- | --- | --- |
| Status.FirewallDomainProfile | Disabled | 7 |
| Status.FirewallPrivateProfile | Disabled | 7 |
| Status.FirewallPublicProfile | Disabled | 7 |
| Status.USBStorStatus | Enabled | 5 |
| LastUpdate.InstalledOn | Most recent date over 30 days before audit | 5 |
| localUsers.Username and Enabled | Account named Guest is enabled | 7 |
| ErrorMessages.ErrorMessage | At least one recorded error | 4 |
| systemInfo.SerialNumber | Missing or recognized placeholder | 3 |

An enabled storage setting does not prove a device was used. An account can be renamed or localized. A recent update does not prove all required patches are present. Invalid or future update dates, ambiguous profiles and absent Guest records produce Unknown. An empty ErrorMessages array means zero reported errors. A missing section cannot confirm that. Confirm the collector's encoding of enabled and disabled before relying on any indicator.

The public CERT-In Guidelines on Information Security Practices for Government Entities, section 10.1, provide context for firewall and removable-media reviews. See https://www.cert-in.org.in/Downloader?fileName=CIGU-2023-0001.pdf&pageid=6&type=2 . The check logic, 30-day interval, weights, P1 through P3 labels and risk thresholds are local demonstration choices. No internal policy is assumed.

## Three priorities and a follow-up

P1 covers weights 7 or higher and repeats of weights 4 to 6. P2 covers other weights 4 to 6. P3 covers lower weights. Original checks use the weight saved at audit time. The extra weights affect priority only. The machine score and risk classification use the original checks.

The review queue includes reported hits even when a person marked one resolved. Each follow-up records an owner label, due date, stage, comment, actor and UTC timestamp. Dates are checked against the browser's local date. Assignment never sends mail. A newer audit supersedes the queue entry and starts a fresh review. Open the old audit to see its full history. Records are appended through the application. A database administrator can still modify them.

This prototype shares data among signed-in roles and stores local files without application-level encryption. Before operational use, agree on permitted data, authorization boundaries, approved installation media, retention and backup handling. No live scanner or automated remediation is included.
