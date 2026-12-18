# S1480_LAB_FIX_PAYMENT (NK Pathology, session 737, 18-Dec-2026)

His 20:57: one of the two payments taken out, "but the screen seemed somewhat confusing to me, and I could not find where to write off the remaining".

- `lab_payfix.py` ff60ca28 -> TO: /finance/lab/payments/fix is one card a patient's bill: bill, paid, still due; every balance payment of 14 days with Take out (the reason is the second tap) or Put back;
  what is left with Write off (a reason is asked) and Undo. A payment taken out of a bill whose rest was written off makes the rest due again. Where the same amount stands twice, only that is asked first.
  The balances pages say "Write off" where they said "Let go" (the page's words only: the buttons and the rows are the same).
- `lab_tools.py` 7a769322 -> TO: the Estimate's list is worked out once and kept while its sources did not change (lab_master's mark and the agreed report times).

Walk `walk_s1480.py` 11 checks; 1478's, 1444's and 1334's are re-worded where the page's words changed. 17 mutants: 15 red; two stay green because lab_journey.bal_letgo refuses the same itself.
Install: `bash install_S1480_LAB_FIX_PAYMENT.sh` (DRY=1 writes nothing). Undo: `bash undo_s1480.sh`. No patient in this kit: every name is made up.
