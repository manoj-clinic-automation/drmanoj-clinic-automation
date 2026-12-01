# S1052_RETURN_SLIP_FILED — kit S1052 · 01-Dec-2026 · Sanjeevni session 589 · his "GO" 19:27 IST

**What it fixes.** The first real purchase return (R-0001, L.K. Drug House, NEWTEL H 40 ×3, ₹109) went through the returns desk
correctly — set aside, slip printed, signed slip scanned (B-0369), picked up by itself 11:29. But the scan itself stayed kind
**'Pharmacy'**: the Scan App's reader read it right (S1017: stock voucher, type RETURN, R-0001, no seller, no amount), yet S973's heal
files a reading as 'Stock voucher' only when it carries a **Marg** voucher number (L… / AD…). So every Sanjeevni reader (kind 'Pharmacy'
only) took the slip for a dealer's bill: *Purchase bills → Needs one look: the supplier is not read, the total is not read*, and a
*Supplier not known* question to reception. S1017's own walk laid its slips already filed, so it never met S973's rule (an F at the close).

**What it does.** One appended block in the Scan App's `/root/assetapp/asset_register.py` (PLANNED board v2958, D646): `_s973_heal` —
the name every S973 road calls (after each reading, after each POST, at start) — ALSO files as 'Stock voucher' a pharmacy-lane paper
still 'Pharmacy' whose reading is `stock_voucher` / `RETURN` with an R-number and no seller on its row; the same compare-and-set, audit
(`server (S973 …; S1052 …)`, so a person's re-lane after it stands), and switch (`read.stock_voucher` = off). At start (`_s973_heal(who="server (S973 start)")`) it files the slips
already scanned — R-0001. The returns desk reads 'Stock voucher' and 'Pharmacy' alike (`purchase_return.slip_scans`), so a pick-up is
unchanged; `purchase_scan_state` is rebuilt from the bills list each pass, so reception's question goes with it.

**Files** (FROM → TO in `TO_PINS.md5`): `/root/assetapp/asset_register.py` 9cd00d72 → 1c0883b0. Read only, pinned:
`claude_reader.py` 4a66ee35 · `/root/finance/purchase_return.py` 16064305. No crontab line, no setting, no Sanjeevni file changed.

**Proof:** `walk_s1052_app.py` 14/14 on the REAL scan app (its own made-up database): a slip scanned → 'Stock voucher' R-0012 off
Sanjeevni's bill selection; an old unfiled slip (the R-0001 shape) filed by the start's heal and by the heal after a POST; no R-number /
not RETURN / a seller on the row → untouched; a person's way back stands; the switch off → nothing; a Marg voucher and a dealer's bill as
before; the returns desk still finds every slip; a Marg voucher filed by the same start call keeps S973's own label (the undo touches only the slips). Control on the FROM file: 5 of 5 red as they must. Two mutants: the audit label without
'S973' (P1, P2, P5 red — killed); the seller guard dropped (P4 red — killed; the RETURN guard is doubled by the query's own filter).
S973's own `walk_s973_app.py` 26/26 on the new file. `rehearse_s1052.sh` on a made-up root.

**Install** (his publish + one line):
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1052kit && \cp -rp /root/deploy/repo/deploy_kits/S1052_RETURN_SLIP_FILED /tmp/s1052kit && bash /tmp/s1052kit/install_S1052_RETURN_SLIP_FILED.sh`
[5/6] prints the live count: slips filed · still as bills (counts only). **Undo:** `bash undo_s1052.sh` (the file back; the papers it filed
back to 'Pharmacy', audited).
