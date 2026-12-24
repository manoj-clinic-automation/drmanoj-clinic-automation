# S1595_LAB_REPORT_NOTES (NK Pathology, session 766, 24-Dec-2026)

His 10:28: "in the proposed build also evaluate what comments are coming in with the reports whether they also need some editing". His 10:57: "Order of
investigations also needs to be evaluated and settled". His 11:27: "Build" on mock-up v2 (https://claude.ai/artifact/MxuvvTbUGGsbu8wFVgfR8z).

This is kit 1 of the report check (D1640): what can be judged from Labmate's own list, with no print. Kit 2 (the TEST prints: the road from the lab PC, the
text and page checks A, B, C, and E confirmed on paper) follows after support has finished Step 1 and Step 2.

**NEW `/root/finance/lab_report_check.py`** -- `https://followup.dr-manoj.in/finance/lab/tools/labmate/report` (Report fixes), for him and Dr Bhawna (the For Labmate
tool's logins):
- **D · Notes printed with the report.** Labmate's saved notes (`TestComment`, already read into `lm_master` at every read of Labmate by `lab_masters.py`) on
  the tests of our agreed packages (the same list the For Labmate page uses: his checked MKA sets, NK's agreed packages, the kidney and liver blocks).
  Each is checked for the misspellings his SCREEN 4 print carried (and the usual ones of lab notes), a phrase like "cannot be use", a word twice, units written
  another way (mg/dl, mg%, ng/ml ...), spacing, stray characters. The server suggests a corrected wording (words and spacing only, never a number); he or Dr
  Bhawna saves it as the proposal; Dr Bhawna (or he) OKs it. An OK'd note appears on the For Labmate page, in full, for support to type in; it leaves by itself
  when Labmate's own text is the OK'd one. A note whose meaning should change (old cut-offs) is written in the same box.
- **E · Order of the tests.** Each agreed package, its tests in Labmate's order (`lm_pack`, blocks opened in place), against the one agreed order (nine
  sections; inside each a set order). Labmate may print in an order of its own, so nothing of E goes to support until the TEST print shows it.
- Table `lab_note_fix` in lab.db (proposal, who, when, who OK'd). Labmate is never written. No patient: a saved note is Labmate's master text.

**`/root/finance/lab_labmate.py`** 5a06b4de (S1591) -> TO: one guarded card under the read card (the OK'd notes; the link to Report fixes for his and Dr Bhawna's
logins). The file was read whole at S766 (`03_WORKING_PAPERS\S766\S766_WHOLE_READ_lab_labmate.md`).
**`/root/finance/lab_door.py`** b419d693 (S1558) -> TO: one MOUNTS line, after S1470. **39 mounted now: a later kit carrying walk_s1399 counts 39.**

Install: `publish S1595`. Undo: `bash /root/deploy/repo/deploy_kits/S1595_LAB_REPORT_NOTES/undo_s1595.sh`.
Proof: walk_s1595 44/44 (S1591's 36 kept + N1-N8), control (the old files) 8 red, mut_s1595 16/16 red; installer rehearsed dry / red at 4 / red at 5 /
install / again / undo / drift on a made-up root.
