# S1548_DAY_NAMES -- the names of the day's new patients, each time the consultation report is exported (the parent, S755, 22-Dec-2026)

His 15:55 and 'Proceed' 15:58. Reception exports the Docterz consultation report whenever names are wanted, any number of times a day.

| file | was | what |
|---|---|---|
| `/root/finance/new_names.py` | -- | NEW: reads the stored report; new IDs on the patient list (name, mobile), names on the new patients' slips; starts the console's builder |
| `/root/finance/docterz_pickup.py` | cf42181e | starts it for every consultation report taken (either road), beside S960 |
| `/root/wa/portal_console.py` | ffacf618 | (built on the server by make_s1548.py) the build tops its patient list up with the last 7 days' patients whose number the sheet does not hold yet |
| `/root/finance/reception_home.py` | 229005dc | an afternoon report is not the evening's (rule of S1096: from 17:00, or no slip written after it) |
| `/root/finance/cover.py` | 51ce68b4 | the same rule, asked of reception_home |
| `/root/finance/aaj_kaam.py` | 93a80b6c | 'dono report aa gayi' by the same rule |
| `/root/finance/aaj_duties.json` | ea37ee2a | reception.night_exports and reception.docterz_consultation by the same rule |

- A number shared with a patient the console already knows keeps the name it shows today; the clinic ID carries the new name everywhere else.
- A patient who is not in the report (registered, no consultation entry) gets no name from it.
- Off: `touch /root/finance/_off/S1548` (names only). Undo: the installer with `--undo`.

Proof: walk_s1548.py 29 checks on a copy with made-up patients, its control (the old files) red, 15 mutants red; the builder's own 54 checks; walk_s1546 57/57 on the new files; the installer rehearsed.
