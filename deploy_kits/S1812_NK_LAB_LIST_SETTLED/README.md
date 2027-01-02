# S1812_NK_LAB_LIST_SETTLED (NK Pathology, session 829, 02-Jan-2027)

Dr Manoj, 2-Jan 12:36 IST: "Close the 18 lines but keep listing blank slip numbers from now on."

Once, of the lines listed up to then on 'Correct in Labmate': 14 booking slip numbers blank in Labmate, 3 October IPD numbers already put right from the hospital's slip, 1 DTH receipt typed short (our entry corrected).
A settled line comes back if a figure on either side changes. New blank slip numbers are listed as before. Labmate is never written.

| file | from | to |
|---|---|---|
| finance/lab_correct.py | d45fe253 (S1806) | see TO_PINS.md5 |

`settle_s1812.py` is run once by the installer; its cut is his word's time. New table lab_fix_settled. Proof: walk_s1812 (5), the live file red; walks s1643, s1803, s1806 as before. DUTY_MAP unchanged.
Undo: `undo_s1812.sh` (the settled lines are listed again; the corrected receipt stays).
