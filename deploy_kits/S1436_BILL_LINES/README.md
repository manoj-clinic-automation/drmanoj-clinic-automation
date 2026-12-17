# S1436_BILL_LINES · Sanjeevni S718 · 17-Dec-2026

His 13:14 on the Purchase bills page. Screens only: no table, no setting, nothing into stock. Plan V2's kit 6 files are not touched (his 09:30 rule). It brings forward his own 13-Dec ask (a pack change flagged at entry), parked then for step 5.

**What he saw**
- **Gunina 105747** was no difference. The paper prints CHEXID D twice, 9 paid and a free-goods line at ₹0; Marg has 9 + 1 free on one line. The page took the ₹0 line for a missing item.
- **Ess Kay 1339**, ₹162: the pack did change (10 to 15 tablets, ₹82.14 to ₹137.16), and Marg has it right. The ₹162 is GST: Marg's new item carries 0%, the dealer's bills 5%. Amir's card told him to look for a missed line.

**Now**
- NEW `bill_lines.py`, one reader of a bill's lines. BEFORE Marg: a scanned line against the dealer's last bill of that medicine: new pack, price up 5% or more, an item whose GST was 0% last time. AFTER Marg: pack, paid quantity, free goods, rate, GST, line by line. What was not read is never called a difference. The scanner does not read the MRP today; the day it does, it is said.
- `provisional_s781.py`: the table of every differing bill, as on Yuvika's; "New on scanned bills, before Marg" (provisional); the reason in the chip.
- `amir_day.py`: the warning beside the bill on step 2; the reason on his correction card (step 6) instead of "milaiye".
- `amir_visit.py`: the warning in the WhatsApp and notification of each new bill.

**Measured** on 71 real scans (10-Nov to 17-Dec, 149 lines): 10 warnings before Marg. November's one false difference (Deepam 772) goes too; December's list keeps Yuvika 877 and Ess Kay 1339.

**Proof.** `walk_s1436.py` 20/20; the old files 20 red; 20 mutants each red. Rehearsed on a made-up root.

One word: `publish S1436`. Undo: `undo_s1436.sh`.
