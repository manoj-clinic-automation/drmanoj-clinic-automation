# S1590_LAB_CODES_STEPS (NK Pathology, session 761, 24-Dec-2026)

His 06:56: "The list should be simple to use by the support staff or our own staff. So where the packages test needs to be updated first, they should get that
work. After they complete it, they should simply get a task to delete whatever we want to delete. These details are confusing for them. Once they have done their
part, this page checks it again and we give them whatever is remaining."

`/root/finance/lab_labmate.py` 9690b4f7 (S1587) -> TO_PINS. The For Labmate page, its message and its Excel give S1587's same-test list as two plain steps:
**Step 1 - Change these packages** (in package P: take out X, put in K; or "K is in it already") and **Step 2 - Delete these codes** (only codes that no package
holds any more; a package is deleted before its tests). A code still held waits; at every read of Labmate the page is worked out again, so a finished change
leaves step 1 and its code comes into step 2. No reasons or counts go to support; his login sees "Why these codes" folded. A package change that "Tests inside
packages" already asks for (the Screens' kidney and liver blocks) is left to that list, and that list never asks for a code that step 2 deletes.
lab_codes.py and lab_masters_now.py (S1587) are not changed (to/ carries them only for the walk).

Install: `publish S1590`. Undo: `bash undo_s1590.sh`. Proof: walk_s1590 34/34, control (S1587's page) red, 25 mutants red. Every name and number in the walk is
made up (made/: S1478's two frozen lists, no patient).
