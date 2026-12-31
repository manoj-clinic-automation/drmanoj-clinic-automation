# S1774_PRINT_WATCH — the medical PC sees the bills it prints (Sanjeevni S830, 31-Dec-2026; D1786) — first half

His word 18:17: the bills are printed from Marg on the connected printer; he wants the live sale first, and a watch on the bills second; the patient's details may come into the system.

**The medical PC only; nothing on the server, nothing to publish.** NEW `D:\SendToClinic\print_watch.py`, started by `marg_watch.py` (7e26a366 → TO) as a process of its own that ends with it. Three times a second it asks Windows which jobs stand in the printers' queues; of each: a line in `D:\SendToClinic\_prints\prints.jsonl` (time, printer, document, pages, size, seconds, the files Marg wrote around it) and, where Windows lets it, a copy of what was sent to the printer (`*.spl`, the newest 1,500). It only reads: it never holds, delays, cancels or changes a print.
**What it is for:** real bills show what can be read; then the second half — the lines to the server, his live-sale page, and the check of the printed bill against the day's report.
**Delivery** by Drive `ToMedical\_kit` (manifest line for print_watch.py first, then marg_watch.py). Off: `D:\SendToClinic\_off\PRINT_WATCH_OFF.txt`. Back: `marg_watch_S1761.py.superseded` as marg_watch.py in `_kit`.
**Proof** `walk_print.py` 9/9 with a made-up print queue (control 0/9); marg_watch's own selftest OK. The Windows calls themselves are first proven on the medical PC.

check: none — `_prints\alive.txt` and `prints.jsonl` are mirrored to `D:\Downloads\margsync\medical_SendToClinic\_prints\` every ten minutes.
