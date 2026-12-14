# S1326_BHAWNA_NO_CKBAR — no "Check karein" bar on Dr Bhawna's pages

**His word, 10:07 IST 14-Dec:** the red banner "Check karein: 118" at the top of her portal on her phone should not be there.
It is kit S1022's bar (30-Nov): reception's whole Check karein list (X-ray photos to file, blood tests without a report), shown on
every clinic page to any login with a Check karein door. The owner's logins were already left out; hers was not.

**The change:** `/root/finance/bhawna_home.py` beba7fce → one hook: the bar's door `/finance/checks/api/bar` answers "no bar" for
the login bhawna (the bar then removes itself, also on her old tile home). Check karein itself, its tile and every other login are
unchanged. The S1321 off file (`/root/finance/_off/S1321`) brings the bar back with everything else.

**The one line (VPS):**

    cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1326_BHAWNA_NO_CKBAR/install_S1326_BHAWNA_NO_CKBAR.sh

**Proved:** walk 5/5 (her door: no bar; another login and the owner: the real door; Check karein opens for her; the off file), control
on today's file 4/5; S1321's own walk 21/21 on the new module. Rehearsal: dry, install, again, undo, red at 4, red at 5, drift.
