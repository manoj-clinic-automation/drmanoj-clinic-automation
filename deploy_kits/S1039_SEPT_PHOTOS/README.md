# S1039_SEPT_PHOTOS — kit S1039 · 01-Dec-2026 · the parent's session 587 · his word 11:11 IST: "Close them"

The X-ray photos parked in the X-ray check folder with no matching clinic ID from before 01-Oct — the same cut-off as S1035's backlog — are
closed as "old, not chased". In the 01-Dec copy: 6 photos (20 and 25 September; the screen showed them as three groups).
`s1039_sept.py --apply` writes for each the answer every list already honours (`not_xray` in `record_check`, what a staff tap
writes), with S1039's own words saying why and by whose word; the photos stay where they are in Drive. Refused if more than 10 are
open before the cut-off (not what he was shown). Audit (server only): `/root/finance/logs/xray_sept_S1039.json`.
No code changed, no service restarted.

**Proof:** `walk_s1039.py` on a copy of the database through the real X-ray check list (`check_screens._parked`): the count, dry
writes nothing, apply closes only those before 01-Oct, again does nothing, undo puts every one back, undo keeps an answer someone
gave since (7/7); the installer runs it before touching the live database and checks the count is 0 after.

**One line** (after his publish; chained after S1038's):
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1039kit && \cp -rp /root/deploy/repo/deploy_kits/S1039_SEPT_PHOTOS /tmp/s1039kit && bash /tmp/s1039kit/install_S1039_SEPT_PHOTOS.sh`
**Undo:** `bash /tmp/s1039kit/undo_s1039.sh`
