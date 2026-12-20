# S1500_BOOK_BILL_BEFORE (Sanjeevni, S742, 20-Dec-2026) -- plan V2 kit 6a: the order book reads a bill dated before the order
His "Ok" 05:13 IST on `S742_KIT6_PLAN_v2` (kit 6a). Three December medicines read "not supplied -- dropped" while Marg had their bills.
1. **order_book.py** -- (a) a dealer's Marg bill dated up to `arrival.back_days` (2) before an order's day is that order's, for every kind of
   order: a phone or paper order takes it at once (as S1178 did from Marg's own match -- all 22 such lines keep their bill); a WhatsApp order's
   is held to the end of its window, so its own bill on or after its day comes first, and goes to it before a line dropped earlier.
   (b) S1178's read of `purchase_order_line.billed_bill_no` retired (kit 6b will write that column from the book). (c) His Hub picks
   ("It is this Marg line", "Another item came instead") read as events. Setting `book.bill_before` 0 = the book exactly as before.
2. **data_doctor.py** -- MATCH_AGREE: Marg's own match against the book, for lines ordered from `book.match_from` (seeded today by the
   install). Red 0 every night is kit 6b's gate.
**What he sees:** NARCOGEN FORTE (Krishna 07-12), FLUXIC P and MEG QCS (Kedar 12-12) read "came"; those two orders "Complete"; MEG QCS of
30-11 reads "ordered again 12-12"; FLACORT 6 of 12-10 (his FLEMCORT pick) "came". Nothing else on any page (171 pages as him and Darpan).
**Proof:** walk_s1500.py 17/17 on the 20-Dec copies (old files 4 red); mutate_s1500.py 10/10 red; Python 3.9.25; rehearsal on a made-up root.

**From the phone (Termius):**

    publish S1500
