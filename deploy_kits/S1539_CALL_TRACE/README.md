# S1539_CALL_TRACE -- what the server wrote down about three call-backs of 21-Dec (the parent, S754, 22-Dec-2026)

His 09:12: Shivani says she called three waiting callers from the call console on the reception mobile and spoke to them; they still wait. "The log has to be somewhere ... first confirm."
Known before it (the Callback Tracker's sheet, Call_Durations): no outgoing call of any portal button after 11:47 on 21-Dec; the three callers rang at 12:38, 13:01 and 15:51.

- `trace_s1539.py`, read only: the web server's log (each press of Call), call-api's journal, call_rules.db `calling`, MyOperator's raw events, the reception phone's recorder list, the two services' faults, why the 8:34 call was not read by the AI.
  Numbers cut to four digits; no name, no transcript.
- `keep_s1539.py`: phone_rec.db kv `start` = 21-Dec (so yesterday's calls dialled outside MyOperator come in), kv `md_note` = the trace's lines, which `/portal/phone/rec/day` carries to the owner's login alone.
- No program changed, nothing restarted. `--undo` puts the start back and empties the lines.
- Proof: walk_s1539.py on made-up logs.
