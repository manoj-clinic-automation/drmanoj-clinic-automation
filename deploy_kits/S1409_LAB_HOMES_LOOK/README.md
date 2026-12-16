# S1409_LAB_HOMES_LOOK (the parent, S723, 16-Dec-2026) -- the lab parts of Dr Bhawna's home and of Ranjit's and Sukhveer's
**What.** NK Pathology's list (S721), on the owner's go (canvas SX6VfhWkgaZDzfodpmxVgF v3, board 3). Darker words on stronger colours, no text size changed. Patients as rows of
one white box with a thin line between. Dates '14 Dec'. 'balance' for 'baaki' in the lab staff's card, 'Pehle se balance', 'Subah ki list: N balance', 'Centres'. 'Agilus' for SRL.
**With NK's new fields** (none of them needed): `strip_line` on a patient -> name + tags / Lab No. and date, once / tests and the doctor (his 14:08: keep the doctor; the long number and the
old time go). `critical` in the lab staff's feed -> the red critical values on Ranjit's and Sukhveer's homes too (his 14:08). `sugar` {today, yesterday: {lab, dth}} -> two boxes at the foot of her lab tile. An alert with `name` and `strip_line` (and `tag`, `tests`) -> the same row.
**Not touched:** the other tiles' colours (attendance, petty book, scan, cash, forms), every other home, NK's files.
**Files.** `/root/finance/bhawna_home.py` fd36112d . `/root/finance/staff_home.py` c031ae71 -> this kit's. clinic-finance restarted.
**Proof:** walk_s1409.py 10/10 (4,338 answers equal for everybody else; the files before seen red); drawn with made-up patients at 390 and 360 px, with and without NK's fields.

**The one line (VPS):**

    cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1409_LAB_HOMES_LOOK/install_S1409_LAB_HOMES_LOOK.sh
