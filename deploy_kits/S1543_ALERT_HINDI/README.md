# S1543_ALERT_HINDI -- the reception phone's loud alerts in Hindi script (the parent, S754, 22-Dec-2026)

His 10:52: the accent of the loud alert is not right for here. The phone had US English and Vietnamese voices alone; he has given it Google's Hindi voice.

| file | was | what |
|---|---|---|
| `/root/portal/phone_alert.py` | 7b395ae3 | every line in Roman letters and in Hindi script; switch `al_hi`, off until he turns it on; a change of the switch is followed by a spoken test |
| `/root/portal/phone_rec.py` | 31cbeea2 | the switch "Hindi voice" on his page |

- Off by default: an English voice may be silent on Hindi script, and an alert would be lost.
- `unrecorded()`: a MyOperator call that ended before the oldest recording the phone has ever listed is not judged (21-Dec showed 24 false ones).
- `md_note` of S1541 is cleared.
- Proof: walk_s1543.py green, control red, mutants red; his page driven in a browser; installer rehearsed.
