# S982_STOCK_SECTION — STOCK as its own section (kit B of S543_BATCH_SWAP_DESIGN; D1113 §2.5)

**28-Nov-2026 · Sanjeevni session 547 · by Opus · his "YES, AND YES TO YOUR CALL ALSO" (20:04 IST).**

**The ruling (D1113 §2.5).** For a batch swap Darpan makes ONE Marg sale and ONE sale return whose customer name is **STOCK**. STOCK is its
own section wherever Home and Procedures appear: Darpan's day and cash (never in the cash he hands over), the sale check (never
"home/procedure not deducted"), the owner's month table (a stock adjustment column), the returns report (a STOCK return is not a customer
return: out of the counter-return count and the return %), the bank / UPI match (never looked for). The name is matched as the **whole**
customer name (capitals, marks as spaces), never a part of one.

**The call (his "yes" 20:04).** `day_noncash_bill.head` allows three heads only (a CHECK); a new head would mean rebuilding a live money
table. So a STOCK sale is written as head `other` with `head_text` **STOCK ADJUSTMENT**, and a STOCK return as one `cash_adjustment`
whose reason starts **"STOCK credit note "** — the road home / procedure bills and their credit notes already take. The drawer
(`v_day_cash`, `v_cash_ledger`) therefore never counts a STOCK rupee, and any page not changed here still shows it as "other, without
cash" (safe). The parent's `finance_app.py` / `finance_ingest.py` need no change (the ingest's call into `day_resync` carries it).

| file | FROM → TO | what |
|---|---|---|
| `/root/finance/stock_adj.py` | NEW → 834b7c66 | the one place: the name rule (setting `noncash.stock_names`; default STOCK, STK, STOCK ADJ, STK ADJ, STOCK ADJUSTMENT, STOCK SWAP, STK SWAP, BATCH SWAP — whole names only), the marks, `stock_bills`, `text_bills`, `day_stock` |
| `/root/finance/day_resync.py` | 0480d1cc → 2786a17b | STOCK first (whole name), then home / procedure; the sale → the marked row; the return → "STOCK credit note" |
| `/root/finance/darpan_kal.py` | b9967ca6 → 52b55b93 | expected cash − the STOCK net; the +/- line keeps home / procedure returns only (day, month and day list alike); a stock column = its net |
| `/root/finance/darpan_kal.html` | f9fc6cfe → be840dbf | Darpan's line "− STOCK bill (batch badla — cash नहीं)" (only when it moves his cash); the owner's view: sale · return |
| `/root/finance/darpan_month.html` | cee5478b → 2b26cfb1 | "− Stock adj." in the month table and "− Stock" in the day table (header, rows, total) |
| `/root/finance/darpan_app.py` | e9e69393 → 1bc7c7df | Darpan's card: `categories.stock`; his net cash never counts it |
| `/root/finance/darpan_card.html` | 8510c9cb → 679643d8 | his card: the STOCK category, the net-cash words, the drawer line |
| `/root/finance/sanjeevni_cash.py` | 818ed0a2 → 10cf9e5e | month rows: `stock_p`, `stock_back_p`; "other" and cash income never hold a STOCK rupee |
| `/root/finance/sanjeevni_approvals.py` | b9d27f27 → e194c0bb | the Hub's month: `stock`, `stock_back` |
| `/root/finance/finance_ui/finance_approvals.html` | 0f1a517e → 34141b06 | the Hub: the month's stock adjustment; the day's STOCK line before "Cash received"; returns: a STOCK group, never counter / non-cash |
| `/root/finance/sanjeevni_day.py` | c0f11163 → af5f979c | the Hub's day: STOCK out of "Without cash", its own `stock` line, "Cash received" never counts it; a STOCK return named as such |
| `/root/finance/sale_check.html` | 53cf611f → 0ac532f8 | Bhati's sale check: the STOCK line before "Cash mila", never inside "Home / Procedure dawa" |
| `/root/finance/sale_check.py` | 5a0bf967 → 00126cf6 | Bhati's day payload carries the STOCK line to his page (re-look MUST) |
| `/root/finance/returns_kinds.py` | a1b9ea77 → 4f085370 | a STOCK return: its own count and group, out of the counter returns and the %, never his OK, never "can't be checked"; the % base never holds a STOCK rupee |
| `/root/finance/bank_match.py` | 6ada9a34 → 16007613 | a STOCK bill is never looked for in the bank |
| `/root/finance/batch_swap.py` | 5ed7cdc7 → c2ae0531 | the judge: on a day with a bill NAMED STOCK, a bill whose text is known and is not STOCK is never his; a named lone return is his half; a line one case holds is never another's |

The sale check's "home/procedure not deducted" (`sale_check.py`, unchanged) reads the home / procedure words only, so a STOCK bill never
appears there; its page shows the STOCK line. Nothing in the database is changed at install; rows appear when Darpan's first STOCK bills come in a sale report.

**Reviews.** Cold review NOT SAFE: 3 MUST (the Hub's day / Bhati's sale check took the STOCK sale off 'Cash received' with no return back — a false 'zyada' on every swap day; the STOCK return named a home-medicine return; the judge skipped a whole day whose names were not yet in) + 9 SHOULD — all MUST and 7 SHOULD built in (S5: the parent's month_read.py has no stock line — named to the parent; S8/S9 noted). Second look SAFE (SHOULDs built in: the module check under the service's own python, undo refuses to revert a later kit, a truthful restore message). Re-look: 1 MUST (Bhati's payload never carried the STOCK line -- `sale_check.py` added) + 2 SHOULD (the STOCK return matched exactly) built in.

**Proof.** `walk_s982.py` 45/45 (twice) on made-up 2099 days over a COPY of the live database (a same-day pair, a lone sale, a lone
return, a customer "STOCKIST RAM", home medicine as before), each day against its twin without STOCK: Darpan's expected cash, his
card, the month lists and cash income identical; the control red on the live files (22 checks — today a STOCK return counts as a counter
return and a lone STOCK sale lands in Darpan's cash). S979's, S927's and S939's walks the same on old and new files (S930's and S399's
too, in the build VM). The live read on a copy: 245 figures over the last 45 real days (Darpan's expected cash, the month and day lists, the Hub's months, days and Cash received, the returns, the bank's bill list, the labels) identical with the old and the new files.
Rehearsal on a made-up root. NO_PHONE_NUMBERS clean.

    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s982kit && \cp -rp /root/deploy/repo/deploy_kits/S982_STOCK_SECTION /tmp/s982kit && bash /tmp/s982kit/install_S982_STOCK_SECTION.sh

Undo: `bash /root/deploy/repo/deploy_kits/S982_STOCK_SECTION/undo_s982.sh` (rows already written stay as head `other` — still never cash).

S982_STOCK_SECTION · 28-Nov-2026 · Sanjeevni session 547 · D1113
