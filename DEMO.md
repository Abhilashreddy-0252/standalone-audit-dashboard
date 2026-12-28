# A 90-second tour

Start the app from the [setup guide](docs/setup.md) and choose **Sample data**.

1. **Check the denominator.** The 23 computers have 123 historical reports. The mean score of 63.3 uses 20 complete latest reports. Three latest reports have missing evidence and are excluded.
2. **Follow a change.** Click **Cleared**, enter **LAB-003**, select **Proposed** and click **Review**. The November report shows the public firewall disabled. The December report shows it enabled.
3. **Inspect an incomplete case.** Click Dashboard, then Demo cases. LAB-031 has 17 scored checks. LAB-032 is missing local user evidence. LAB-033 lacks the password policy section. Their respective coverage is 17, 16 and 15.
4. **Assign work.** Go to Review queue, choose Repeat and open a P1 finding. Enter a fictional owner, due date and note. Save, refresh and filter by Assigned. A new audit keeps its own follow-up record.
5. **Share a summary.** Download the management brief or open Reports and export the review queue as XLSX.

For a separate import exercise, preview sample_data/json/LAB-021.json. Import it twice. The second attempt should be identified as a duplicate.
