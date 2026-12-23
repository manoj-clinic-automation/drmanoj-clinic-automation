# S1558_LAB_REPEAT_LIST (NK Pathology, session 759, 23-Dec-2026; his "B ok" of 22-Dec and his "Ok" 06:51 on mock-up v1, https://claude.ai/artifact/SRfbkWijjsstyWTGFqVPuD)

* One page for him and Dr Bhawna, `https://followup.dr-manoj.in/finance/lab/repeat`: who is due a repeat HbA1c, TSH, vitamin D or B12. **A list to look at. Nothing is sent, nothing is written.**
* The rule: HbA1c 6.5 % or more -> 3 months, 5.7 - 6.4 % -> 6 months; TSH outside the report's range -> 3 months; vitamin D below 30 ng/mL -> 3 months; B12 below the report's range -> 3 months.
  Only a patient's latest result; one booked for the test again at NK since is not listed. DTH, the schemes and the collection centres are left out. Due now (last 60 days) . in the next 30 days . late (60 days to a year).
* Can we reach them: reception's entry (said yes, or not), else the clinic's own number by the clinic ID when the first name agrees. Last four digits only.

New: `lab_repeat.py`. Changed: `lab_door.py` (one MOUNTS line). `walk_s1399.py` counts 38 mounts. No crontab line, no table, no setting.
Install: `publish S1558`. Undo: `bash undo_s1558.sh`. Every name and number in the walks is made up.
