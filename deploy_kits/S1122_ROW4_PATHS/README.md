# S1122_ROW4_PATHS — Sanjeevni session 628, 06-Dec-2026 (SJ-4: December row 4's paths, F-1989)

Purchase check, row 4 "With reception", read its December lines wrongly. Three files, one appended block each (A-D211):
- `finance/scan_register.py` 4b3647f8 -> TO: (a) a negative Marg entry is a purchase return, never a bill to scan — off row 4, row 6
  carries it; (b) a return slip pairs its Marg return when the item names differ only by spacing (R-0003 "VFER 500" = return 10
  "V FER 500" — Shivaaz once); (c) a one-digit bill-number difference with the paper's amount to the paisa is Amir's: row 2
  "bill no 103255 → 103225", his Marg sudhar card, proved when his export holds the paper's number (table s1122_number).
- `finance/amir_day.py` bb6ffb99 -> TO: his card's words for (c).
- `finance/porders_s454.py` 365eef9a -> TO: (d) the server's rescan ask withdrawn on a paper the Scan App kinds 'Estimate' (B-0402).

Install (one line, on the server):
    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1122kit && \cp -rp /root/deploy/repo/deploy_kits/S1122_ROW4_PATHS /tmp/s1122kit && bash /tmp/s1122kit/install_S1122_ROW4_PATHS.sh
Undo: `bash /root/deploy/repo/deploy_kits/S1122_ROW4_PATHS/undo_s1122.sh`
