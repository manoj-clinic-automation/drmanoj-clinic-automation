# S1090_ORDER_BOOK_SHADOW — plan v2 step 4, K4a: the order book, in shadow (Sanjeevni S612, 04-Dec-2026)

**His word:** OK on `S611_STEP4_PLAN_v2` (09:41 IST 04-Dec) — the build by Opus, K4a first. Governs: D1245, D1246, A-D216.

**What it is.** A NEW reader, `/root/finance/order_book.py`: events in (the order as placed · Darpan's OK · Marg's purchase lines · the scanned
bills waiting for Marg and their read lines · a scan not read · reception's taps · his "never came" · the dealer's "out of stock" · a newer order),
state out — every order line since `order.track_since` in ONE of five states (on the way · still to come · came · dropped · out of stock) with
its reason in words. Rule 3's window = the dealer's learned lead + 3, max 7 (Yuvika 7, setting `book.window_fixed`). Its own tables only:
`order_book_line`, `order_book_event`, `order_book_run`. **Nothing any page reads changes** — K4b-1 moves the pages one by one (`book.pages`).

`/root/finance/data_doctor.py` cff4423d → v1.3: ORDER_AGREE (the purchase flow · the order list's on-the-way · the stock record's waiting,
incl. I-8, against the book) · NO_REASON · BOOK_STALE · FALSE_CARRY read through the book.

Cron `# S1090_ORDER_BOOK`: the book every 10 minutes 08:00–22:50 and at 00:12 (before the 00:20 nightly check). No service restarted.

**Install (one line, after his publish):**
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1090kit && \cp -rp /root/deploy/repo/deploy_kits/S1090_ORDER_BOOK_SHADOW /tmp/s1090kit && bash /tmp/s1090kit/install_S1090_ORDER_BOOK_SHADOW.sh`

**Undo:** `bash /tmp/s1090kit/undo_s1090.sh` — the two crontab lines out, data_doctor.py back to cff4423d, order_book.py set aside.

**Proven (device VM, the 04-Dec 03:20 copy + a spine rebuilt from the PC's MargArchive, no assets.db):** walk 12/12 · control 11/12 red ·
5 mutants killed · rehearsal 9/9 on a made-up root. The first server run (10:55 IST) stopped itself at [3/6], nothing installed: the real B-0382
reads "(Unison) Knee Supp Hinged M" (no matcher paired it) and B-0399 carries two batches + 1 free. Fixed: near() (brand dropped, sizes exact)
and free goods counted; W04 asks only what the paper shows (the o148 belts came with reception's tap, not on B-0382). The server's own walk on a
copy of the live data, with the real scans, is the proof of the read path.
