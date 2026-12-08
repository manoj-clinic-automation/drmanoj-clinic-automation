# S1201_LAB_MASTERS — the lab's masters in one place (NK Pathology, session 662, 08-Dec-2026)

**His word:** 21:17 "At some places, all the populated rates might not be correct. So there, I want the option to add the
rate ... in the packages, I want you to list the tests ... consolidate it, correct it one place." · 21:36 "Ok build please"
on mock-up v2 https://claude.ai/artifact/YZL5vc8bP1K15BTm2Gbmut. K5 of `S658_NK_BUILD_PLAN_FINAL`.

**What it is.** `https://followup.dr-manoj.in/finance/lab/masters` — his login and Dr Bhawna's (`lab.masters.logins`):
1. test rates — Labmate · walk-in card · website side by side; take one or type the right rate;
2. packages — the package master and the website side by side, each with its tests (only-website / only-master marked);
   tick the tests, add any, type offer and MRP;
3. report times — the outsource list (11 in-house, 31 sent to SRL) and Labmate's report days;
4. the web vendor's list (built from the faults found and what he agrees); 5. what to change in Labmate (agreed rate ≠
   Labmate's; leaves by itself when the next Labmate read carries it); the rulings already made.

**Files.** `/root/finance/lab_door.py` 4c0e64e7 → TO (one appended block) · NEW `/root/finance/lab_masters_page.py` ·
NEW `/root/labdata/lab_masters.py` (reads Labmate's MASTER tables only — TEST, PanelRates and the like — from the newest
lab PC copy, with lab_reader's reader; a table with a patient-like column is refused) · NEW
`/root/labdata/masters/masters_sources.json` (walk-in card 89 lines + its Labmate codes, outsource list 42, package
master 30, the website's 144 items read 08-Dec-2026 through the built-in browser). Saves = `lab_answer` rows (kinds
m_rate, m_tat, m_pkg, m_vendor) — already in the nightly export. Cron `# S1201_LAB_MASTERS` every 6 h.

**Labmate's shape** (proven on the live copy 22:16 08-Dec by j_analyse_S662, after the first install's [5/6] went red
on the wrong column and put itself back): a test is group + subgroup + Tgrpcod (G01S01T13 = ESR) -- every one of the
105,470 result lines so shaped meets a TEST row; a sub-test / group billed whole carries its own Charge; a package is a
G00 TEST row with profile.Test1..30 members (90); the card's "Labmate code" is TEST.booked_code (37 of 72 met with the
name agreeing); PanelRates' nine categories C1..C9 are unnamed -- the rate of record is the item's own Charge.

**Proof.** walk_s1201.py 29/29 on a made-up lab.db (that shape) through the real Flask mount; control_s1201.py 10/10
mutants red; rehearsal DRY / red@4 / red@5 put back / install / ALREADY. [5/6] on the server: the first load + the page's
model on the live lab.db (≥ 300 tests, ≥ 30 packages, the 24-month bills read, ≥ 30 card tests meeting Labmate).

**Install:** his publish, then the one line in the installer's header. **Undo:** `undo_s1201.sh`.
