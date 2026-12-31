# S1776_PRINT_TABLES — the printed bill's contents, from Marg's own table (Sanjeevni S830, 31-Dec-2026; D1786)

S1774's first evening: all seven bills printed 18:59–20:08 were seen (time, HP Laser 300, one page). What is sent to the printer cannot be read by this Windows account (error 5), but Marg lays the bill in a small table of its own a moment before the print (`C:\Users\Public\MARG\<n>\tsc_*.tmp` and its neighbours). `print_watch.py` 8252181e → TO copies those tables at the print into `D:\SendToClinic\_prints\`, tries again while Marg still holds one, and ends by itself when a newer copy of the file arrives (the watcher begins it again). `marg_watch.py` dba31769 → TO: its start line only.
The medical PC only, by Drive `ToMedical\_kit`; nothing on the server, nothing to publish. Off: `D:\SendToClinic\_off\PRINT_WATCH_OFF.txt`. Back: `print_watch_S1774.py.superseded`, `marg_watch_S1774.py.superseded`, `KIT_MANIFEST_S1776pre.txt.superseded`.
**Proof** `walk_print.py` 12/12 with a made-up print queue, control (S1774) 8/12.

check: none — mirrored to `D:\Downloads\margsync\medical_SendToClinic\_prints\` every ten minutes.
