# S1414_LAB_APPROVE_PHOTOS (the parent, S723, 16-Dec-2026; his 'GO' 14:58)
**(a) NK S721's message.** `/root/finance/bhawna_home.py`: a critical value's button is **Approve** -> "Sure? Approve" -> "Approved" (one door, NK's `called_url`; the second tap saves; after 6 seconds
untouched it asks again). `bhawna_home.py` and `staff_home.py`: NK's `corrected`, when not null, is said beside the value (printed again not yet). Ranjit and Sukhveer have no button.
The rule is NK's (lab_critical.py): a value goes away when the corrected report is printed again out of the critical range, or when Dr Bhawna or the owner approves it.
**(b) Photos.** `/root/finance/xray_name_guard.py`: one letter of a short word wrong is still the same name when the other word is exact and the ID is one keystroke off; `--back` takes --from / --to.
The install moves the ten older photos (22-Sep to 13-Nov) to their own patients, audited. Undo takes back these ten only.
**The one line (VPS):**

    cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1414_LAB_APPROVE_PHOTOS/install_S1414_LAB_APPROVE_PHOTOS.sh
