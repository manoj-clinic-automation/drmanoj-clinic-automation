# S1402_HOME_FRAME_2 (the parent, S722, 16-Dec-2026) -- clean-up step 3 (plans section B, part 2)
**What.** Who has a home of their own was written four times in portal.py (four re-bindings of `home`, each wrapping the one before), and the bars once more
there and twice in staff_register.py. The portal and the staff register now ask `/root/portal/home_frame.py`, as the finance app has since S1401: one table.
Also: the three layers of the portal home's `_home_blocks` (S586, S1110, S1116) are one.
**Screens.** Nothing changes.
**Files:** portal.py e9c87ca0 -> 3c08a9a3 (7,541 -> 7,396 lines) . staff_register.py 68b7cba1 -> ea6f7907 (7,965 -> 7,887) . home_frame.py a93ced69 -> 83992b2a.
**Proof:** walk_s1402.py 14/14 -- 1,100 portal, 770 register and 3,640 finance answers equal (status, headers, bytes), six controls seen, both apps without the
frame, every other function of the two files word for word. Rehearsal dry / red4 / install / again / undo / red5 / drift.
**After this** a new home is: one row in HOMES, its bar rows, one page module in /root/finance.

**The one line (VPS):**

    cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1402_HOME_FRAME_2/install_S1402_HOME_FRAME_2.sh
