# S1701_KAL_BAR_BACK — Back / Forward in Kal ka hisaab's own bar (Sanjeevni S769, 28-Dec-2026)

The doctor's 05:47 walk raised S3 `noback:bhawna:/finance/darpan/kal` — "A page has no Back button for bhawna". Kal ka hisaab keeps its own green bar with *Portal home* (S1323, his FINAL mock-up), so the parent's `home_frame` puts no bar of its own on it (Dr Bhawna's bar steps aside for the words "portal home"; Darpan's for `s1323bar`) and S1694's Back / Forward never reached the staff there. `/root/finance/darpan_kal.py` af3c90f4 → TO_PINS: `page_kal` passes the page through `_s1701_nav`, which puts the parent's own pair (`home_frame.nav_pair`, white on the bar's green; Forward hidden until there is one) before the title and `nav_js` once, read through `home_foot.frame()`. The owner is left out (his pill already carries Back / Home / Forward). S1694 switched off or `home_frame` unreadable: the page exactly as before.

Install (phone): `publish S1701` — or after PUBLISH_ALL.bat on the PC:
`cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/S1701_KAL_BAR_BACK/install_S1701_KAL_BAR_BACK.sh`
Needs S1694. About a minute; restarts clinic-finance once. Undo: `bash /root/deploy/repo/deploy_kits/S1701_KAL_BAR_BACK/undo_s1701.sh`.

**Proof (offline, Python 3.9, the 28-Dec copy):** `walk_s1701.py` mounts the real `darpan_kal` on a Flask app whose after-hook is the parent's own `home_frame.after`, signed in as Dr Bhawna, Darpan and the owner in turn: 11/11 — a way back by the parent's walk's own rule, Back and Forward once inside Kal's green bar, the trail script once, Portal home kept; the owner his pill alone; S1694 off → as before. Control (the live file): 7 red — Dr Bhawna and Darpan with no way back, exactly the doctor's finding.

**check: logins** (the parent's; `noback:bhawna:/finance/darpan/kal` closes on the next 05:45 walk).
