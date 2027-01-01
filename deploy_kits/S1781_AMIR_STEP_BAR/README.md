# S1781_AMIR_STEP_BAR — Amir's bar of steps, and the turn of the month (Sanjeevni S830, 01-Jan-2027; D1789, his word 05:31)

* **The bar** on every screen: Punch · Bill · सुधार · Voucher · Payment · Report · बंद. Any step at any time; green = nothing left in it, yellow = put off. Left alone, the page leads in the old order.
* **बंद** lists what is left (each a link) and what is done, and closes the day with the rest open ("बाकी छोड़कर बंद कीजिए"); it opens again. The owner's visit report names what was left.
* **The register job** says what it is: bills entered by AnyDesk, Marg's entry number still to be written in the paper register. It showed the bill's own number as if it were Marg's.
* **The owner's look** (his own login) now goes through the whole visit tap by tap; nothing is saved.
* All of S1780_MONTH_TURN (never published): F-2561 a bill scanned after his tap · F-2562 December's reports on 1-Jan · F-2563 two purchase returns already in Marg · F-2564 the expired batches' voucher.
`/root/finance/amir_page.py`, `/root/finance/scan_register.py`. Data step: the owner's trial on Amir's login of 1-Jan 05:23 (a punch and the put-offs) taken out, kept in the audit; never when something was said done. `walk_s1781.py` 34/34, control 8/34; a whole visit walked on the night's database.
Undo: `undo_s1781.sh`.

check: https://followup.dr-manoj.in/finance/amir
