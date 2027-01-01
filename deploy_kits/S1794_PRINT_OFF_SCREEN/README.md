# S1794_PRINT_OFF_SCREEN — Marg's window copied off the screen at the print (Sanjeevni S830, 01-Jan-2027; D1793)

The one bill printed after S1788 (19:31, job 185) gave no picture: `notes.jsonl` "OSError PrintWindow", twice. Most likely Marg runs with more rights than the watch, and Windows then refuses. `print_watch.py` 1ffbb7f6 -> 56412ec1 copies the same place off the screen instead, only while the window in front is Marg's own (it, or one of its boxes); otherwise no picture and one line in the notes. Marg's server log is not kept any more (no bill in it).
The medical PC only, by Drive `ToMedical\_kit`, on the owner's yes. Off: `D:\SendToClinic\_off\PRINT_WATCH_OFF.txt`.
**Proof** `walk_print.py` 17/17, control (S1788) 16/17. The picture itself can only be proven on the PC.
