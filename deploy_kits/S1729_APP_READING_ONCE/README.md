# S1729_APP_READING_ONCE — the Scan App, session 820, 30-Dec-2026

**Why.** Plan card c2f, tidy-up 6 of 8 (S724 kit 6; Step 0: `S806_C2F_STEP0.md`). `asset_register.py` (the scan app itself) had grown
by layers: the reading step `_s550_claude` defined seven times and `_bg_extract` seven, `_dup_by_triple`, `_dup_after_ocr`,
`_mark_maybe`, `_pass_s441`, `_create_intake_bill`, `_s601_asked`, `_s973_heal` twice or three times, each later one calling the
earlier under a saved name. Beside it F-2011: the reader may name a line it cannot read "unreadable"; S1109's guard caught number-only
names only, so a placeholder was saved as an item.

**What he sees.** Nothing changes — every paper is read, filed, joined and checked as before — except one thing: a line the reader
calls "unreadable", "[Illegible]", "Unknown item", "N/A" or "???" is never saved as an item (as a number-only line already was not).

**File.** `/root/assetapp/asset_register.py` 9dbadafe → 421aaeac (7,546 → 7,526 lines). Each earlier body now carries the name its
next layer already called (`_s550_claude_before_s750` … `_before_s1109`, `_bg_extract_before_s618`, `_before_s841` … `_before_s1109`,
`_s1101_triple_before`, `_s1091_dup_after_ocr_before`, `_s1101_dup_after_ocr_before`, `_s1101_mark_maybe_before`, `_s1101_pass_before`,
`_create_intake_bill_before_s973`, `_s601_asked_before_s731`, `_s973_heal_before_s1052`); the saving lines gone; the start heal at
S973's end calls the first body by its name. The first `_dup_by_triple` (never called — S1091's replaced it before any caller ran)
removed. **Left as they are, by decision:** `_bg_extract`'s S618 layer keeps its name — procroom's mount wraps `ar._bg_extract` at
import (S1406: her slip goes home after a reading), and S754 runs procroom's wrapper; the guarded layers inside try blocks (S1562,
S1564 menu items; S1571's `_s601_asked`, `_s737_where_fn`) — folding them would remove their guards; `ASSET_BILL_SCHEMA` and
`_SSO_SECRET` (try/except guards). F-2011: `s1729_placeholder_name`, `s1729_drop_name`; `_s1109_filter` and `_s1109_after` use it.
A new `FOLDED = "S1729"`.

**Proof.** `eq_s1729.py`: the live module beside the kit's, each loaded in its own process on one made-up root — 315 functions with
the same byte code, constants, names, arguments and defaults (19 now under the name the next layer calls); 197 values equal; procroom's
hook in the chain and the same 315 endpoints; `_s1109_filter` / `_s1109_after` differ as intended; new names FOLDED and the two
F-2011 helpers; none gone. `walk_s1729_app.py` (S1719's app walk, its probes the reading step's): the real app on a made-up root and a
frozen clock, the network replaced by a made-up reader (nothing leaves the machine), run twice live and once as the kit's: nine made-up
papers through intake and the reading step (tax invoice, a pharmacy bill, a credit note, a stock voucher, a return slip, a statement
joined as a page, a summary, a lab bill, a challan with number-only lines) — the result, every request and the rows after each; the
folded names called straight; every GET of /, /bills, /intake, /desk, /papers, /admin, /procroom for his login, Shavez, reception and
no login — 391 answers equal, noise 0; then the placeholder paper: only its own answers move, and its "unreadable", "[Illegible]",
"???", "Unknown item", "N/A" lines are not items while its real line is. Controls: the live file with `--fix` red (F-2011 not in it);
the kit's file without `--fix` red; the naive fold (procroom finds no `_bg_extract`) red. `mut_s1729.py` 9/9 fold mistakes red.
Rehearsed on a made-up box-shaped root (dry, install, again, undo, drift, red at 4, red at 5).

## Install (the owner)
After the publish, on the phone: `publish S1729`. Or the PC fallback:
`cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1729_APP_READING_ONCE/install_S1729_APP_READING_ONCE.sh`

## Undo
`bash /root/deploy/repo/deploy_kits/S1729_APP_READING_ONCE/undo_s1729.sh`

check: crawl -- no address changes; the reader's watch and the doctor see the reading step as before.
