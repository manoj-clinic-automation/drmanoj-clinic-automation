# S1346_WAITING_LINES_LAYOUT (the parent, S706, 15-Dec-2026)
His report 04:48 IST: the console's **Waiting on staff** section shows badly.
**Cause (read from the page's own code, cf47117a):** a line with action buttons (Remind now . Tomorrow . I've handled it . Give to ..)
laid the link and 3-4 buttons on the same row as its text, so the text column collapsed: measured offline in Chromium on the live page with
made-up lines -- 38 px wide at 390 (a flagged line 701 px tall), 70 px at 640, 124 px at 820; fine only on a wide screen.
**Fix:** such a line gets the class `hasacts`; its text takes the full row; the link and buttons wrap onto the row under it (38 px high).
Measured after: text 298 px at 390 (line 222 px), 548 px at 640, 728 px at 820, 1188 px at 1280. Lines without buttons unchanged.
File: /root/finance/owner_console.html cf47117a -> 8e498772. Display only; no restart (the page is read per request).
Proof offline: walk_s1346.py 6/6 (control on today's file 3/6); Chromium geometry before/after at 390/640/820/1280.

**The one line (VPS):**

    cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1346_WAITING_LINES_LAYOUT/install_S1346_WAITING_LINES_LAYOUT.sh
