# S1020_HOLD_RELEASE — kit S1020 · 30-Nov-2026 · Sanjeevni session 575 · D1178 (his Release of a dealer's hold)

**What it does** (his word 18:31 IST: rule B reversed — a credit still awaited from a dealer holds the NEFT; mock-up
https://claude.ai/artifact/PYj8NcQqukGtEZZpGu3a1E, his "Ok" 18:43 IST):
- **The box on his purchase check** (`/finance/purchase/page/check?month=…`), right under the NEFT strip, only under rule A and only while a
  credit is awaited from a dealer (S1017's stages *waiting* / *paper*): *Credits awaited from dealers — holding this month's NEFT*, one row
  per dealer — since when, *from <month>* or *carried from <month>*, what is awaited, and **Release** (first tap: *Tap again to release*; the
  second tap releases; no pop-up). After a release the row reads *released by you dd-Mon hh:mm · Carried into <next month>'s settlement. Not
  deducted* with **Undo**. Never on a finalised month.
- **A release** is per dealer, per month (table `s1020_release`, made at his first Release; audited in `purchase_audit` as
  `s1020_release` / `s1020_release_undo`). The released credits leave THAT month's two hold counts (S1017's code objects: the month line /
  lock reasons and row 8), so the month can finalise. Every other reader (Amir's card, row 6, the dealers' summaries, the scan access) still
  sees the credit pending.
- **The carry-forward**: the same credit holds the next month again (S740's own `month <= M` rule), its row marked *carried from <month>*,
  until the dealer's credit note or a later bill settles it (S740 closes it by itself) or he releases it again.
- **The payment sheet**: the dealer's line (S1017's row) reads *Credit awaited from this dealer: return slip R-… ₹… (November; released by you
  01-Dec, carried into December's settlement) — not deducted; …*, and next month *(…; carried from November, holding this month)*.
- **The month line** (hub, step view): *… · 1 credit released by you (carried to December)*.
- Under rule B (`preturn.month_rule` = B) nothing here acts; S1017's rule-B filter is carried over unchanged (re-implemented in the new
  `s740_pending`, which replaces S1017's wrapper).

**Files** (FROM → TO in `TO_PINS.md5`): `/root/finance/scan_register.py` f24190d2 · `/root/finance/purchase_app.py` 5bb29fd1 — each one
appended block. Read only, pinned: `purchase_return.py` 16064305 · `amir_day.py` 4a5d1360 · `voucher_scan.py` 105da057 ·
`/root/assetapp/claude_reader.py` 4a66ee35. No crontab line; no setting.

**Proof:** `walk_s1020.py` on a copy (rule A set as on the box): an awaited credit -- the real one (JANTA, Oct, waiting) on the 30-Nov copy, or, when the live copy holds none (19:07 IST: Janta settled), one made on the copy (a recorded return + Marg's purchase return of it) -- holds its month;
released → November clear, words name it, Undo shown; a second release refused; one live release per credit per month (unique index);
December holds again, *carried from November*; payment-sheet words both months; released again for December; both undone → as before;
bad input refused; a finalised month (October): no box, refused; rule B: S1017's filter as before, no box; the door doctor-only. Control red
on the FROM files. With no release, every month's step view (box aside), month line, lock reasons and payment sheet are byte-equal FROM vs
TO under A and B. S1017's walk the same on FROM and TO. Rehearsal 9/9 on a made-up root.

**Install** (his publish + one line):
```
cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1020kit && \cp -rp /root/deploy/repo/deploy_kits/S1020_HOLD_RELEASE /tmp/s1020kit && bash /tmp/s1020kit/install_S1020_HOLD_RELEASE.sh
```
**Undo:** `bash /tmp/s1020kit/undo_s1020.sh` (the table stays; the old files never read it).
