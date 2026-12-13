# S1300_LAB_PACKAGES_SCREEN — the packages screen (NK Pathology, session 699, 14-Dec-2026)

**Why.** His 00:39 (14-Dec): verify, modify and add packages and MKA sets — "mka packages are also listed in Labmate".

**What changes.** `lab_masters_page.py` e2842196 → TO (one appended block; nothing above edited). On
`/finance/lab/masters?tab=packages`:
- **NK packages** — each with its group, the price in force (what the Estimate uses), the website's price and Labmate's
  charge. **✓ Correct** keeps it as it is (his `m_pkg` answer); where the package master and the website differ, two taps
  instead — **✓ Master right** / **✓ Website right**. Change = the editor as before, plus the group. A "to verify" count.
  **Add a package** (name · group · tests from the in-use list · offer · MRP) — reaches `model()['pkgs']`, the Estimate in
  its group, and the website vendor's list as a new package. A website-only package joins the Estimate once verified.
- **MKA sets** — read from the answers (the five + every set he adds; `MKA_SETS` re-set from lab.db on each `model5()`),
  so the Estimate's MKA row and the save door follow. The five camp-sheet seeds read "from the 2024 camp sheet — verify"
  until his ✓. **Add a set**.
- **Labmate's MKA PROFILES (G00S06…)** — members, charge, bills a year; each beside the set of its name, or **Add as a
  set** (two taps: its members and Labmate's charge).

Writes only `lab_answer` rows (m_pkg, m_mka), each with Undo. Labmate is never written.

**Proof.** `walk_s1300.py` 15/15 (the old file 2/15); the S1291 22/22 · S1293 16/16 (S1299 copy) · S1295 8/8 · S1297 18/18
walks green on the new file; `control_s1300.py` 10/10 red (9 mutants + the old file). No data written by the install.
**Undo:** `bash undo_s1300.sh`.
