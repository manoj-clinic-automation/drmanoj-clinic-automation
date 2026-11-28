# S981_FILM_DAILY_TABLE — the daily film table on the film log

*The parent, S545, 28-Nov-2026. His ask 19:28: "for consumption it should be a daily table format, showing opening, day's consumption, expected and actual films the next morning". His fact: "a box can only be loaded when the film count goes to 0".*

**What he sees.** On the film log, for each size (8×10, 11×14), a table, newest morning first:

| Morning | Opening (films left) | Films billed | Expected next morning | Actual next morning | Films used (machine) | Difference (used − billed) |
|---|---|---|---|---|---|---|

- **Expected next morning** = opening − films on the X-ray slips; + 150 only when the billed films run past the old box (a new box goes in only at 0). Below 0 with no box it says "billed more than the films left".
- **Actual next morning** = the next count; a new box found at that count is marked "new box (the old one at 0)".
- **Films used** = the machine's own figure, the same number as the log below (with a new box: all the old box's films left + those used from the new one).
- **Difference** = films used − films billed — the log's own gap, with the log's own sign: **plus (red) = more films used than billed**.
- A row sits in the month of the day its span ends, exactly as on the log. A stretch of uncounted mornings is one row ("→ 27-Nov · 16 mornings not counted" — working mornings, Sundays out; a late count is counted); his page adds the "check" word when a box went in across it.
- The newest count's row shows the films billed so far and tomorrow's expected figure, waiting for the next count.
- Staff see the same table in Hindi; a held-back (late, pending) row shows them only the two counts and the pending words — no billed, expected, used or difference, so the gap cannot be worked out. On his page the old "naya box (machine se pata chala)" words are now English.

**File.** `/root/finance/xray_film.py` a5690a40 (S980) → 8f2f9080. Display only: nothing written, every figure read as the rest of the page reads it.

**Install** (one server line, any hour):
```
cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s981kit && \cp -rp /root/deploy/repo/deploy_kits/S981_FILM_DAILY_TABLE /tmp/s981kit && bash /tmp/s981kit/install_S981_FILM_DAILY_TABLE.sh
```
**Undo:** `bash /tmp/s981kit/install_S981_FILM_DAILY_TABLE.sh --undo`

**Proof.** walk_s981 (made-up counts and slip films, through the real route) 15/15 on the TO, red on the FROM (the control): a plain day (+2), a new box after the old reached 0 (billed 25, used 100: +75), an uncounted stretch, the open row, every table difference and used equal to the log's own gap and used with the same sign, a span placed by its end month, over-billing with no box, a held-back row on the staff page; six mutants red (sign flipped, month by first morning, held-back shown, used recomputed, held row drawn as a normal row, Sundays counted); the S980 walk 15/15 on the new file; the live shape on the 28-Nov copy: every film page 200, only the two log pages differ, the four tables drawn, each table row equal to the log's gap and used; rehearsal on a made-up root. Cold review: its MUST (the sign opposite to the log's gap) and its SHOULDs (expected misleading on a box, negative expected, used recomputed, month by first morning, staff leak of a held-back gap) all fixed and walked; the second look's MUST (billed still shown on a held-back row) and SHOULDs (the held row built by a string replace; Sundays and late counts in the not-counted words) fixed and walked.
