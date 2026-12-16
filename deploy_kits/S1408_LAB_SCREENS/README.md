# S1408_LAB_SCREENS — NK Pathology, session 721, 16-Dec-2026

The six lab screens the owner approved at 13:56 (mock-up v3), his words of 13:46 / 13:54, and the critical values (his 14:11, with the parent's board message `parent_S723_nkpath_critical`).

| file in `/root/finance` | from | what changed |
|---|---|---|
| `lab_look.py` | NEW | the one look (colours, bold, background; sizes unchanged), compact rows, one-line top bar, "14 Dec, 4:49 pm", the lab PC's red Hindi line and the foot line |
| `lab_critical.py` | NEW | the ONE list of critical values; a value goes only when a corrected report was PRINTED (Labmate's own log: saved again, then printed) or Dr Bhawna approved it |
| `lab_staff.py` | 3d70754b | the morning list: the 7000 / 8000 sugar series is never asked an IPD, receipt or company; an open IPD of the same name is offered; IPDs open since before the app, two a day |
| `lab_alerts.py` | 2b0daa4d | alerts grouped Critical . Late . Test not entered . To know, "Cleared by itself today"; phones: critical value (Dr Bhawna, Ranjit, Sukhveer), lab PC silent (the owner) |
| `lab_journey.py` | 3dc5675d | alerts close by themselves; a bill with no test is not late; FNAC / PAP / biopsy have no fixed time; the owner's or Dr Bhawna's "not to take" is final; dates as "14 Dec" |
| `lab_journey_web.py` | 77575517 | the lab's pages, her desk, reception; the report card's two layers folded into one; sugar counts; Agilus, Balance, PS |
| `lab_bhawna.py` | b0d604b6 | feeds: `strip_line` on every row, `sugar`, `critical` from the one list |
| `lab_staff_fast.py` | 9e28a85a | the staff home's feed carries `critical` |
| `lab_collect.py` | 7e360819 | the next slip counts Labmate's Req. No; the four ranges off the screen; pages refresh when the lab PC goes / comes back |
| `lab_activity.py` | a9bffba0 | one cut of a bill (BR + M within 5 min) = one card |
| `lab_staff_push.py` | dd2bee0f | the database is let go after each phone rung |
| `lab_masters_page.py` | c56a5a6e | the engineer's list never marks a package with a rate, or a test inside a package; "Essential 2" no longer paired with "A" |

New tables in `lab.db` (NK's own): `lab_critical`, `lab_critical_meta`. Labmate's tables are only read. No cron line added: `lab_alerts.py push` (S1348, every 2 minutes) carries the critical values and the lab PC watch.
Settings (all optional): `lab.link.hours` 9-20 . `lab.link.silent` 20 . `lab.staff.open_old_per_day` 2 . `lab.critical.rules` . `lab.urgent.logins`.

Proof: `walk_s1408` 30/30 (the old files red); the 27 earlier lab walks green (twelve carry the new screens' words -- "S1408 edition"; `walk_s1398` without its byte-for-byte part, `walk_s1399` G1 without it: the pages are meant to differ). The installer opens every page on a COPY of the live `lab.db` before anything is placed.
Second placing (14:4x 16-Dec). The first install, 14:26, undid itself at [5/6]: "database is locked". Cause, shown again here with slow phones: the push held `lab.db` from the first phone rung to the last (Labmate's critical values x three people: 29.5 s held), and the journey's 2-minute check waits 20 s. Now: each push lets the database go after every phone (0.02 s), also in the staff's and the activity watch's push, which had the same fault; the alerts and the critical values are judged first and written in one short go; a page never waits to write. Walk L1, L2 (red on the first placing). The installer tries its last check six times when the database is busy.
Undo: `undo_s1408.sh`.
