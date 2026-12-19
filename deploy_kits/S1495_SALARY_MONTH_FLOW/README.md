# S1495_SALARY_MONTH_FLOW — the parent, S741, 19-Dec-2026 (his FINAL of 18:51 and 20:24 IST)

**The salary month-end in six steps** — `https://followup.dr-manoj.in/register/salary`: 1 Attendance (his Sheet 1, inside the page) · 2 Did they inform? (optional) · 3 Close advances · 4 Money sheet (his Sheet 2) · 5 Settle and lock · 6 Final sheets (Sheet 3, Sheet 4, the slips). From December, a salary below zero is settled before the lock: moved to next month (an advance dated the 1st of it, no cash), or forgiven as a PERK, or part of each; Sheet 4 then prints 0 and a note. The old page `/ledger/salary` opens the flow (`?old=1` still draws it).

**The days without a punch** — on the name line of Shivani's, Alisha's, Shavez's, Darpan's, Ranjit's and Sukhveer's homes and on `https://followup.dr-manoj.in/register/me`, from the next day on. A tap asks, Shavez approves (his red bar, his Aaj ka kaam), then the owner (Command console, Needs you). An approved day is in at the duty start. The requests are ordinary `present_request` rows.

**Files.** NEW `/root/staff_register/salary_month.py` · NEW `/root/staff_register/no_punch.py` · counted edits (`patch_s1495.py`) in `/root/staff_register/staff_register.py` (two install blocks), `/root/staff_ledger.py` (the redirect), `/root/finance/` reception_home.py · shavez_home.py · darpan_home.py · staff_home.py · aaj_kaam.html · owner_console.html. Pins from → to: `TO_PINS.md5`. `salary_policy.py` (every rupee), the ledger close and the lock itself are not touched; the pages underneath stay and are shown if a new file is at fault.

**Data.** Tables added to `staff_register.db` at first use: salary_settle, salary_settle_row, salary_month_step. Months locked before this kit are shown as frozen.

**Install.** Phone or PC, in Termius: `publish S1495`. After a double-click of `PUBLISH_ALL.bat`: `cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/S1495_SALARY_MONTH_FLOW/install_S1495_SALARY_MONTH_FLOW.sh`. Undo: the same line with ` --undo`.

**Proof.** `walk_s1495.py` 56/56 and `walk_np.py` 26/26 on made-up staff with the real engine, ledger and lock, today's files red; the two print-outs (money sheet, final sheets) equal to the pixel; homes at 360 / 390 / 1280 px with no height added; `liveread_s1495.py` draws the new pages over the server's own months (a copy) before anything is placed; `rehearse_s1495.sh` 18/18. The staff ledger's selftest fails from December by its own date arithmetic (before this kit too), so it is run as of 15-Nov-2026.
