# S1582_OT_BRANDS — one medicine, many brands and sizes (the parent, S765, 24-Dec-2026)

His words, 03:34–03:39 IST on https://followup.dr-manoj.in/finance/ot: Themicaine ADR is a brand of Lox ADR, Mikatax of Amikacin — "they should be
under one medicine only because they are different brands only"; "where is the provision for adding that and selecting that brand?" (Piperacillin +
tazobactam beyond Vintaz); the IV fluids not clean (3 L twice, two fluids in one entry); Cautery and Cautery pencil the same; Betadine in two sizes;
sutures apart; Ioban twice; IV cannula 18 and 22 as well as 20.

| file | from | to |
|---|---|---|
| /root/finance/ot_library.py | 16dd9657 (S1575) | see TO_PINS.md5 |
| /root/wa/casepack/casepack_page.html | 0d265ff9 (S1580) | see TO_PINS.md5 |

* **Library:** each medicine holds its brands and sizes (add one with "Add a brand or a size"); a line keeps its own brand; a line may say "or"
  another medicine; two entries can be merged into one (two taps). Tables added: `otl_brand`, `otl_merge`; columns `otl_line.brand`, `otl_line.alt`.
* **Once, at the first opening** (the installer makes it at [5/5]): the doubles merged, every line kept on the brand it printed; the two-fluid lines
  split; sutures listed apart; IV cannula 18 / 20 / 22; Piperacillin + tazobactam with his brands. His own edits kept. Two workers at once: one makes it.
* **The Scan App's door** `/finance/ot/api/library` keeps every key it had and adds `brands[].brands` and top-level `merged` (old id → new id), told
  to the Scan App on the board.
* **Case pack:** a line of a medicine with more than one brand gets a picker; the same medicine from two lists is one row, the counts added;
  discharge prints the line's brand.
* Install: `bash /root/deploy/repo/deploy_kits/S1582_OT_BRANDS/install_S1582_OT_BRANDS.sh` · undo: the same with `--undo` (the files AND the
  library's tables as before this kit, kept at /root/finance/otl_tables_before_S1582.db — an edit made since is lost).
* Proof in the build: walk_s1582 48/48 (made-up data, and today's finance.db copy), control red; walk_s1582p 11/11, control red; the browser walks
  (walk_s1582_browser 25/25; S1578's 25/25, S1579's 20/20, S1580's 14/14 on the new page; his edit page 16/16) at 390 and 1366 px; four workers at
  once made the change once; the tables put back byte-equal; the rehearsal on a made-up root.
