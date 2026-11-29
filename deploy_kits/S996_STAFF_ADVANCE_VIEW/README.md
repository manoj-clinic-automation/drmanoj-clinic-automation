# S996_STAFF_ADVANCE_VIEW — before he gives an advance, what is left of the month (the parent, S559, 29-Nov-2026)

**His words (D1143):** 14:43 "to see how much allowance is left in the month, quickly"; 15:51 absents, late minutes, overtime, fines and allowances in rupees "to truly assess amount payable", "50 percent limit to be removed from here"; 15:55 "Okay, build" (mock-up v2); 15:57 "overtime is paid".

**The page (owner only, read only):** `https://attendance.dr-manoj.in/register/salary/advances` — one card per staff: **Left to give now**, the month's money lines in short, earned so far, cut at the close, running advances. Tap a name: LEFT TO GIVE NOW with each cut, **If I give now** (left after; a warning only above what is earned), **Give Rs X now** → the ledger's New entry with the staff and amount filled in (S995's chooser does the rest), **Earned so far — line by line**, running advances, Full statement. A "Staff advances" button on the salary desk; "Advances view" in the ledger's menu. **No 50 % limit on this page**; the ledger's own ceiling at entry (D331) is unchanged.

| file | owner | FROM | TO |
|---|---|---|---|
| /root/staff_register/advance_view.py | the parent | absent (NEW) | see TO_PINS.md5 |
| /root/staff_register/staff_register.py | the parent | 2ddeef43 | one route + one desk button |
| /root/staff_ledger.py | the parent | 3a712d08 (S995) | New entry filled from a link + a menu link |

**Where each rupee comes from:** `salary_policy.compute(ym)` — the salary sheets' own engine (overtime paid, `ot_pay = 1`), never a second formula. A running month counts the days so far (compute's own cut-off, yesterday): the base and the month's leave allowance are taken for d of n days; a closed month is compute's figures unchanged. Cuts = the staff ledger's own close dry run (`month_plan` + `plan_for_staff`) + the owner-record advances compute already deducts; a closed month is checked against compute's `adv_ded`. Left to give now = earned so far − cuts. `salary_policy.py` and `att_month_report.py` are not touched. The salary sheet has no "left early" charge, so the page shows none.

**Proof (device VM):** walk_s996 52/52 on the TO (made-up data: the money lines, the ledger's real dry run, the pages, owner only 200 / staff 403 / no login → login, the prefill fills and never saves), control RED on the live files; realshape_s996 4/4 — the view on the REAL salary engine from the newest bundle over a made-up month: October's left-to-give = the engine's net for every staff; both apps' own selftests passed on the TO; rehearse_s996 10/10 (dry · red@4 · red@5 · kill@4 · install · again · undo · undo again · reinstall · wrong FROM). **On the server** the installer also runs live_s996 READ ONLY on the real data before placing: the newest locked month's view = the salary engine's net and the locked sheet's net for every staff (counts only), the running month's pages all draw, the register db / settings / hold ledger / staff ledger unchanged.

**Install (any hour):** `cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s996kit && \cp -rp /root/deploy/repo/deploy_kits/S996_STAFF_ADVANCE_VIEW /tmp/s996kit && bash /tmp/s996kit/install_S996_STAFF_ADVANCE_VIEW.sh`
**Undo:** `bash /tmp/s996kit/install_S996_STAFF_ADVANCE_VIEW.sh --undo`
