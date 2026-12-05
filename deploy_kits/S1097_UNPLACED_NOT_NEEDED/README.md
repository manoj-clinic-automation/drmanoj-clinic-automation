# S1097_UNPLACED_NOT_NEEDED — "Not needed" on an unplaced statement file (the parent, S606, 05-Dec-2026)

**His words (05-Dec, 21:12 IST):** "In my packs page it lists others for me to confirm with a drop down, there is no way to remove one that's not needed there."

**What changes:** on https://followup.dr-manoj.in/finance/packs, each row of *Unplaced files — which account?* gets a **Not needed** button beside *this one*. The first tap arms it ("Tap again: not needed") and the second sets the file aside. There is no pop-up dialog, because his browser cannot answer one. A set-aside file is never offered again, never tried and never counted. It is listed under *Statement passwords › Set aside*, where one tap puts it back, and the next run then reads it again. A file already on the shelf is never set aside.

| file | owner | FROM | TO |
|---|---|---|---|
| /root/finance/packs.py | the parent | f14045f6 (S1062) | TO_PINS.md5. One appended block: `set_aside` widened from a closed locked file to any unplaced file (S503's own road is kept for a locked one); `_locked_list` also lists the set-aside open files. |
| /root/finance/packs.html | the parent | 4076c90b | TO_PINS.md5. The button on each unplaced row, and `notNeeded()`, a two-tap with no confirm(). |

**Proof (device VM, the 05-Dec copy):** walk_s1097 12/12 (made-up files: open, placed, closed-locked, opened-locked; the page's script parsed by node). The control on the FROM goes red (6/12). One mutant was killed (the placed-file guard). The installer repeats the walk and the control on a copy of the live database before placing anything.

**Install:** `cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1097kit && \cp -rp /root/deploy/repo/deploy_kits/S1097_UNPLACED_NOT_NEEDED /tmp/s1097kit && bash /tmp/s1097kit/install_S1097_UNPLACED_NOT_NEEDED.sh` · **Undo:** `bash /tmp/s1097kit/install_S1097_UNPLACED_NOT_NEEDED.sh --undo`
