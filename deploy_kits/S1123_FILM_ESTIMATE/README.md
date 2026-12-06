# S1123_FILM_ESTIMATE — films left worked out between counts; his "Add as a missing morning" (the parent, S626, 06-Dec-2026)

His words 11:41–11:48 IST: an 8×10 box was fitted on Saturday; nobody counted Saturday morning; "how to update now, and the new
box … the system needs to flag, suggest a new box and update stock accordingly".

## What he sees
- **X-rays › Today**, each film card: when films were billed (or written off as wasted) since the last morning count, the big number
  is the figure *worked out* to now — "about 140 films left now" — with the days left, the spare boxes and the level bar from it,
  and one line "Worked out from the count of Fri 04-Dec (17 left) and 27 films on the slips since." When the slips ran past the
  films left, "**A new box has likely gone in** — the next morning count confirms it" and the spare boxes go down by one. When the
  worked-out figure says an order is due and the count does not yet, "An order may be due". Nothing is written: the next morning
  count is the record again.
- **X-rays › Film & stock › Correct a morning count** (his login only): a new button **Add as a missing morning** — his figures for
  a past day nobody counted. A day that has a count is refused ("use Save correction"); a voided morning, today, a day before the counts
  began and an impossible date are refused; a figure below the next morning's count needs a note. A higher figure than the count before needs the new-box tick or a note, as for a correction. Append-only, audited; it
  reads "added (a missing morning)" in Morning counts saved.
- Staff pages unchanged.

## Files (the parent's)
| file | FROM | change |
|---|---|---|
| /root/finance/xray_film.py | d79252bc (S1111 TO) | one block appended: s1123_estimate, /owner/countadd, _msg, log_page (the button) |
| /root/finance/xray_place.py | b28af268 (S1121 TO) | one block appended: _size_card worked out between counts |
No crontab, no setting, no table (an added morning is ordinary xf_save / xf_count rows, kind 'add'). clinic-finance restarted.

## Proof
walk_s1123 19/19 on the 06-Dec database copy: Sun 06-Dec — 8×10 about 140 (17 − 27 → a new box), 11×14 about 109, the rest of the
page byte-equal; staff refused; today refused; Sat 05-Dec added (8 / 109) once, a second add refused; Fri→Sat gap 0; Mon 07-Dec —
Shavez's count 140 with the tick: the card is the count again, the box load on Monday, spare 0, Sat→Mon used 18 = billed 18.
Also refused: an impossible date (31-Nov), a day before the counts began, a figure below the next count (it would read as a box fitted -- a note lets it through), a voided morning (Un-void named). Raised order.days: the chip reads 'Order may be due', the bar red, the amber line. Control 6/19 red on the live code. Mutants (no box taken as fitted; no real-date check) killed. Cold review: its MUST (31-Nov saved and broke the pages) and four SHOULDs fixed. Rehearsal on a made-up root (dry, install, again, undo,
install, undo, red at 5, kill at 4, a traceback in the log, no S1111 mount line, a drifted FROM).

## Install
His publish (`D:\dr-manoj-git\drmanoj-clinic-automation\PUBLISH_ALL.bat`), then on the server:
cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1123kit && \cp -rp /root/deploy/repo/deploy_kits/S1123_FILM_ESTIMATE /tmp/s1123kit && bash /tmp/s1123kit/install_S1123_FILM_ESTIMATE.sh
Undo: bash /root/deploy/repo/deploy_kits/S1123_FILM_ESTIMATE/install_S1123_FILM_ESTIMATE.sh --undo
