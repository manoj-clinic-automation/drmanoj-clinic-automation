# S1081_DARPAN_DROP_RETURNS — Sanjeevni, S602, 02-Dec-2026 (the owner's word 14:29 IST)

**His word:** "Yes to both, and removing a dealer's last medicine does not come to me for approval. It stays with Darpan only."

**What changes (two files, Sanjeevni's own):**
- `/root/finance/order_today.py` (S1033 TO f5cf54d0) — one block before `main`: Darpan's ✕ on a dealer's LAST medicine of today's system
  order (refused until now: "इस सप्लायर की आख़िरी दवा नहीं हट सकती") takes that dealer off today's order. The row is set held WITH its
  lines (never emptied, never deleted — F-1804's Drop), audited in `order_sysorder_act` as `drop` by darpan; no approval asked of anyone.
  His OK and reception's cards read open rows only, so nothing of that dealer goes today. The owner's own ✕ stays as it was (his Drop is
  his). Switch: setting `sysorder.darpan_drop` (`0` = as before). Any fault: the old answer stands.
- `/root/finance/darpan_kal.html` (S1033 TO 5a6c5230) — one exact edit in "डीलर को वापसी": under the open returns, "ले गए (N)" — the
  returns the dealer's man picked up in the last 7 days (slip, dealer, value, day; each medicine, packs, batch). Read only.

**Why:** 02-Dec 14:22 — Darpan could not remove DOLONEX 2 ML INJ (Yogendra's only line; it should not have been on the list, see S1082),
and R-0003 (VFER 500, Shivaaz, picked up 13:03, signed slip B-0381) left his box the moment it was picked up.

**Proven:** `walk_s1081.py` on the 02-Dec copy 9/9 (last medicine -> held, lines kept, audited once; two medicines -> one removed as
before; then the last -> held; the owner's ✕ refused as before; the switch; the OK's rows leave the held dealers out; the box drawn in
node: open R-0002 + today's picked R-0003, a 20-day-old one not shown). Control on the live files 5/9 red. Mutant (any viewer) killed.
Rehearsal on a made-up root 9/9.

**Install:** `cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1081kit && \cp -rp /root/deploy/repo/deploy_kits/S1081_DARPAN_DROP_RETURNS /tmp/s1081kit && bash /tmp/s1081kit/install_S1081_DARPAN_DROP_RETURNS.sh`
**Undo:** `bash /root/deploy/repo/deploy_kits/S1081_DARPAN_DROP_RETURNS/undo_s1081.sh`
