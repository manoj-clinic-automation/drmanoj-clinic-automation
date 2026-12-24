# S1598_LAB_NOTINUSE_DONE (NK Pathology, session 766, 24-Dec-2026)

His 15:36: "Did corrections, codes that couldn't be deleted clicked not in use". Read live 15:4x (Labmate's copy of 15:18): New packages, Tests inside
packages and Step 1 all cleared; Step 2 had 21 codes left, none yet shown ticked. lab_codes.py (S1587) keeps a ticked code on the delete list ("already
marked not in use") although the page tells support to tick it when Labmate will not delete -- so the list could never empty.

`/root/finance/lab_labmate.py` 48146e34 (S1595) -> TO: dups() reads lm_code.off; a code to delete that Labmate shows ticked 'Test not in use' is DONE: it
leaves Step 2, the message, the Excel and 'Why these codes'; it still counts as gone for 'Our own list' and for the swaps. lab_codes.py is not changed.
`/root/finance/lab_report_check.py` 0930f9fd (S1595) -> TO: after reading the live notes -- 'liner' is named with no suggestion (it is 'liver' in the
Vitamin D note, not 'linear'); HbAIC / Hb Alc (letters for figures), metabolicaly, inbalance, preceeding, conjuction, flourescent, heamoglobin;
mgm/dl, mgm/L, pgm/ml, Iu/ml (and Iu//ml); a fixed value ("value = 150") or a result word ("NON REACTIVE", "Positive Negative") written into a note.

Install: `publish S1598`. Undo: `bash /root/deploy/repo/deploy_kits/S1598_LAB_NOTINUSE_DONE/undo_s1598.sh`.
Proof: walk_s1598 46/46 (S1595's 44 kept + N9, N10), control (S1595's files) 2 red, mut_s1598 23/23 red; installer rehearsed dry / red at 4 / red at 5 /
install / again / undo / drift on a made-up root.
