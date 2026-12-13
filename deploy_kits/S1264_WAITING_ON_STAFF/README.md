# S1264_WAITING_ON_STAFF — K1 of the console build: Waiting on staff (the parent, S688, 13-Dec-2026)

His FINAL 15:32 IST on mock-up https://claude.ai/artifact/Gf3dwM8bLqctqmjaw7ZrU5 (board Main + Notification); his word 15:42 IST: the hour runs from each person's ACTUAL punch — what they finish inside it never reaches him; and the console refreshes itself. Plan: `claude/S682_ESCALATIONS_PLAN.md`. Closes F-1957.

**What changes (the parent's files only)**
- NEW `/root/finance/escalate.py` — the cadence. Every staff line on the lists (DUTY_MAP + the duties file, read as the console reads them) gets a class (A/C: open from an earlier day; D/W/M: past its own allowance). It is flagged 1 hour after that person's first punch today. With no punch, the stand-in's punch + 1 h is used; with nobody by noon, 12:00. Bhati is fixed at 10:30. Amir with no punch uses his 'AnyDesk se kaam' tap + 1 h. Nothing is flagged on Sundays or on days marked not sitting. ONE push to him per person per day: one job opens its page, and two or more open the console on that person's lines. Lines that the Docterz export alert, the X-ray photo reminder, export_watch or owner_notice already push are shown but never pushed twice. It writes only `esc_action` (his taps, name and time) and `esc_push` (one row per person per day).
- `/root/finance/owner_console.py` d841c472 — one appended block: the section **Waiting on staff** right under Needs you (a punch strip, Flagged to you, Coming up, On time folded), and the act door `POST /finance/console/api/act` (behind the console's own gate).
- `/root/finance/owner_console.html` 1662c51a — the buttons Open · Remind now · Tomorrow · I've handled it · Give to <stand-in> (no confirm dialog); `#w-<person>` opens that person's line; a fresh reading every 2 minutes while the page is open; "Updated HH:MM · auto" at the top.
- crontab: `# S1264_ESCALATE` (one run at a time) every 5 minutes, 08:00–20:55, Mon–Sat. clinic-finance is restarted (the act door).

**Off switch:** `/root/finance/_off/S1264_OFF` (or ALL_OFF) — no push and no notification; the section still shows.

**One line (the VPS):**
```
cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1264_WAITING_ON_STAFF/install_S1264_WAITING_ON_STAFF.sh
```
**Undo:** the same script with `--undo`. Both console files come back from `.bak_S1264_*`, escalate.py is set aside, the cron line is removed, and finance is restarted.

**Proof:** a made-up walk 36/36 twice; control on today's files 1/36 (red as it must be); the TOs remade from the live bytes; a live-shape run on the 13-Dec database copy (Mon 14-Dec 12:30: 25 lines flagged across 7 lists, 7 pushes, dry); the whole console reading built with the new section in 6.8 s.
S1264_WAITING_ON_STAFF · the parent S688 · 13-Dec-2026
