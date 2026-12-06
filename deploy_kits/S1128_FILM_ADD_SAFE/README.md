# S1128_FILM_ADD_SAFE — Enter no longer saves a correction; staff told when a new box has gone in (the parent, S626, 06-Dec-2026)

His words 12:37–12:50 IST: his "Saved it" went to Save correction (Enter / the first button) and was refused "no count on that
day"; "build both" — the Enter fix, and the staff morning-count hint (mock-up passed in chat before install).

## What changes
- **X-rays › Film & stock** (his login): the Correct-a-morning-count form ignores Enter; a button must be tapped. "There is no count on
  that day to correct" now ends "— for a morning nobody counted, type its figures and tap Add as a missing morning".
- **Morning count page** (staff in Hinglish, his in English): when the films on the slips since the last count ran past the films
  left (S1123's estimate takes a box as fitted) and today has no count yet, that size's card carries one amber line — "Parchi ke
  hisaab se naya box lag chuka hai (17 bachi thi, 27 film parchi par). Lagbhag 140 film bachi honi chahiye — machine par jo dikhe
  wahi likhiye." — and the "Haan, naya box lagaya gaya" tick is set already. Staff still type what the machine shows and may clear
  the tick. Nothing is written by itself.
- /finance/slips/film/subah and /finance/slips/film/log now serve the wrapped views (init maps them), so S1123's log wrappers
  reach the film log's own address too.

- **Wasted films** (his): a new reason, "first film of a new box", first in the list (the printer uses the first film of every box).

## File (the parent's)
/root/finance/xray_film.py df7eb5d9 (S1123 TO) → one block appended. clinic-finance restarted. No table, no setting, no cron.

## Proof
walk_s1128 13/13 on the 06-Dec copy at Sun 06-Dec 09:00 (8×10: one line, 17 / 27 / about 140, tick set; 11×14 untouched; the rest of
the staff page byte-equal; his page in English; Enter guard on his tab, not on staff's; the 'no count' words; gone once today's count
is saved; a refusal page (boxlow) left as S980 draws it). Cold review MUST (the tick set again after a refusal) and three SHOULDs fixed. Control 6/13 red on the live code. Mutant (no pre-tick) killed. Rehearsal on a made-up root.

## Install
His publish, then: cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1128kit && \cp -rp /root/deploy/repo/deploy_kits/S1128_FILM_ADD_SAFE /tmp/s1128kit && bash /tmp/s1128kit/install_S1128_FILM_ADD_SAFE.sh
Undo: bash /root/deploy/repo/deploy_kits/S1128_FILM_ADD_SAFE/install_S1128_FILM_ADD_SAFE.sh --undo
