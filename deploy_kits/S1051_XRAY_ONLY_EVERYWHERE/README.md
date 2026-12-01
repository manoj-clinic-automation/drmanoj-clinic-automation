# S1051_XRAY_ONLY_EVERYWHERE — kit S1051 · 01-Dec-2026 · the parent's session 588 · his 18:34 IST "fix here if possible"

**What it does:** a parchi with only a name settled on Check karein as **Sirf X-ray — Docterz mein nahi** (S1049; record_check answer
`xray_only`) now closes that X-ray everywhere "X-ray nahi hua" already does: **Report baaki**'s X-ray list and its count (and the evening
message's total, which reads them), the **3 pm / 6 pm nudge**, and Shavez's **date strip** on Check karein (and its "no photo" list).
Nothing is written by the code; only what is read changes. (Reception's Aaj ka kaam duty `alisha.xray_photo` reads DUTY_MAP, which is
shared with the Sanjeevni project — left for its own kit.)

**Files** (FROM → TO in `TO_PINS.md5`; `make_s1051.py` remakes each from the live bytes): `/root/finance/slip_log.py` aa91afee (one
appended block) · `/root/finance/xray_photo_nudge.py` 056c0acb (one block before its `__main__` guard) · `/root/finance/check_screens.py`
b8f86fa3 (two exact edits).

**Proof:** `walk_s1051.py` (6 checks, a made-up name-only parchi on a copy of the database); the control (the live files) RED at X01;
`rehearse_s1051.sh` on a made-up root.

**One line** (after his publish):
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1051kit && \cp -rp /root/deploy/repo/deploy_kits/S1051_XRAY_ONLY_EVERYWHERE /tmp/s1051kit && bash /tmp/s1051kit/install_S1051_XRAY_ONLY_EVERYWHERE.sh`
**Undo:** `bash /tmp/s1051kit/undo_s1051.sh` (refused if a later kit changed a file).
