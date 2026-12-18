# S1447_CALL_RULES (the parent, S733, 18-Dec-2026)

The whole follow-up call list, from the server, and the owner's rules for a finished call (his FINAL, 18-Dec 08:16 IST). Laid BESIDE the old list: no screen changes.

- `call_rules.py` (new, /root/portal): the list from every Docterz follow-up log the server holds (60 days, nobody cut at 120), and where each patient stands after his last call:
  on the list, resting till a day, asked to the caller, Needs you, closed, came. Shavez's day = 12 newest + 8 oldest, Alisha's = 20 newest, fixed for the day.
- `call_facts.py` (new, /root/wa/recordings-archive): after the judge has written its verdict, one short extra question on the same transcript: what he said next and the day he named.
  Its own store (`/root/wa/call_facts.db`, 600). The judge's prompt, words and Sheet are untouched. Off switch: `/root/finance/_off/S1447_FACTS`.
- `calls_console.py`: one guarded block mounts one door, his login only, counts only: `/portal/console/api/newlist` -- every patient on one list and not on the other, with the reason.
- The screens follow in S1448, after the comparison has been read live.

Undo: `install_S1447_CALL_RULES.sh --undo` (the two new files are kept as `.undone_S1447`; the two stores stay).
