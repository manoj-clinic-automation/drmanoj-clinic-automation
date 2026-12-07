# S651 — SHORT SUPPLY HANDLED BY THE SYSTEM — build plan v1 (his "Mockup okay to build", 17:09 IST 07-Dec-2026)

**Mock-up (FINAL):** https://claude.ai/artifact/DB84UMMEmw6pv5vgUDJVZs · **his words:** 16:46 ("when less than ordered goods are supplied, why involve staff — system can generate a flow, order again soon, only inform of short supply"), 16:50 (a substitute / other pack: "can't be accepted as such, need Darpan and mine confirmation"), 16:52 ("either one can confirm it"), 17:09 ("Mockup okay to build").

## The flow (what the system does; no staff tap, no call)
1. A Marg bill (not the scan's reading — F-2006: quantities misread) shows a medicine came short of the order.
2. The dealer's own window runs (order_book: still_to_come, due by the order's due time). The rest on a later bill closes the line by itself (exists).
3. Window over: the shelf lasts past the dealer's cover days -> dropped "not needed now" (D1214, order_judge rule 7 — exists).
4. Otherwise the shortfall is ORDERED AGAIN by the system (the existing order_s778_again road that reception's red "Purane order" box uses today, written by the system, audited, who = 'system:short'), quantity = ordered − Marg's billed quantity. It rides the next order day's cards for that dealer (S1163) and Darpan's print as a PURANA row (S1159).
5. The same dealer short twice on the same medicine (two consecutive orders) -> the re-order goes to the other dealer of that medicine (order_rules' supplier for the item, second choice); none -> it waits on Darpan's tab as today.
6. A different item or pack came instead (the bill-name reader's 'likely' pair differing by size/pack, names_apart; or S1075 'came instead') -> HELD: not supplied, not re-ordered, until Darpan (his tab: Yahi chalega / Asli dawa mangwao) OR the owner (his Purchase orders page: Accept as substitute / Order the original) answers; the first answer settles it, audited, undoable.
7. The owner gets information lines only (owner_book 'For your information'): waiting for the rest · on tomorrow's order · going to the other dealer · dropped, not needed now.
8. Reception's call page keeps only orders where NOTHING came (S1168's 'a part order past its due time stays on the call page' is replaced).

## The kits, in order (each: his publish + one detached server line; switch word in book.pages; backup + undo; walk with an oracle on the live copy; side by side)
| # | kit | what | depends |
|---|---|---|---|
| A | BOOK_BILL_MATCH | order_book's own match: (a) a call / paper order written after its goods and Marg bill came reads that bill (order_judge's rule c — Mannat 60/71/82, Gunina 67, Janta 68, L.K. 70, Jubilee 114 on the 07-Dec copy); (b) 'came from X instead -- bill N' keeps N in bill_no and X in other_dealer. Proof: every book reader (flow, track, lists, msgs, dtab, stock, judge, panel) side by side; the stock figure of every item identical or each difference named | — (the S651 F, before kit 6) |
| B | SHORT_REORDER | steps 2–5 + 7: a still_to_come line past its window and not 'not needed now' -> system 'order again' (Marg billed qty), dealer switch on the second short; owner_book info lines | A |
| C | CALL_NOTHING_CAME | step 8: reception's late / call page and its duty count only nothing-came orders | B |
| D | SUBSTITUTE_HOLD | step 6: the held line, Darpan's two buttons on his tab, the owner's two on his page; the first answer settles (audited, undo) | A |

Gates unchanged: SJ-7 kit 6 (the derived writers stop) still waits 7 nights of ORDER_AGREE 0 / FALSE_CARRY 0 from 08-Dec; these kits must not add a derived writer (B writes only through the order_s778_again event road, D only through its own answer table).

## Decisions (the assistant's, per his 03-Sep rule)
- Re-order quantity from Marg's bill line, never the scan read.
- 'Short twice' = two consecutive orders of the same medicine to the same dealer both short.
- The system's 'order again' rides the existing road; reception's red box shows it as already ordered (no tap).
- Builds start in a fresh session (S651 ran long); kit A first.
