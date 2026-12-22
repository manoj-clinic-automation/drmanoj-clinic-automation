# S1540_CALL_PRESS_LOG -- every press of a Call button is written down (the parent, S754, 22-Dec-2026)

His 09:12: three callers of 21-Dec still wait, Shivani says she called them from the console; "the log has to be somewhere, find the gap, close it".
What S1539 showed: the portal asked MyOperator for 16 calls that day, none to those three; the phone's own recorder agrees from 14:57 on. But a press that did not connect was kept without its number
(3 that day, 46 in 30 days), a press the portal REFUSED left no trace, and a talk dialled from the phone itself was unknown to the list.

| file | was | what |
|---|---|---|
| `/root/portal/call_press.py` | new | the log: table `press` in call_rules.db (already in the nightly state backup) |
| `/root/wa/call_api.py` | 930b42c4 | the one door to MyOperator writes down every call of every button (console, staff page, Inbox, surgery, Tracker). Made on the server from its own copy (`make_call_api.py`): the file holds a number |
| `/root/portal/calls_console.py` | 38b0c276 | who pressed; the refusals; an unconnected call shows its number and agent; a waiting caller's row says what became of the presses, or that nobody pressed |
| `/root/portal/calls_staff.py` | 83bb2a7a | the 'old list' refusal is written down |
| `/root/portal/calls_fresh.py` | 6e3bb23e | lays over: the numbers of unconnected calls; a call back counts at once, before its recording is filed; a talk (8 s or more, words in it) on the reception phone outside MyOperator answers a missed call of the 4 days before |
| `/root/portal/phone_rec.py` | 103f8d60 | the AI reading: call_verdict's `requests` is loaded (it was None: every reading failed) |

- 'No Call button has been pressed for this number since then' is said only for calls missed after the log began.
- `after_s1540.py`, once: the log begun, the past given back where the call list's own mark fits to the second, the failed readings tried again, the web server's presses since 21-Dec kept for his login.
- Proof: walk_s1540.py green, control red, mutants red but one (the time test stands twice); S1394's walk as before the kit; the installer rehearsed.
- Undo: the five files back, call_press.py taken away; the table stays.
