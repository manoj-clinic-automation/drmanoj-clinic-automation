# S1157_SYSORDER_ON_THE_WAY — the system order's "on the way" from the order book

**Sanjeevni session 636 · 07-Dec-2026 · S617_BUILD_SEQUENCE row 8 (K4b-1), "the system order's on the way (order_rules._on_order_units)" · his "go" 06:31 IST.**

The system order subtracts what is already on the way before it suggests a quantity. That figure came from its own reading of the order tables. On the 07-Dec copy it counted **PANSPED L 300** and **ROSIKA FORTE 600** — both lines the order book reads "not supplied — dropped 04-12" — and missed **DFO 4X GEL 12** and **TYRO BR 100** (10 strips still due by 07-12).

With this kit, on the count basis (the live one) and when `book.pages` names `sysorder`, the on-the-way is the order book's open lines only (on the way + still to come; what is still to come × pack size, per item). Any other basis, no book, or any fault: the old reader exactly.

Effect on the copy: the system order's plan differs in **one line** — ROSIKA FORTE is now suggested (its 04-12 order never came). The orthotic block is unchanged. **The system order stays held (D1240)** — nothing reaches Darpan, reception or a dealer; no screen changes. The night check's three "order list vs book" reds (PANSPED L, ROSIKA FORTE, TYRO BR) go.

| file | from | to | what |
|---|---|---|---|
| `/root/finance/order_rules.py` | 7201cf1a | `TO_PINS` | one block before main (nothing else changed): `s1157_on` · `s1157_on_order` · `_on_order_units` wrapped |
| setting `book.pages` | `…,hub,item` | `+sysorder` | set at [5/6]; undo takes it out |

**Proof:** walk 9/9 twice on copies of the 07-Dec database with a spine from the Marg archive; control on the live file 5/9 red (the kit's own checks); a mutant killed (the count-basis condition); plan identical with the switch off; rehearsal on a made-up root.
Undo: `bash /root/deploy/repo/deploy_kits/S1157_SYSORDER_ON_THE_WAY/undo_s1157.sh` ('sysorder' out of book.pages, order_rules.py back, restart).
