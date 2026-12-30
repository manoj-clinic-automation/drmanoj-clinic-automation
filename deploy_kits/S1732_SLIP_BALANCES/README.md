# S1732_SLIP_BALANCES — balance payments on clinic slips (the parent, S824, 30-Dec-2026; D1760)

His FINAL 05:36 on mock-up v2 (`https://claude.ai/artifact/SXmG9fqcjeo6F2bczrvWzk`); plan `S822_BALANCE_PAYMENTS_PLAN.md`.

**NEW `/root/finance/slip_balance.py`** (tables `slip_balance`, `slip_balance_pay`; doors `/finance/slips/desk/api/balance/…`; him and Shavez only, every other login 403) and eleven of the parent's files:

- `parchi_desk.py` — *Pay later — balance* on an X-ray / procedure line, the Balances button and box, the day's row says it to every login, a slip with balance money on it is not taken off; *Pay later* also inside a saved slip's *Correct* panel (a slip reception has already saved).
- `slip_correct.py`, `desk_money.py` — a line with a balance is not corrected, refunded or discounted there.
- `not_in_docterz.py`, `evening_check.py`, `slip_log.py` (the old day list) — a balance is never asked for in Docterz; the evening box says it in one grey line.
- `day_check.py`, `clinic_money.py` — nothing expected on the slip's day; the day the money comes it stands beside Docterz (*Register = Docterz + balances received …*). A payment the counter register does not hold is said in a note, never a card.
- `clinic_revenue.py`, `month_read.py` — counted on the day it came, under its head; *still owed* apart. The accountant's pack is unchanged (Docterz's figures).
- `owner_console.py` — Needs you: his OKs and accepts; the day's line: marked, received, open over 7 days.

Beyond the plan's file list: `slip_log.py`, `slip_correct.py`, `desk_money.py` (guards found needed at the build). The rings go to his own devices and Shavez's own (`day_check._s962_push`), not the staff topic, since they carry a patient's name.

**Data step** (after the install, with a backup `finance.db.bak_S1732_<stamp>`): slips 1828 (₹2,400) and 1829 (₹500) of 29-Dec marked as his.

**Install (phone):** `publish S1732` — or after PUBLISH_ALL.bat on the PC:
`cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/S1732_SLIP_BALANCES/install_S1732_SLIP_BALANCES.sh`
About two minutes; restarts clinic-finance once. **Undo:** `bash /root/deploy/repo/deploy_kits/S1732_SLIP_BALANCES/undo_s1732.sh`.

**check: none** — pages and doors; a crash shows in the doctor's error rows, and the 05:45 login walk opens the desk.
