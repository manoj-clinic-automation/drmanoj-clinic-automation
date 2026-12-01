# S1041_BILLS_BESIDE_ATTENDANCE — Shivani's November bills beside the attendance sheet (01-Dec-2026, Sanjeevni session 585)

**The owner (12:18 IST):** "shivani page — should display next to attendance sheet on 1st, and where does her corrections open — next to
attendance corrections, give mockups." Mock-ups https://claude.ai/artifact/UtHKcD163QFzFkaqdwpa5U — **"mockups ok" 12:42**.

## What changes (four files; two are the parent's — PLANNED on the board, told at the close)
* `finance/aaj_duties.json` 90233998 → 67684e6c (parent's) — two fetch duties, right after the attendance ones: `reception.bws_print`
  (door /finance/porders/bws/print) and `reception.bws_mark` (door /finance/porders/bws), both read from /finance/porders/bws/api/line.
* `finance/aaj_seed.py` 7de34a70 → ca742adf (parent's) — one block at the end: reception's panel (Alisha, Shivani) gets the two lines under
  their attendance twins (print under the sheet print; milan under the ticks), switched on. (If the owner has edited reception's panel, new
  lines arrive switched off at the end — the installer says so.)
* `finance/purchase_statement.py` e11c870a → a241eb87 (Sanjeevni's) — GET /finance/porders/bws/api/line: while a month waits at reception's
  step, both lines open with the month and the count ("November ke bill ki list print kijiye — 77 bill …", "Bill milan (November): …");
  0 for anyone not on bws.reception_logins and once she sends the month to Darpan. Opened with ?from=attcorr the page carries
  "← Attendance correction".
* `staff_register/att_correction.py` 448de63a → ae6435be (parent's) — one block at the end: reception's attendance correction screen shows
  a "<Month> KE BILL · MILAN" card (List print · Alag wale bill likhiye →) right after the sheet card (and on a month with nothing to correct),
  from November 2026; never on Shavez's check screen or the owner's (it shows on the enter screen whoever opens it, and stays after the
  month is sent -- its links then open the month as it stands).

## Proof
walk_s1041.py 11/11 on the 01-Dec copy (control: the live files, 1/11). Rehearsal 9/9.

## Install
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1041kit && \cp -rp /root/deploy/repo/deploy_kits/S1041_BILLS_BESIDE_ATTENDANCE /tmp/s1041kit && bash /tmp/s1041kit/install_S1041_BILLS_BESIDE_ATTENDANCE.sh`
Undo: `bash /root/deploy/repo/deploy_kits/S1041_BILLS_BESIDE_ATTENDANCE/undo_s1041.sh`.
