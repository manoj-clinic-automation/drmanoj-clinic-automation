# S1556_LAB_PHONE_REC_COPY (NK Pathology, session 756, 22-Dec-2026; his 22:01 "Call recording, transcript and summary and nightly copy do now")

* The lab mobile's own calls: Samsung's recordings come in by a macro of its own, are written out and read, and stand on `/finance/lab/messages/calls` (him; Dr Bhawna when he says so). A complaint is told to him at once.
  Only calls from the moment the macro is downloaded. His own and Dr Bhawna's calls, and any name he adds, are never asked for. The sound is kept 90 days.
* The lab mobile's MacroDroid set-up is copied every night, keys out; a change is told to him.
* Two macros, `NK calls` and `NK setup copy`, from one six-digit code; `NK WhatsApp` and its key stay.

New: `lab_phone.py`. Changed: `lab_msg.py` (a place for more cards, one code check for both set-ups), `lab_door.py` (one MOUNTS line), `finance_app.py` (seven PUBLIC_PATHS; the parent's file, told on the board). One crontab line
(`# S1556_LAB_PHONE`). The parent's `phone_rec.py` and `phone_copy.py` are loaded as private copies with the lab's own stores (`/root/labdata/phone/`) and are NOT changed; the reception mobile is not touched.
What is written out is mirrored into lab.db (`lab_rec`, `lab_phone_copy`), so it is in the lab's encrypted nightly.
Install: `publish S1556`. Undo: `bash undo_s1556.sh`. Every name, number and sound here is made up.
