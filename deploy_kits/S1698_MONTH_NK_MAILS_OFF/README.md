# S1698_MONTH_NK_MAILS_OFF — the parent, S804, 27-Dec-2026

**His words (15:03, 15:17):** NK Pathology in the month view's revenue from December, linked to NK's detail pages; the obsolete report mails to go — "they serve no purpose now", the Apps Script projects keep their other work.

**What changes on the server**
- `/root/finance/month_read.py` c48a9218 → TO: the month view's revenue gains **NK Pathology** from Dec-2026 — *Lab (net after discount and collection charges)*, *DTH — our share*, *Sugar tests*, a subtotal into the grand total. The figures are NK's own month page's (`lab_month.whole`), lab.db opened read-only. The head opens `/finance/lab/month?m=<month>`; links: month, work, patients, due, year. A fault says "NK Pathology: not read" on the page.
- `/root/finance/doctor_probe.py` 83f136ba → TO: the doctor no longer expects the three Apps Script report mails (Daily Clinic Report, Clinic Accounts daily, UPI reconciliation). The scripts' data stays watched by the legs *Google Sheets pull* and *bank statement match*.
- `/root/finance/freshness_legs.json` d774446c → TO: the legs *daily call digest* and *attendance mailer* out (56 → 54).
- root's crontab: four lines out — `att_mailer.py morning` (11:30), `att_mailer.py evening` (21:00), `daily_digest.py --pulse` (11:00), `daily_digest.py --digest` (21:30). The scripts stay on disk.

**Switched off in the Apps Script editor by the session (not in this kit):** the mail sends of DailyClinicReports (Daily Clinic Report), Clinic Accounting Reports (daily), UPI Reconciliation (the reconciliation mail), the Callback Tracker (call summaries, follow-up outcomes, unlogged calls, its own health mail). Every other job of those projects keeps running.

**Install:** his publish, then `publish S1698` in Termius. No restart.
**Undo:** `bash /root/deploy/repo/deploy_kits/S1698_MONTH_NK_MAILS_OFF/install_S1698_MONTH_NK_MAILS_OFF.sh --undo` (the files and the four cron lines back).
**Proof:** walk_s1698 18/18 on the new files, the live ones red; the rehearsal on a made-up root.
