# S1401_HOME_FRAME (the parent, S722, 16-Dec-2026) -- clean-up step 2, part 1 (plans section B)
**What.** Each new home had its own copy of the same things: five way-back bars, three feet, two hooks, four 'is there a bar already' tests. They are now
written once, in NEW `/root/portal/home_frame.py`: one table of who has a home (module, switch, language, Help page) and one of the bars. The finance app's
four home files call it through `home_foot.py`. A new home (Shivani, Alisha) = one row, one bar row, one page module with page() and api().
**Screens.** Nothing changes. A Help button has its place in the foot; it is drawn only for a home that has a Help page (none yet).
**Kept as they were:** the looks, the five tests, the skips, the file pages, the Vaapsi Desk line, the print rule, the switches `/root/finance/_off/S1321`,
`S1332`, `S1353`, `S1369_BAR`.
**Two differences only under a fault:** shavez_home.py broken -> he still gets the old tiles, and his pages keep their bar; his JSON says 503.
**F-2180** (the lab card filled only after a minute): measured 16-Dec 09:5x, NK's door answers in 0.06 s; no change needed here.
**Part 2** (the portal and the staff register) is its own kit.
**Proof:** walk_s1401.py 16/16 -- 3,640 answers equal (eight logins, 30 pages, five switches, the owner's previews; status, headers, bytes), eight controls seen,
no frame / a faulty frame / a faulty page. Rehearsal dry / red4 / install / again / undo / red5 / drift.

**The one line (VPS):**

    cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1401_HOME_FRAME/install_S1401_HOME_FRAME.sh
