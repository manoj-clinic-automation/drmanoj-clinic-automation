# S1261_RECEPTION_PHONE_LOCAL_DOOR — the reception phone's WhatsApp queue for the Scan App's renewals run (Sanjeevni session 685, 13-Dec-2026)

His word 12:48 ("k4 first"). The Scan App's ask (board `messages/scanapp_S678_sanj`; his FINAL 19:43 on 12-Dec): the scooty and bike
insurance reminders go by WhatsApp from the reception phone to Namit (Variety Stationers), 1 month and 7 days before expiry, no tap
from anyone. The S1233 door takes his browser login only; the renewals run is a server job — so a server-only door.

- NEW `/root/finance/reception_phone_queue.py` (stdlib only; imported by path): `queue(kind, vendor, to, text, caller)` and
  `status(id, caller)`. Kind `renewal`, caller `renewals_one` (setting rows `supplier_msg.local_kinds` / `.local_callers`).
  08:00–21:00 IST only; the same supplier + text twice in a day = the first row; the number is never answered back or audited;
  switch `supplier_msg.ext_on` (the same as the browser door).
- Nothing else changed: supplier_msg.py, the phone's /next and /done, staff screens (they count payment kinds only).
Walk 13 cases; without the file 13 red; mutants m1 W8 · m2 W2 · m3 W3 · m4 W4 · m5 W5 · m6 W12 · m7 W9 (each its own case only).
Undo: `bash /root/deploy/repo/deploy_kits/S1261_RECEPTION_PHONE_LOCAL_DOOR/undo_s1261.sh` (the file moved aside, the two rows removed).
