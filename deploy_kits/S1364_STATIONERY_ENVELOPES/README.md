# S1364_STATIONERY_ENVELOPES — kit S1364 · Scan App session 711 · 15-Dec-2026

**What it is.** His words 11:50–12:00 IST and his **'Build' 12:07** on the X-ray mock-up v5 (canvas `GdvJuByneS8KAXPteykjVG`): "small x-rays are done more"; "one envelope per patient, all films go in one envelope, if both size films used for a patient then 1 large is used"; "envelopes get printed 250 at a time".

**The change.** `/root/assetapp/stationery.py` 7087e5ff (S1357) → TO: ONE appended block (`block_s1364.py`), rebuilt on the box from its own bytes (`make_s1364.py`). No data step.

1. **The X-ray records' use:** one envelope per X-ray slip (one patient's visit) — large when any study takes an 11×14 film, else small when every study is 8×10. (Was one per study.)
2. **The two X-ray envelopes** are used by the X-ray records (the last 30 days), not by the drop between two shelf counts; their stock = the last count + prints − the X-rays since it; under a month left = low.
3. **The demand order:** a low X-ray envelope is ticked with **250** (printed 250 at a time).
4. **Read-only door** `GET /scanapp/stationery/api/envelopes` (owner, Shavez) — for the X-ray page's film cards; **his console** gets a line when a size is low.
5. **The switch of S1365** — *Automatic X-ray film orders* (`xray.auto_order`, OFF) — on his Switches card.

**Proof.** `walk_s1364_app.py` on the real app with made-up rows: kit 7/7; control (7087e5ff) 5 red. S1357's walk on the new file 18/18. Rehearsal on a made-up root: dry · red at [4/5] · red at [5/5] · install · again · undo · reinstall · drift.

**Install (one line on the server, before S1365):**
```
cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1364kit && \cp -rp /root/deploy/repo/deploy_kits/S1364_STATIONERY_ENVELOPES /tmp/s1364kit && : > /root/deploy/S1364_install.log && (setsid nohup bash /tmp/s1364kit/install_S1364_STATIONERY_ENVELOPES.sh > /root/deploy/S1364_install.log 2>&1 < /dev/null & tail -n +1 -f --pid=$! /root/deploy/S1364_install.log)
```
**Undo:** `bash /tmp/s1364kit/undo_s1364.sh`.
