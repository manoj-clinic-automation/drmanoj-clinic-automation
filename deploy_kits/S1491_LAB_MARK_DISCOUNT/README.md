# S1491_LAB_MARK_DISCOUNT (NK Pathology, session 740, 19-Dec-2026; his 13:43, 14:54, 15:44, 'Ok, build' 15:55)

- NEW `lab_disc.py` 1121466a: one sum for one bill. Left = bill + home charge - paid - written off; what Labmate has due or reception wrote as Balance is balance, the rest a discount, which from 19-Dec-2026 is pending (and stays due) till Dr Bhawna or he marks it. Where reception entered the payment, its entry is what was paid. Kept in lab_bal: kind `mark` (cash = the whole discount allowed, reason = this tap), `mark_x` undoes the last. Every lab page: alert as a band on the page, confirm gone.
- `lab_bhawna_pages.py` f7ea9e4a: the Balances page: Patients owe and Discount pending, each patient with the slip and two taps (Mark discount, Take balance); the discounts of 1 to 18 December in a fold; 'Discount to authorise' leaves the page You. `lab_owner.py` 1667c390: the count beside All dues.
- `lab_card.py` f74a08e9: the same two taps on his and Dr Bhawna's card. `lab_pay.py` a2745831: 'Paid nahi likha' and the way to the entry form where only Labmate has the money; the home charge in what can still be taken.
- `lab_correct.py` 407e29e4: a balance marked as discount is to be put into Labmate. `lab_journey_web.py` 142f7c9a, `lab_send.py` 9c312c55, `lab_staff.py` c02d4b36: the questions asked by a pop-up are asked on the page.
- `lab_door.py` f9eedb0a: 32 mounts.

NOT changed: the day statement's sums (the second step, from 1 January, after his yes). Switch: setting `lab.disc.since` = a day, or `off`.
Walk `walk_s1491.py` 10 checks; the earlier ones with the rule off; 1399's one number. Install: `bash install_S1491_LAB_MARK_DISCOUNT.sh` (DRY=1 writes nothing). Undo: `bash undo_s1491.sh`. No patient in this kit: every name and number is made up.
