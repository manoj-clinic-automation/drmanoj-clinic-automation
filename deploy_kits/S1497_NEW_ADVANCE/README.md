# S1497_NEW_ADVANCE — the parent, S741, 19-Dec-2026 (his FINAL of 20:24 IST)

**New advance** — `https://followup.dr-manoj.in/register/salary/advances` (owner only). One screen: every staff with what is left to give; the month to yesterday (earned, late minutes, leave and absence, running advances, each with its rupees, and the total); the amount and the salary it is cut from: this month, next month, or 2, 3, 4 or 6 instalments from next month, each amount his to change. A warning only when it is more than what is left; "Save anyway" saves it. Undo stands beside the saved line. Another month, or `?view=old`, shows the S996 page as it was. "Other entry" opens `https://followup.dr-manoj.in/ledger/`: fines, night duty, perks, loans with interest.

**Staff ask** — the Advance card on `https://followup.dr-manoj.in/register/me`: one request at a time, straight to his Command console (Needs you, Open). He gives what was asked, another amount, or refuses, on the same page. The answer stays on the card for 30 days.

**Files.** NEW `/root/staff_register/advance_new.py` · counted edits (`patch_s1497.py`) in `/root/staff_register/staff_register.py` (one install block), `/root/staff_ledger.py` (the menu line and a button on New entry), `/root/finance/owner_console.html` (one door). Pins from → to: `TO_PINS.md5`. `advance_view.py`, `salary_policy.py` and the ledger's close are not touched.

**Data.** An advance is an ordinary staff-ledger row (`make_entry` / `decide`); above half of the base salary (D331) the reason is written by the page. One table in `staff_register.db`: advance_request.

**Install.** Phone or PC, in Termius: `publish S1497`. After a double-click of `PUBLISH_ALL.bat`: `cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/S1497_NEW_ADVANCE/install_S1497_NEW_ADVANCE.sh`. Undo: the same line with ` --undo`.

**Proof.** `walk_s1497.py` 42/42 on made-up staff with the real engine and ledger, today's files red; the page tried in a browser at 1280 and 390 px; `liveread_s1497.py` draws it over the server's own month (a copy of the register, the ledger only read) before anything is placed; `rehearse_s1497.sh`.
