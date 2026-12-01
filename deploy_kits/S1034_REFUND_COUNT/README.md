# S1034_REFUND_COUNT — kit S1034 · 01-Dec-2026 · the parent's session 584 · his YES 08:57 IST ("fix refund ... yes")

**What it does:** 30-Nov's day check said "Docterz has Rs 600 more than the register — not explained". The money matched to the rupee:
the register's boxes (Rs 14,300) equal Docterz's own payments. One consultation was refunded and cancelled in Docterz; the
staff wrote the boxes already without it AND wrote Rs 600 in "Cash wapas diye". A day with that line is read GROSS (S999), so the check
added the Rs 600 back on Docterz's side — a gap that was never real. Now, when the gross reading leaves Docterz more by exactly the
refund line, the refund line equals the desk's refunds, and the same day read NET balances to the paisa, the net reading is the day's
answer with one note: *The register's boxes were written after the refund … matched, nothing counted back* (Hindi on staff pages).
Anything else — the boxes written gross, a bigger gap, a gap the net reading does not close, the line differing from the desk, any
fault — the day check exactly as before. Nothing deleted, nothing answered; no table, no crontab line, no setting.

**File** (FROM → TO in `TO_PINS.md5`; `make_s1034.py` remakes it from the live bytes and must equal the kit's): `/root/finance/day_check.py`
ecb1dfdc (one appended block).

**Proof:** `walk_s1034.py` — the real finance modules on a copy of the database (counts only): 30-Nov as saved matched, boxes gross,
a net day, a bigger gap, an unbalanced net reading, the line ≠ the desk, a fault, every other day of 45 unchanged, the page renders;
the control on the live file RED at X01; `rehearse_s1034.sh` on a made-up root. The installer runs the walk again on the server.

**One line** (after his publish):
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1034kit && \cp -rp /root/deploy/repo/deploy_kits/S1034_REFUND_COUNT /tmp/s1034kit && bash /tmp/s1034kit/install_S1034_REFUND_COUNT.sh`
**Undo:** `bash /tmp/s1034kit/undo_s1034.sh` (refused if a later kit changed the file).
