# S1792_WRONG_DEALER_MONTH — a bill entered under the wrong dealer, or in the wrong month, is a difference (Sanjeevni S830, 01-Jan-2027; F-2571)

On 1-Jan bill 920 (Rs 10,641, Deepam) was entered under Shraddha, and Mannat 576 (1-Jan) in December. Both stood as "Paper matches": the number and the amount agreed.

* **Dealer**: the paper's dealer is another dealer Marg buys from, and the bill number runs in that dealer's series.
* **Month**: the paper's date is in another month than Marg's. A date a day or two out inside the month stays a match, as before.
* Such a bill is "Difference -> Amir" on the owner's purchase check (his button: Marg is right), stands on Amir's correction step as "Dealer: ... kijiye" / "Bill ki tareekh: ... kijiye", holds the month, and is proved by the next Marg report.
* A misread name or date on the scan changes nothing (five such papers in the walk).

`scan_register.py`, `amir_page.py`, `amir_day.py` -- written in place. Walk 17/17 on a copy of the books, the files before it red; October and November pages line for line the same. The rewrite of amir_day.py (S1778, not live) must carry the two kinds. Undo: `undo_s1792.sh`.
