# S1620_LAB_BUSY_ANSWER — the lab doors answer in words when lab.db is busy (the parent, S773, 25-Dec-2026; doctor plan D3, D1659, F-2427)

**What the cause reader (S1618) found:** the two lab 500s on 25-Dec 13:42 were *"database is locked"* — another job held the lab's database
(`/root/labdata/lab.db`) longer than a tap waits (20 s), and the page crashed. A crash tells staff nothing and, for the mobile's poll, tied up
a worker for 20 s on every round.

**This kit (layer 1 — the pages never crash on a busy database):**
* `/root/finance/lab_msg.py` (NK's, PLANNED line `planned_S773_lab_busy`): the lab mobile's `msg/next` waits 4 s; still busy, it answers
  "nothing now" (`{}`) and the mobile simply asks again on its next round. One `BUSY` line goes to the log.
* `/root/finance/lab_journey_web.py` (NK's, same PLANNED line): a tap on `/finance/lab/j/api` while the database is busy is answered
  *"अभी सर्वर व्यस्त है — कुछ सेकंड रुककर फिर दबाएँ"* (503). Nothing was saved, so pressing again is safe. Every other error still rises as before.
* `/root/portal/home_frame.py` + `/root/finance/error_watch.py` (the parent's): a 5xx answered in the app's own words is **designed** on
  https://followup.dr-manoj.in/finance/packs/errors, with its words — not a crash.

**Layer 2 (the root, F-2432):** which job holds lab.db for more than 20 s (suspects: the every-2-minute lab crons run at low priority).
For the doctor's NK deep review (D9), from the BUSY lines this kit writes and the cause reader shows.

| file | from | to |
|---|---|---|
| /root/finance/lab_msg.py | e7ff6e1b | see TO_PINS.md5 |
| /root/finance/lab_journey_web.py | 96dbc8cb | see TO_PINS.md5 |
| /root/portal/home_frame.py | e52c1564 (S1618) | see TO_PINS.md5 |
| /root/finance/error_watch.py | 67662a90 (S1618) | see TO_PINS.md5 |

Proof: walk_s1620 all green on a made-up lab.db that another connection really holds (BEGIN IMMEDIATE); the control — the live files —
reproduces the very fault (`database is locked` raised) and goes red for M02, J01, H01, E01; walk_s1618 still green; the installer rehearsed
on a made-up root (19 cases, a real traceback among them). No crontab change.

Install: `publish S1620_LAB_BUSY_ANSWER`, or after PUBLISH_ALL.bat:
`cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/S1620_LAB_BUSY_ANSWER/install_S1620_LAB_BUSY_ANSWER.sh`
Undo: the same with ` --undo`.
