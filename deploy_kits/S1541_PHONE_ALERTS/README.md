# S1541_PHONE_ALERTS -- the reception phone: each call's number, loud alerts, what he is told (the parent, S754, 22-Dec-2026)

His 09:36 (match saved names with numbers) and his Yes of 09:38.

| file | was | what |
|---|---|---|
| `/root/portal/phone_alert.py` | new | numbers, alerts, notices; its own header says each rule |
| `/root/portal/phone_rec.py` | 3d1c31a5 | the macro 'Clinic phone' (one macro, two triggers: every two minutes, and as a call ends), the door `/portal/phone/md/alert`, a test on the set-up page, the switches on his page |

- A saved name's number: the phone's own word (`{call_number}|{call_name}` as the call ends); else the Docterz patients and the suppliers, only a name of ONE number. The phone's contact book is on no server.
- MyOperator's second line rang the phone unsaved and was read as an outside call twice on 21-Dec: learned by two endings within 6 s, left alone from then on.
- Loud alerts: a caller waiting 10 minutes whom nobody tried (again after 30) . a supplier WhatsApp unsent 10 minutes (again after 60) . a line he types ("Urgent job" of the mock-up: no list on the server marks a reception job urgent). 9:00 to 20:30; never during a call (the macro's own condition).
- Told: the recorder looks off . nobody has the phone 15 minutes (9:15 to 19:30; silent when the attendance machine is) . Shivani at 16:00 when Alisha has not come.
- The shapes of the macro's new parts are from public exports and an open-source builder of 2020; the phone alone proves them: the set-up page's ticks. When the call trigger fails, names fall back to the lists.
- Proof: walk_s1541.py green, control red, mutants red; both screens driven in a browser; installer rehearsed.
