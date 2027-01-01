# S1787_PRINT_WHOLE — looking for the whole printed bill: its number, its discount (Sanjeevni S830, 01-Jan-2027; D1793, his word 14:14)

S1776's tables (`tsc_*.tmp`) hold the bill's lines only. `print_watch.py` 6b36b906 → 705dba66 copies every small file Marg writes in its own two user folders around a print, keeps the bill's printed layout (`mg_a4_p.frx` / `.frt`) once, and for the first 12 prints names whatever else changed on the disk and the words on Marg's own windows (`_prints\wide.jsonl`). `alive.txt` says which Windows account it runs in. Marg's data folder is never opened (names and sizes only).
The medical PC only, by Drive `ToMedical\_kit`; nothing on the server, nothing to publish. `marg_watch.py` here is S1776's, unchanged (the walk needs it). Off: `D:\SendToClinic\_off\PRINT_WATCH_OFF.txt`. Back: `print_watch_S1776.py.superseded`, `KIT_MANIFEST_S1787pre.txt.superseded`.
**Proof** `walk_print.py` 15/15, control (S1776) 12/15.

check: none — mirrored to `D:\Downloads\margsync\medical_SendToClinic\_prints\` every ten minutes.
