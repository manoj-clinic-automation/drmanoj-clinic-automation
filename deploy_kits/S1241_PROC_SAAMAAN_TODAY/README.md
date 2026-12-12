# S1241_PROC_SAAMAAN_TODAY — every slip of today carries 'Saamaan' (the Scan App's session 679, 12-Dec-2026)

**His report 20:45:** slip 1719 (B/E fibre slab, made 19:44) had no **Saamaan** on the slips desk, though the two other procedures of the day had.

**Cause (read live, his login, read only):** Kal ke procedures for 12-12 listed slip 1719 as *"Docterz mein nahi hai, isliye nahi hua maana"*.
Docterz's day report had come in and had no procedure line for that patient's ID, so the slip was judged *not done* — and the desk's door,
Kal ke procedures and Fill now all left it out.

**Now:** Docterz's word is the next morning's judge, not the same day's. A slip of **today** is never judged by it (S1236's promise: the
saamaan as soon as the slip is made). A slip whose saamaan is **already saved** is never hidden on any day. Earlier days' slips that were not
saved keep the old rule (Docterz confirms).

File: `/root/assetapp/procroom.py` 3dac2a87 → TO (TO_PINS.md5) — one block before the file's foot (`block_s1241.py`, `make_s1241.py`).
Walk `walk_s1241_app.py` 6/0 on the real app; the control on the live file 4 red; mutants m1 (today judged) · m2 (saved hidden) each red;
S1236, S1238, S1133, S1137, S1138's own walks the same today and with the new file. No data step.

Install: `cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1241kit && \cp -rp /root/deploy/repo/deploy_kits/S1241_PROC_SAAMAAN_TODAY /tmp/s1241kit && bash /tmp/s1241kit/install_S1241_PROC_SAAMAAN_TODAY.sh`
Undo: `bash /tmp/s1241kit/undo_s1241.sh`
