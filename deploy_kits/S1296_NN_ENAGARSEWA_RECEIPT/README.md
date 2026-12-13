# S1296_NN_ENAGARSEWA_RECEIPT — Scan App S696, 14-Dec-2026

His 00:06 report: he paid the third Nagar Nigam property on e-NagarSewa (the Nagar Nigam's own portal showed a lapsed certificate),
added the receipt, typed the boxes and saved — the property still showed unpaid. The e-NagarSewa receipt prints no tax year, a
dd-mm-yyyy date and 'Fees(Rs.)'; the reader left the year empty, and the save refuses a year typed like '2026-27'.

One appended block in `/root/assetapp/licences.py` 64df54b8 (nothing above it changes; no table, no data, no cron):
- the e-NagarSewa receipt is read — property ID, transaction date, fees, reference and transaction number; the year from the
  reference (PT + the city's 3 digits + '2627' = 2026-27), marked 'check' and flagged when it skips
  an owed year; never the owner's name or the mobile number;
- a year still empty on the reading is filled with that property's oldest unpaid year, and the note says so;
- the save takes '2026-27', '2026–27' or '2026/27' as 2026-2027;
- **Pay on e-NagarSewa** (its home page — its login page refuses a direct link, 'Invalid Referrer') is the first button, with the
  login steps; the Nagar Nigam's own portal stays as the second link;
- a receipt with no tax or rebate printed shows only what was paid.

**Install** — `cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1296kit && \cp -rp /root/deploy/repo/deploy_kits/S1296_NN_ENAGARSEWA_RECEIPT /tmp/s1296kit && bash /tmp/s1296kit/install_S1296_NN_ENAGARSEWA_RECEIPT.sh`

**Undo** — `bash /root/deploy/repo/deploy_kits/S1296_NN_ENAGARSEWA_RECEIPT/undo_s1296.sh` (receipts kept since stay kept)

**Proof** — walk 30/30 on the real app (S1287's whole walk + E1–E7), twice; control 7 red on the live file (E1–E7); mutants m1–m3
each red (E5,E7 · E1,E2,E7 · E4,E6); his real e-NagarSewa receipt read on pypdf 3.17 and 7.1 (2026-2027, ₹757.00, 13-12-2026); his two
Nagar Nigam receipts read byte-for-byte as before; the earlier walks (S1229 … S1292) the same; cold review SAFE (its MUST — the year
from the reference is marked 'check', and flagged when it skips an owed year — and four SHOULDs applied); live shape at [3/6] on the
box; rehearsal on a made-up root.
