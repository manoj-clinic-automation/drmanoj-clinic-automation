# S1462_REPORT_RIGHT_PATIENT (the parent, S735, 18-Dec-2026): a lab report goes only to the patient whose name is on it. D1528, F-2296

`slip_log.py` f450635f -> see TO_PINS, one block at the end; `records.py` 1d78d004, one number (14 -> 30); `claude_code_briefs/DUTY_MAP.json` v39, the two blood
lines 14 -> 30 days (live at the git pull).

- **Held.** A report whose name is not its clinic ID's patient leaves that record (`record_file` void, table `lab_hold`) and closes nobody's test. Report baaki
  asks on top: "Yeh report <naam> (<ID>) ki hai?" Haan / Nahi; under Nahi: the other likely patients, a typed ID, "... ki hi hai". Wapas for two days.
- **Thirty days for both:** a late report clears its line as long as the line is on the list.
- **A bracket not closed** in the mail's subject still gives its ID; an ID with one digit too many is offered, never filed by itself.
- **The install's one data step** files what already lies on a wrong ID when ONE patient has the name and a test waiting; the rest wait for a tap.

Walk 32/32 on made-up patients (IDs 9999xxxx) in a copy; the old files red. `BOX_TO=<file>` writes the made-up box for a look.
Undo: `--undo`; what was filed stays filed.
