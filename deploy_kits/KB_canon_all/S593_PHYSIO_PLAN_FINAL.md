# S593 — THE PHYSIO PLAN, FINAL (the parent, Opus 5.5) — 02-Dec-2026 08:2x IST — NOT BUILT (his word: "dont build, only update and finalise plan")

**Source:** `S593_PHYSIO_ANALYSIS.md` (the findings). **Mock-up (his "all ok" 08:07, updated to 7 boards):** https://claude.ai/artifact/Fc1vwQDRhswyrK8gBv17Fd

## His rulings (02-Dec)
- 08:00 — his own working figures for Oct / Nov come from reception's feeds; Bhati completes his pending Oct / Nov entries; from December he enters daily, no backlog; home visits too; he sees Bhati's entries beside reception's; the data links to the patient's record.
- 08:07 — mock-ups ok; "Ghar visit" → "Home visit"; Sundays are physio working days; analyse the biometric (morning and evening sessions) so the system knows by itself, nothing cumbersome for anyone.
- 08:15 — reception enters Sunday's physio on Monday's register (confirmed in the data: Sun+Mon = Monday's total on 04/05-Oct and 11/12-Oct); "do not start the build".
- 08:24 — **Sunday's collection and slips stay on Sunday only.**

## The rules the build follows
1. **Every day stands alone — Sunday included.** Reception writes Sunday's physio money on Monday but **under Sunday's date** (board 7: a "Kal Ravivaar ka physio" box on Monday's register, shown until Sunday's figure is written; also after a holiday). Bhati's Sunday slips stay on Sunday. Match is day for day.
2. **History (01-Oct → 30-Nov):** Mondays hold Sunday's money. The report shows those pairs as "Sunday · in Monday's total (till Nov)" and matches Sun + Mon together; nothing in the money is rewritten. From 06-Dec, rule 1.
3. **Reception's total is the money;** Bhati's slips are who it was. His register never changes the money.
4. **Slip number = the book's number** (the box starts blank). A slip can be moved to its right day ("Date galat?"), audited.
5. **Sessions:** the day sheet has a Subah / Shaam switch that stays set; each slip carries its session.
6. **Home visits:** "Home visit" everywhere; one tap "Visit ho gaya", one "Payment received"; old visits on a month calendar; Bhati's own money, outside the clinic's income.
7. **The patient's record:** every physio session (clinic and home) on the patient's timeline and as a count in the banner — one reader for the records page and the Hub.
8. **Presence from the biometric:** Bhati enrolled on the reception machine, one punch on arrival per session; not on the staff or salary sheets; his punches read by user number (a setting); present / absent per session against that session's slips; reception's "Bhati ji aaj aayenge?" filled by the punch; a console line when not punched by his usual time (learned from his first weeks; 10:30 / 17:30 to start); machine down → slips stand in. His own tap stays for telling ahead.
9. **Daily, no backlog:** Bhati's Aaj ka kaam line stays until the day's sheet is green (equal to reception's, or reception has posted nothing and he has no slips).

## The kits, in order (each: walk on a copy, control red, cold review + second look, his publish + one server line)
| # | what | files (owner) | his part |
|---|---|---|---|
| K1 | Bhati's day sheet (many lines, one Save, Subah/Shaam, blank slip box, Date galat), the Baaki din tab (Oct/Nov days with reception's totals; 03-Nov to check), Home visit rename + one-tap visit/payment, the Sunday rule; his report reworked (opens on the latest month with entries; statuses Matched / Differs / Not entered / Sunday / Clinic shut; history pairs) | `/root/finance/physio_book.py` (the parent's) | publish + one line |
| K2 | Reception's Monday box "Kal Ravivaar ka physio" → Sunday's date (and the first day after a holiday) | `/root/finance/clinic_register.py` (the parent's) | publish + one line |
| K3 | Physio in the patient's record (timeline + banner count) | `/root/finance/patient_events.py` (Sanjeevni's — PLANNED line first, D646) · `/root/finance/records.py` (the parent's) | publish + one line |
| K4 | Bhati's daily duty line until green | `/root/finance/aaj_duties.json` (the parent's; `.gitignore` exact line) | with K1 |
| K5 | Presence from the biometric (after his finger is enrolled) | NEW `/root/finance/physio_presence.py`; `/root/finance/petty_book.py` reception line (the parent's); reads `/root/punches.csv` | **enrol Bhati's finger on the machine** (a one-card guide), then publish + one line |

## Open, for Bhati / reception (not code)
- Bhati clears 16–31 Oct and 13–30 Nov (≈ Rs 47,740, ~190 slips) once K1 is live; checks 03-Nov (7 slips, clinic shut).
- Reception: Mon 09-Nov posted Rs 0 (Bhati has Rs 1,350 on Sun 08-Nov); Sun 25-Oct repeats Sat 24-Oct — to be looked at once K1's report shows them.
- 15–18 Nov: reception posts those days only if physio ran (the register takes any date).
