# S1163_PRINT_FROM_CARDS — the print sheet's new lines are the cards' lines

**Sanjeevni session 646 (Fable) · 07-Dec-2026 · S617_BUILD_SEQUENCE row 10 (K4c, "no page reads the raw order columns") — SJ-7's first kit · his "proceed with sj7" 10:34 IST, after the live read of Monday's print**

Monday 07-Dec, 10:30: the order sheet reception prints (https://followup.dr-manoj.in/finance/porders/s454/sheet.pdf) said **38 dawa order karna hai** and carried **CHEXID D (Gunina)** and **LINVIZ 600 6T (Kedar)**; Darpan's final, reception's cards, the WhatsApp texts and the owner's day line carried **36**. The two are under a November **"Stop it everywhere"** (the order screen's hold, `order_s778_na`: LINVIZ 600 stopped 22-Nov, CHEXID D 25-Nov, by the owner) — the cards' reader takes them off; the S543 layout drew Marg's raw `to_order` group and did not.

**Now:** every 'new' row of the sheet (and every 'line' row of a card that is not a draft of Marg's lines) comes from `order_sheet.entries` — the one reader reception's screen, Darpan's tab and the WhatsApp text use (Darpan's removals, the order screen's holds, S1033's holds, the drafts and the day's add-ins applied). The in_line rows of a Marg-lines draft, the awaited and old rows, the bands, the foot and every measure are as before; the head's "N order karna hai" counts the rows drawn. `_layout_before_s1159` is rebound, so the S1159 sheet (page 'print') and the sheet as before both read the cards. Only on the Marg-sheet source while ordering is not frozen (the only case the old layout drew to_order rows). `s1163_why(con)` (read only; the install's [5/6]) names each sheet line the cards leave off with its reason — stopped / asked (by whom, when) · removed · held till · draft.

| file | from | to | what |
|---|---|---|---|
| `/root/finance/order_sheet_pdf.py` | bc50e1d8 | `TO_PINS` | one appended block (nothing else changed); `_layout_before_s1159` rebound to `_s1163_layout` |
| setting `order.print_from_cards` | absent (= on) | — | `0` gives the rows as before with the file in place; no data step |

**Unchanged:** every screen, every write, the WhatsApp text, Marg's own PDF, the bands and numbers. Any fault in the cards' read: the rows as before.

**Proof:** walk 12/12 twice on copies of the 07-Dec database (the book's run time set fresh; a made-up Marg sheet of today, 6 lines, 2 dealers, laid on the copy — the two live stops reproduce on it): with nothing held the two readers agree byte for byte (W2, W2b); the live case prints 4 and says 4 where the live file prints 6 (W3, W3b); an S1033 hold (the system order on) and Darpan's removal off the paper (W4, W5); the switch and a fault give the live file's bytes (W6, W7); why() names each line (W8); a dealer left with only old lines moves under "Sirf purane pending" (W9); xref sound (W10). Control on the live file 7/12 red. Three mutants killed (sheet rows kept · head not recomputed · switch ignored). Rehearsal 11/11 on a made-up root (dry · install · again · undo · red at 4 · red at 5 · file at FROM).

**Seen while building (for the owner, not this kit's):** a medicine the owner has stopped ("Stop it everywhere") that Darpan orders again on a fresh Marg sheet is taken off the cards without a word to anyone — today CHEXID D (stock 3:8) and LINVIZ 600 (3 tabs). His two "Undo — order it again" taps on https://followup.dr-manoj.in/finance/porders/s454/abnahi put them back on today's cards; the rule for the future (his fresh order lifts the stop by itself, told to him) is proposed in S646_SJ7_PLAN.

Undo: `bash /root/deploy/repo/deploy_kits/S1163_PRINT_FROM_CARDS/undo_s1163.sh` (the file back from `.bak_S1163_bc50e1d8`, restart).
