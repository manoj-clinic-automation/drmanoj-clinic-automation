# S1600_XRAY_SLIP_NO_ID — an X-ray / procedure slip for a patient with no clinic ID (the parent, S767, 24-Dec-2026)

His word 17:45 IST (a photo of Shavez's slip desk): a walk-in patient came for an X-ray only and is not registered in Docterz; typing the name
in the X-ray / Proc box asks for a patient from the list, and the name is not there. His 'Yes' 17:48 to the fix.

| file | from | to |
|---|---|---|
| /root/finance/parchi_desk.py | 3a53612c (S1465) | see TO_PINS.md5 |

* The **X-ray / Proc parchi** box gets the OPD box's tick **ID nahi hai — naam likhein** (English on his desk: *No clinic ID — write the
  name*). Ticked, a **Naam** box takes the clinic-ID box's place (the row keeps its height); Enter or *Save X-ray / Proc* saves the slip with the
  name and no clinic ID. Tapping a patient chip turns the tick off; after a save the tick clears. A tick with no name is not sent
  ("ID nahi hai — mareez ka naam likhein").
* The server is unchanged: /finance/slips/desk/api/save already takes `noid` + `no_id_name` for every slip (the OPD box has used it since
  S1465); the evening check and the day check (S1074's no-ID join) already read such slips, so the money is counted as kept outside Docterz.
* No table, no data. Undo puts the file back.
* Proof in the build: walk_s1600 18/18 (made-up patients over a copy of today's finance.db shapes), control 11/18 red on the live file;
  the browser walk (look_s1600.py, Chrome, the made-up desk from srv_s1600.py) 60/60 at 1366, 1920, 1280 and 390 px and on his English desk —
  the tick inside the box, the Naam box in the ID box's place with nothing below moving, the save's body (noid, name, no ID), Enter saves,
  the chip turns the tick off, no script error; a sub-agent's look at the screenshots; the rehearsal on a made-up root.
