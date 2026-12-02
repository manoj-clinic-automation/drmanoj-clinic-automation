# S1062_CARD_DUE_DATES — kit S1062 · 02-Dec-2026 · the parent's session 598 · his ask 09:22 IST ("expected date for each credit card statement, it should be there on packs page to avoid confusions")

**What it does:** every card row on /finance/packs now says when that card's statement is dated and by when it usually reaches
the page — LEARNED from the card's own statements on the shelf, never typed: ICICI Coral dated the 2nd, here by the 4th · ICICI
Amazon Pay dated the 12th, here by the 15th · HDFC Business Regalia dated the 15th, here by the 17th. A month whose statement has not
come says the expected dates and, once past them, how many days late (on 02-Dec: HDFC's November statement, dated 15-Nov, 15 days
late — it never reached Drive). A month not yet due says "not due yet" with its dates. Fewer than 3 statements on the shelf → no
words (nothing guessed). Statuses exactly as S866 decides; only the words grow. Any fault → S866's words unchanged. Nothing stored:
no table, no crontab line, no setting.

**File** (FROM → TO in `TO_PINS.md5`; `make_s1062.py` remakes it from the live bytes and must equal the kit's): `/root/finance/packs.py`
7f2a1172 (one appended block, wrapping `_s866_card_why`).

**Proof:** `walk_s1062.py` — the real packs.py, new beside old, on a copy of the database (counts and card words only; the scene held
still — no card statement after 30-Nov, HDFC's November one not come): the three cards' learned days and lags, HDFC 15 days late,
Coral December not due / 1 day late, a 2-statement card unchanged, a 30th-dated card said as "3 days later", February's short month,
a fault inside unchanged, every row of Oct + Nov with the same keys, statuses and titles (non-card words byte-equal); the control on
the live file RED at W01; `rehearse_s1062.sh` on a made-up root. The installer runs the walk again on the server.

**One line** (after his publish):
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1062kit && \cp -rp /root/deploy/repo/deploy_kits/S1062_CARD_DUE_DATES /tmp/s1062kit && bash /tmp/s1062kit/install_S1062_CARD_DUE_DATES.sh`
**Undo:** `bash /tmp/s1062kit/undo_s1062.sh` (refused if a later kit changed the file).
