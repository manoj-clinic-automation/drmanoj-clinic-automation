# S1419_CALL_LIST_NEWEST_PROC (the parent, S726, 16-Dec-2026) -- two faults of the call list, on his word of 17:20
**1 · The recent long-overdue patients were never called.** The day's call list holds 120. Near follow-ups come first; the places left went to the OLDEST long-overdue
patients (rule S103). On 16-Dec all 35 on the list were due 17 to 22-Oct, and nobody due 23-Oct to 05-Dec was on it. Now the places left go first to the patients sent
back to staff (as before, never dropped), then to the NEWEST. `/root/followup_tracker/processor.py` 64824680 -> TO_PINS.
**2 · Yesterday's procedure patients were on nobody's list.** The feed's rows were closed as 'came' by the procedure's own visit, and an afternoon export put today's
procedures in their place. Now read from `patient_visit` (had_procedure, the last clinic day before today, at most 3 days back) and shown as 'Procedures — yesterday',
first among Shavez's follow-ups. Setting PORTAL_STAFF_CALLS_PROCEDURE (default "shavez"). `/root/portal/calls_staff.py` 5845d03b -> TO_PINS.
**Unchanged:** the 120, the near follow-ups and their order, three tries, the other logins' lists and pages (byte for byte). **Not in this kit** (they wait for his FINAL):
Alisha's overdue and Shavez's lapsed groups, newest first on the screen.
**Proof:** walk_s1419.py 12/12, the old files 8 red; installer rehearsed.

**The one line (VPS):**

    cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1419_CALL_LIST_NEWEST_PROC/install_S1419_CALL_LIST_NEWEST_PROC.sh
