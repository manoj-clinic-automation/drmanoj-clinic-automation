# S1741_EXPENSE_TABLE — one expense table for the estate, and the Net profit page (the parent, S828, 30-Dec-2026; D1768)

His FINAL 11:14 on mock-up v4 (`https://claude.ai/artifact/7SASsyYmtLu85NZXiet8PX`); plan `S824_EXPENSE_SINGLE_SOURCE_PLAN.md`, kit 1.

**NEW**
- `/root/finance/expense_feed.py` — the only writer of `expense_month` (month, business, head, amount, basis, source, note, read at) and `expense_run`. Reads every month from April 2026 at 02:56 IST and on his *Re-read* button. A source that cannot be read leaves its rows as they were; the run and the page say so. Reads the Scan App's `/scanapp/xray/api/fy` on the server, with the login walk's own short sign-in (GET only) — F-2545's cause.
- `/root/finance/group_revenue.py` — `/finance/group/profit`, his login only: per business the lines, their source, a chip; expenses in so far, net so far; the headline is the last month that has ended. `/api/profit`, `/api/reread`.
- `/root/staff_register/salary_door.py` — `GET /register/salary/api/month?ym=`, locked months only, from the frozen sheet; the staff → business map `salary_unit`.

**CHANGED** — `clinic_money.py` (one mount) · `lab_costs.py` (NK's: `month(c, ym)` appended, planned_S828_lab_costs) · `month_read.py` and `owner_console.py` (F-2527: Bhati's physiotherapy shown, out of the grand total; the console's line agrees) · `staff_register.py` (one mount).

**The Scan App's three doors** (its kit S1742: procedure room, papers and repairs, stationery statements) are read as soon as they answer; until then those lines say so and carry no figure. The two kits may go in either order. The pathology lane's bills stand inside NK's standard for reagents (named, not added) until NK says the lane is complete.

**The full salary** (his word 16:16): the door gives Darpan's salary before his loan's instalment (`salary_unit.loan_private`, the register's own `staff.base_salary`).

**Install (phone):** `publish S1741` — or after PUBLISH_ALL.bat on the PC:
`cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/S1741_EXPENSE_TABLE/install_S1741_EXPENSE_TABLE.sh`
About two minutes; restarts clinic-finance and staff-register once. **Undo:** `bash /root/deploy/repo/deploy_kits/S1741_EXPENSE_TABLE/undo_s1741.sh`. Off (the night's reading only): `touch /root/finance/_off/S1741_EXPENSE_FEED`.

**check: jobs** — the cron line carries the pulse mark; a night in which a source could not be read ends with exit 1, which the doctor's jobs check raises.
