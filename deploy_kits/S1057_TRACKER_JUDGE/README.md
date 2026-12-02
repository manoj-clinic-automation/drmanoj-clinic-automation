# S1057_TRACKER_JUDGE — K1a: the order tracker's own judgement (Sanjeevni S596, 02-Dec-2026)

**What it changes for him:** his Purchase orders page, reception's strip, Darpan's tab and the Hub's Needs-you line (all read `order_flow.groups()`) stop showing medicines as "still missing" when a later bill carried them, stop calling an undelivered WhatsApp order "in Marg", and let an arrived order whose own bill is not yet in Marg wait ("arrived — Marg will confirm"). A line still short whose stock lasts past the dealer's cover days reads "not needed now — … on the shelf, about D days". A lapsed `.CASH` sheet line no longer reads as "an order never placed" (C3).

**Files:** NEW `/root/finance/order_judge.py` (read only — never writes; `stock_figure.carried()`, `porders.detect_supplies`, the stock of record untouched) · `/root/finance/order_flow.py` 2fa61006 → see TO_PINS (three small edits in `groups()`) · `/root/finance/order_sheet.py` 5f1dfdab → see TO_PINS (C3, one guard in `owner_lines`).

**Proof (02-Dec 03:21 copy, device VM):** walk 13/13 — still missing 12 → 1 + "not needed now" (the VM's pace is a stand-in: 30 days of Marg sales; the server's walk uses the engine's own rate), every one of the 102 done orders unchanged, every changed line printed (13), read-only (md5), the four readers draw, a fault inside the judge = the page exactly as before, C3. Control on the live files 3/3 red. Mutants 3/3 killed (rule 6 for call orders, the own-bill exclusion, the 7-day window). Rehearsal 9/9 (install, again, undo, FROM mismatch, red at [4/6] and [5/6], DRY).

**Install:** his publish, then one server line (in the installer's header). **Undo:** `bash /tmp/s1057kit/undo_s1057.sh`.
