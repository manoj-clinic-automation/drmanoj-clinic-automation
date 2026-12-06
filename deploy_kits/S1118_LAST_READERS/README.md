# S1118_LAST_READERS — Sanjeevni session 625, 06-Dec-2026 (S617_BUILD_SEQUENCE SJ-3, the last readers)

The item ledger's bill panel, the Marg bill watch's paper panel and the staff scan question's candidate bills now pair a paper's lines
with Marg's by the one reader's word (provisional_s781._s1112_same -> bill_name.verdict), as the Purchase bills page, the order book and
the tracker already do (S1108 / S1112). Three files: /root/finance/item_ledger.py 0b33b254, marg_billwatch.py 9edda626, scan_ask.py
13787e07 -> TO (TO_PINS.md5). The switch order.reader_pair ('0' = the old name rule) covers these too.

Install (one line, on the server):
    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1118kit && \cp -rp /root/deploy/repo/deploy_kits/S1118_LAST_READERS /tmp/s1118kit && bash /tmp/s1118kit/install_S1118_LAST_READERS.sh
Undo: `bash /root/deploy/repo/deploy_kits/S1118_LAST_READERS/undo_s1118.sh`
