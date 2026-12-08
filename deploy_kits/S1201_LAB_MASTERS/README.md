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

**Proof.** walk_s1201.py 26/26 on a made-up lab.db through the real Flask mount; control_s1201.py 8/8 mutants red;
rehearsal DRY / red@4 / red@5 put back / install / ALREADY. [5/6] on the server: the first load + the page's model on the
live lab.db (Labmate's code, name and rate columns found by name, ≥ 300 tests, ≥ 30 card tests meeting Labmate).

**Install:** his publish, then the one line in the installer's header. **Undo:** `undo_s1201.sh`.
