# S1406_YUVIKA_CHALLAN_HOME — kit S1406 · Scan App session 713 · 16-Dec-2026

**What it is.** The owner's report 12:27 IST: Yuvika's latest handwritten challan (B-0449) sat on the pharmacy lane and never reached the Procedure room page.

**Cause.** The Procedure room reads the clinic lane only. Reception chose Pharmacy (the slip is made out to "Sanjeevni Medicos"), and nothing looks for a Yuvika slip there. B-0402 (04-12) was the same, moved by hand.

**The change.** `/root/assetapp/procroom.py` 00a87376 → TO: ONE appended block (`block_s1406.py`), rebuilt on the box (`make_s1406.py`).

1. Yuvika's paper with **no bill number** that is a challan / estimate, or read as handwritten, goes from Pharmacy to the Procedure room by itself — after every reading, and when the Procedure room page or its console door opens. Filed as her earlier slips (an estimate, accepted). Left alone: numbered bills, month summaries, credit notes, vouchers, printed papers with a total, braces only, anything linked to a Marg bill, anything a person placed, scans before 01-12-2026.
2. The check page: "read as …" beside a line that matched no item; "Not the procedure room's — send it to Pharmacy" (it then stays there).
3. Switch on his Switches card: `procroom.challan_home` (absent = ON).

**Proof.** `walk_s1406.py` on the real app with made-up papers: kit 19/19, control (00a87376) 14 red, eight mutants red. Rehearsal: dry · red at [4/5] · red at [5/5] · install · again · undo · reinstall · drift.

**Install (one line on the server):**
```
cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1406kit && \cp -rp /root/deploy/repo/deploy_kits/S1406_YUVIKA_CHALLAN_HOME /tmp/s1406kit && : > /root/deploy/S1406_install.log && (setsid nohup bash /tmp/s1406kit/install_S1406_YUVIKA_CHALLAN_HOME.sh > /root/deploy/S1406_install.log 2>&1 < /dev/null & tail -n +1 -f --pid=$! /root/deploy/S1406_install.log)
```
**Undo:** `bash /tmp/s1406kit/undo_s1406.sh` (or the switch off). A paper already moved stays where it is.
