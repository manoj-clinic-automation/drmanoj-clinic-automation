# S1696_LAB_DTH_BOOK — NK Pathology, session 801, 27-Dec-2026

**His words:** 14:46 "One booking slip, book from 2501 to 2600 is kept at DTH lab. It is for those patients of the main lab which get their sampling done at the DTH lab. So like any other collectors, this slip is filled and the payment is brought to the reception of the lab here. This is missing from the flow." 14:51 — the day statement and Dr Bhawna's money lines show the slip number too.

**What changes**
- **The book:** a slip family "DTH lab" 2501–2600 (Sandeep and Surendra carry its samples and reports). The Slip books page counts it; reception's form reads "स्लिप 2501 → DTH lab (2501–2600) सही ✓"; a new DTH lab book can be registered there ("नई बुक आई?").
- **The DTH lab's page** (`https://followup.dr-manoj.in/finance/lab/dth`) gets a fifth tile, **NK मरीज़**: the slip box filled with the book's next number (changeable; full book = nothing filled, says so), Cash / UPI / Balance, Urgent, Save. The entry joins the page's own "भेजना है" list and goes with whoever carries the samples; हटाएँ while it is still there.
- **Reception** (`https://followup.dr-manoj.in/finance/lab/r`): it shows under "रास्ते में" like a centre's sample — "Slip 2501 · DTH lab · Sandeep", "लिया 14:02 · भेजा 14:30 · Surendra ला रहा", the money. "आ गए → Lab No." fills the slip and the money; a 25xx slip typed on the plain form links itself to the entry (never held).
- **The money:** the day statement tags each such patient **DTH LAB · Slip N** (from reception's entry, or from Labmate's Req. No.); Dr Bhawna's "Cash, UPI and balances" reads "NAME · DTH lab · Slip N".

**Not changed:** the DTH page's OPD / IPD paid / Ayushman / TPA tabs, the centres' books and their collectors, the counter book's filled number, Labmate (never written).

**Files** (`/root/finance`): NEW `lab_dthbook.py` · `lab_door.py` 795f6a2c → TO_PINS (one MOUNTS line after S1685). lab_journey.py, lab_journey_web.py, lab_collect.py and lab_bhawna_pages.py are re-bound at mount, not changed. Writes only lab.db's `lab_collect`, as lab_collect's own taps. No table, no setting, no crontab line. Restarts clinic-finance.
Off without a restart: `touch /root/labdata/_off/DTHBOOK_OFF` — the pages and taps exactly as before (the book itself stays known on the Slip books page until the next restart).

**Proof (offline, made-up data, device VM, S801):**
- `walk_s1696` WALK 21/21, CONTROL (was/lab_door.py, no mount) red, MUTANTS 12/12 red — also green on a box-shaped folder (only the lab files the installer lays out).
- On the new files: walk_s1685 12/12 · walk_s1683 10/10 · walk_s1666 24/24 · walk_s1679 18/18 · walk_s1643 30/30 (each the same as on the live files).
- Installer rehearsed on a box-shaped root (service, health and doors stubbed): DRY green, nothing written · install green, both files at their TO pins · again: ALREADY INSTALLED · undo: lab_door.py back to 795f6a2c, lab_dthbook.py taken off · lab_collect.py drifted: STOP at [2/5] · a stranger lab_dthbook.py: STOP at [2/5] · forced red at [4/5]: put back. The lock released every time.

**Install:** after his publish, `publish S1696_LAB_DTH_BOOK` (Termius), or on the server:
`cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/S1696_LAB_DTH_BOOK/install_S1696_LAB_DTH_BOOK.sh`
**Undo:** `bash deploy_kits/S1696_LAB_DTH_BOOK/undo_s1696.sh`
**check:** none — no new door or job; the DTH page's tile, reception's 'रास्ते में' and the statement are read back from his login after the install.
