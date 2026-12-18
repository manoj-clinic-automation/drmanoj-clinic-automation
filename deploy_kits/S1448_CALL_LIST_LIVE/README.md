# S1448_CALL_LIST_LIVE (the parent, S733, 18-Dec-2026)

The whole call list on the owner's Call Console and on the staff call page, as he approved it (his FINAL, 18-Dec 08:16 IST). Needs S1447.

- `call_list_page.py` (new, /root/portal): his folded sections with live counts, every patient with his calls, the AI's word, Play and the transcript; Needs you (Keep calling / Close),
  Closed by a call (Put back). The staff call page in Hindi: the missed calls on top, 'X is calling', 'was the talk clear', the day's twenty, the how-are-you calls with the words to say.
- `call_rules.py`: go_live() puts the new list in the old one's place. A fault, or the file `/root/portal/_off/S1448_CALL_LIST`, gives the old screens back by itself.
- `call_facts.py`: a calendar in the question, so the day a patient names is read right; the rows read before are read again.
- `calls_console.py`, `calls_staff.py`: the hooks. The staff homes are not touched; their figures read against the day's twenty.

Proof at the install: the old list beside the new one on the live data; the screens go on only when every patient who differs has his reason. Undo: `--undo`.
