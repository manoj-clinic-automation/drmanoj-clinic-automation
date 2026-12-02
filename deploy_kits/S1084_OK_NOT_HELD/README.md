# S1084_OK_NOT_HELD — Sanjeevni, S603, 02-Dec-2026 (the owner 16:29 IST)

**His words:** "Darpan can't do so much, and it's very difficult and frustrating for me to constantly get so many system errors that plague
his pages to be constantly corrected by you, so he can't answer the 9 lines, solve accordingly."

**What happened on 02-Dec:** Darpan's Marg sheet of 15:41 (3 Yuvika braces) could not be made final: his OK read "pehle 9 faisle" — nine
old order lines to answer first. Five of the nine were not questions at all: the four Gunina lines of 30-11 were still on their way (due
02-Dec 18:00) and Q2-7 CAP had arrived (bill scanned, Marg to confirm) — the old-line list reads order_track's raw state, the purchase
flow page reads the judged one (S1057). At 15:57 the doctor's "Make final" on his Purchase orders page only made the comparison copy of
the system's own list (3 lines) — it never carries Darpan's sheet.

**What changes (two files, Sanjeevni's own):**
- `order_d1053.py` (S1033 TO 47f956f1) — one block at the end wrapping `questions()`: `pending` is always 0, so Darpan's final, the
  system-road OK (order_road.pending reads it) and the nudges go on his one tap. The lines stay on his tab with their buttons; an
  unanswered old line is simply not added today, an unanswered raised card line stays on the order. A line that `order_flow.groups()`
  (the one reading of the purchase flow) reads as on its way, arrived waiting for Marg, came or settled is not listed at all; short /
  not come / out of stock / late / missing stay. `clear_cache()` also forgets the flow reading after a write.
- `order_today.py` (S1081 TO a983208e) — one block before main: on a day Darpan's Marg sheet is in and not yet OK'd (the Marg-sheet road,
  D1053 live, no system-road OK made), his page's button reads "OK — Darpan's order (hh:mm) to reception" and does exactly Darpan's OK
  (`order_d1053.make_final`: the sheet's cards and his ticked system lines go, WhatsApp opens, the system list closes itself — S1033).
  A comparison copy made earlier that day stays in `order_sysfinal` but is not shown, so the button is there.
- Switch: setting `s1084.on` (absent = 1; `0` = both exactly as before). The database is not written by the install.

**Proven:** `walk_s1084.py` 8/8 on the 02-Dec copy: pending 0 (was 6); each old line follows the flow's reading (3 settled carries
hidden, 3 kept); make_final 200 (was 409 "pehle 6 faisle"); his page's button on a Marg-sheet day, Darpan's payload without it; his OK
= Darpan's final (by manoj); the button gone after; the switch off = as before; his page's script parses (node --check). Control on
the live files: 6/8 red. Rehearsal on a made-up root 9/9.

**Install:** `cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1084kit && \cp -rp /root/deploy/repo/deploy_kits/S1084_OK_NOT_HELD /tmp/s1084kit && bash /tmp/s1084kit/install_S1084_OK_NOT_HELD.sh`
**Undo:** `bash /root/deploy/repo/deploy_kits/S1084_OK_NOT_HELD/undo_s1084.sh`
