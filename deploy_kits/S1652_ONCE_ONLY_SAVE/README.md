# S1652_ONCE_ONLY_SAVE — the parent, S787, 26-Dec-2026

**What it does (D7B6_ONCE_ONLY_SAVE_PLAN, the doctor's allow-list item 6).** A staff money save that is sent twice is written once. The second send can come from the browser's "resend form?", a second press after the network dropped, or the page's own retry.

- NEW `/root/finance/once_save.py`, mounted by `doctor_core.init`. Every covered save carries a once-only key: a hidden `_once` in its form, or the `X-Once` header on its fetch. The server keeps the key with the save's answer in its own small database `/root/finance/save_once.db`, never finance.db, so it never waits on finance.db's lock. The same key again gets the same answer back (header `X-Once: replayed`) and nothing is written.
  - Other details under the same key give a 409 in Hindi, and nothing runs. While the first save is still running (under 30 s), a second send gets 409 "wait and look". If the first run died half-way, the save is **never run again**; the person is told to check the page.
  - A designed "busy" 503 frees its key, so the retry runs afresh.
  - The page's fetch to a covered door gains the key on each press and retries **once** after 1.5 s on a network error or a 502/503/504, with the same key. It never retries on a 500 or a refusal.
  - The covered pages' forms gain the hidden field as they are sent, with a new key each render: F5 makes a new save, which the person meant.
  - A save **without** a key works exactly as before. That covers old pages, other projects' doors, the agents and the doctor.
- Covered (D7B6 §3 items 1–5): petty cash (save, count, opening, physio), physio money (slip, home new/visit/visits/pay, sheet), the day's money (other-upi, pos-total, float, physio received), the slip desk (save, blood, undo, set_id), and the older slip pages (pending/new, blood).
- `/root/finance/doctor_core.py` b435a14b (S1650) → TO_PINS: mounts once_save, and adds **check `once`**. A save that took its key and never finished, older than 5 minutes, is S2 (the login and the page are named, never the details). More than 20 second sends caught in a day is S3.
- No other file changes. petty_book, physio_book, clinic_money, slip_log and parchi_desk are untouched: their pages are dressed as they go out.
- Switch: `touch /root/finance/_off/S1652_ONCE`. Both hooks then do nothing.

**Not in this kit (D7B6 §3 items 6–7):** the register's advances and ledger, and the portal's call log and WhatsApp sends, which are the second wave. Sanjeevni's and NK's money doors are told on the board; they add the field or header themselves. The plan's grey line "(saved on the first try)" is left out: a replayed save shows its own success.

**check: once** (a new row in DOCTOR_CHECKS_v6). Needs S1650 installed. Undo: `bash /root/deploy/repo/deploy_kits/S1652_ONCE_ONLY_SAVE/install_S1652_ONCE_ONLY_SAVE.sh --undo`.
