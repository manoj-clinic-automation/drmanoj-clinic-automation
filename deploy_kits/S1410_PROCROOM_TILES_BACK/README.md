# S1410_PROCROOM_TILES_BACK — kit S1410 · Scan App session 713 · 16-Dec-2026

**What it is.** The owner, 14:06 IST: the tiles on top of the Procedure room page are gone since yesterday; his **"build"** 14:10.

**Cause.** S1362 put one page for him and Shavez in the old page's place; the tiles carry money, so they were left out for both.

**The change.** `/root/assetapp/procroom.py` 72fc8041 (S1406) → TO: ONE appended block (`block_s1410.py`), rebuilt on the box (`make_s1410.py`). No data step.

1. His login only: the six tiles on top (spent, revenue, procedures done, Fibrecast in stock, waiting, morning screen); under the stock, the financial year month by month, folded. Shavez's page is unchanged, no rupee on it.
2. Challans whose rates have not come yet are said on the Spent tile and in the month.
3. `?ym=` / `?fy=` (the old page's month picker and links) open the old page again.

**Proof.** `walk_s1410.py` on the real app with a made-up slip book: kit 16/16 (every tile equal to the old page's), control (72fc8041) red, six mutants red; S1406's and S1362's walks unchanged. Rehearsal: dry · red at [4/5] · red at [5/5] · install · again · undo · reinstall · drift.

**Install (one line on the server):**
```
cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1410kit && \cp -rp /root/deploy/repo/deploy_kits/S1410_PROCROOM_TILES_BACK /tmp/s1410kit && : > /root/deploy/S1410_install.log && (setsid nohup bash /tmp/s1410kit/install_S1410_PROCROOM_TILES_BACK.sh > /root/deploy/S1410_install.log 2>&1 < /dev/null & tail -n +1 -f --pid=$! /root/deploy/S1410_install.log)
```
**Undo:** `bash /tmp/s1410kit/undo_s1410.sh`
