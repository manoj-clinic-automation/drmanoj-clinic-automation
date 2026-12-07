# S1159_PRINT_ON_BOOK — Darpan's print sheet: old pending and ordered lines from the order book

**Sanjeevni session 643 · 07-Dec-2026 · S617_BUILD_SEQUENCE row 8 (K4b-1), "Darpan's print sheet" · his "ok" 07:58 IST on the mock-up https://claude.ai/artifact/PmHgaZNF2YcoRZ7us1Sx7Y (his changes 07:39 – 07:55)**

The order sheet Darpan prints (https://followup.dr-manoj.in/finance/porders/s454/sheet.pdf) takes its ordered-and-awaited lines and its old pending lines from the order book — the one reader of Darpan's tab, reception's card and his Purchase orders page — never from Marg's ordered / old groups, `_awaited()` or the "dealer ke paas nahi" lines:

- a line ordered **today** and still open: under its dealer, Order ticked ("N of M came" when part came);
- a line ordered **before today** and still open: under its dealer after the new lines, in a **dashed box**, a black **PURANA** label before the name, "Ordered on dd-mm — not yet received" (or "N of M came, rest not yet received") in **bold italic**, no Order box; a dealer with only such lines goes last, under "Sirf purane pending".

**The look, for his monochrome laser (no colour):** the top line carries "chhapa: dd-mm-yyyy hh:mm" beside ORDER SHEET; the second line is two boxes — **NAYA** (solid) "Marg ka order: … order karna hai" and **PURANA** (dashed, bold italic) "dd-mm-yyyy ke order se N aana baaki"; the foot says **Date** (was Tareekh).

On the 07-Dec copy: today's sheet prints 9 ordered lines + TYRO BR "30 patte purana" — all 9 settled in the book; on the book: GUNINA DFO 4X GEL 12 tube and KEDAR TYRO BR 10 patte (30 of 40 came), both PURANA, "03-12-2026 ke order se 2 aana baaki".

| file | from | to | what |
|---|---|---|---|
| `/root/finance/order_sheet_pdf.py` | 7dc646c6 | `TO_PINS` | one appended block (nothing else changed): `layout`, `build`, `_row_geom`, `_foot_lines` wrapped; `_build` (shared with `marg_order_pdf`) untouched — the S1159 sheet has its own writer with a bold-italic font |
| setting `book.pages` | `…,expiry` | `+print` | set at [5/6]; undo takes it out |

**Unchanged:** the new lines (order karna hai / WhatsApp line mein), the bands and their numbers, Marg's own PDF (`marg_order_pdf`), every screen, every write. A book not built in the last 6 hours (S1125's rule) or any fault: the sheet exactly as before. The System / Marg / "Darpan ne joda" tags of the mock-up's third sheet come with the system order's restart (row 14) — today every new line is Marg's.

**Proof:** walk 13/13 twice on copies of the 07-Dec database (the book's run time set fresh); control on the live file 7/13 red; a mutant killed (old lines before new); off, no book, a stale book or any fault — the PDF byte-identical to the live file; a 70-line sheet runs over pages with every line once; rehearsal on a made-up root.
Undo: `bash /root/deploy/repo/deploy_kits/S1159_PRINT_ON_BOOK/undo_s1159.sh` ('print' out of book.pages, order_sheet_pdf.py back, restart).
