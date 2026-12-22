# START HERE — SESSION 756 — written at the S753 close (the NK Pathology chat), 22-Dec-2026, evening

**Project: NK PATHOLOGY (the lab's chat).** Open in a fresh chat in this project, linked to manojz. **Model: Opus.**

1. **The open:** the CURRENT `OPEN_ROUTINE` — connections; **session 756 is RESERVED for the NK Pathology chat** (a pinned write on `board/_numbers` as the first act). First line of every reply: **NK PATHOLOGY chat · S756**. Never run `git` in the device shell. Read the day page.
2. **First read (nothing to build):** the day page: `lab_register.py` 01d5fa75 · `lab_door.py` d423ce2b · `lab_correct.py` af3dcfad CONFIRMED by the 23-Dec bundle (DECLARED-PENDING at this close). From his login, read only: `https://followup.dr-manoj.in/finance/lab/register` — left, saved, "No slip found"; every card's ticks (none on another patient's test); Correct in Labmate's `hipd` lines.
3. **What he or the staff found in the 74 cards comes first** (a wrong tick, a test missing, an IPD) — fixed before anything new.

## The work (D1607) — his words 22-Dec 17:18

**"Setting up the lab mobile number like we have set up the reception mobile number with its MacroDroid money system and automation pipeline for sending related WhatsApp messages through it."** (Un-parks D1544's WhatsApp from the lab phone.)

**Read whole first (the parent's — read only; a PLANNED line on `board/_numbers` before touching any):** the Runbook §2A S754 line (the reception phone: S1533 sign-in, S1535 – S1541 recordings, macro, call trace, press log, alerts; S1543 Hindi alerts) and those kits' READMEs; `/root/portal/phone_desk.py`, `phone_rec.py`, `phone_alert.py`, `call_press.py` from the newest bundle; `deploy_kits/PC_KITS/macrodroid/receptionmobile/` and the bank-SMS macro (F-903, `PC_KITS/macrodroid/foldphone/`); `/root/wa/` — MyOperator sending, templates, `wa_inbox/send_log.jsonl` (Runbook §3: "Sending through MyOperator"). NK's own: `lab_send.py` (a message to one patient from the lab phone), `lab_call.py`, `lab_pay.py` (the one road of a payment).

**How (Claude's call, stated in one line):** a plan inline, then a mock-up with made-up names, for his look before any build — what the lab phone's money messages become (a payment matched to a patient's bill, the day statement), which WhatsApp messages go from it and when (report ready, payment received, DTH …), who holds the phone (as reception's: by the punches), what the staff press. Reuse the parent's pipeline, never a copy; NK's part in `lab_*.py`. Ask him only for what he holds: the phone in hand, MacroDroid installed, the number into `D:\Downloads\margsync\_config\` (never in chat or the repository).

**Then:** the daily DTH records (D1605 — Runbook §2N item 3; `claude/S753_DTH_RECORDS_DAILY_PLAN.md`) · S747's list.

4. **The papers:** `S753_DTH_RECORDS_DAILY_PLAN.md`, Book **v26**, the Runbook §2N, `S753_BUILD_BRIEF.md`.
5. **Rules:** Labmate never written; no patient-bearing file through the cloud workspace; a mock-up carries made-up names only; no patient name or IPD in the repository; a staff login is used to READ only; staff screens Hindi, his English; nothing on others' files without a PLANNED line; no `alert()` / `confirm()`; a kit carries every file its earlier walks import (F-2380); each card read live before the staff start (F-2383); a staff form asks only what the staff hold (F-2362); chat short; no technical questions to him. One kit at a time: `publish S####` in Termius; or `D:\dr-manoj-git\drmanoj-clinic-automation\PUBLISH_ALL.bat`, then the server line the kit names.
6. **An install stopped?** Read its log first (F-2342): `grep -E '^!!|^\[|RED' /root/deploy/S####_install.log | cut -c1-700`

*Written at the S753 close, 22-Dec-2026, 17:2x IST.*
