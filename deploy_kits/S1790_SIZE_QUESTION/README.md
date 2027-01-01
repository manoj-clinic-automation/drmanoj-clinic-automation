# S1790_SIZE_QUESTION — the right question when a dealer sends a size nobody ordered (Sanjeevni S830, 01-Jan-2027; F-2570; his "Build" 18:06)

Yuvika 928 of 18-Dec: 2 HARD COLLAR M ordered and come, and 2 L besides. Darpan's red box said for 13 days "box check kijiye, Order: M, Bill par: M / L"; the 2 L nobody had ordered were never asked about.

* `strength_check.py`: when every size the order asked is on the bill, there is no box check. A size in PLACE of the ordered one is the box check, as before.
* `order_d1053_msg.py`: the size that came besides is asked by name and count ("bina order aayi": keep / send back). It had been excused by an order of 23-Nov whose collars had come that same day; now only an order still open when the bill came excuses a line (the order book, strength_check.open_orders). A swapped size is asked once, by the box check.
* Measured on the 167 tied bills since October, Marg's names as the reading: four lines more would have been asked (this collar, three belts of Oct-Nov), one less. Bills already judged are not asked again.

Walk 7/7 on a copy of the books, the files before it red. Undo: `undo_s1790.sh`.
