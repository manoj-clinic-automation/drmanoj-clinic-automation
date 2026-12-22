# S1533_RECEPTION_PHONE_SIGNIN -- the reception phone follows the punches; PIN or password (the parent, S754, 22-Dec-2026)

His 'Build' (06:27) on mock-up v5 `https://claude.ai/artifact/JgCTFnDxZdJGbSqixKcVAB` and the punch rule. Step 1 of four (2: calls outside MyOperator, recordings, the daily report . 3: loud alerts, phone health . 4: work passed on in an absence).

| file | was | what |
|---|---|---|
| `/root/portal/phone_desk.py` | -- | NEW: who has the phone, the phone's pages, his page `/portal/phone/owner`, `holder_at()`; store `/root/portal/phone_desk.db` |
| `/root/portal/portal.py` | f3fbaff2 | mounts it; his tile 'Reception phone' (manoj alone); the ring pop-up of that phone stays 'reception' |
| `/root/portal/home_frame.py` | 71aba267 | the name strip with Lock, on pages asked for by that phone alone |
| `/root/portal/calls_console.py` | 68a777e2 | a call answered on the reception phone goes under who had it at that minute (from the day the phone is set up; before that as it was) |
| `/root/finance/reception_home.py` | 638a7fc1 | Shivani's home: 'Jaane se pehle punch karein' from 15:45 until she punches out |
| `/root/state_backup/clinic_state_backup.py` | 813b4f22 | carries phone_desk.db |

- Order of right: Alisha, Shivani, Shavez, Ranjit. Worked out from the punches and the sign-ins each time, never stored; the whole rule is at the top of phone_desk.py.
- The phone is known by a cookie set once with a six digit code (10 minutes, one use, five tries). No cookie: every page as before.
- Asked for a PIN or password only after Lock, 20 minutes without use, or to take the phone over. Five wrong pause that name (signin_guard).
- Pages without the common frame (the scanner, the staff ledger) carry no strip; the phone's sign-in there ends 40 minutes after it was last renewed.
- A surgery-page call (finance/surgery_cases.py) still rings the person's own mobile. The 16:00 notice to Shivani when Alisha is on leave comes with step 3.
- Switch: `touch /root/finance/_off/S1533` = the phone is an ordinary browser. Undo: the installer with `--undo` (the store stays).

Proof: walk_s1533.py on a made-up root; its control (the old files) red; mutants red; screens drawn at 360 and 390 px; rehearsal of the installer. Results: the close of S754.
