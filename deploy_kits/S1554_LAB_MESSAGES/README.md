# S1554_LAB_MESSAGES (NK Pathology, session 756, 22-Dec-2026; the six screens of artifact PT7bPbn6YUaeTqMUSmjboY, his "build" of 20:32)

The lab mobile sends WhatsApp messages by itself, on a road of its own: not the reception mobile's key, queue or macro.
* Reception's Samples form asks for the patient's mobile, or the clinic ID of a patient of the clinic; or "not given". No Save without one. A centre's patient is not asked.
* Sample received: when reception or Labmate has the patient, whichever is first. Report ready: when the lab taps "given" or reception taps "received", with one line and one package by the test done.
* A printed report nobody has tapped for 30 minutes: reception is asked, one button for all.
* His own patients: the short result to his WhatsApp, 20 minutes after printing.
* His page (Dr Bhawna reads it): sent, waiting, the mobile, switches, who took the mobile; Monday's line; the code that sets the mobile up.
* Each message is handed to the mobile once. One it never confirmed is shown to reception, who sends it again or not.

New: `lab_msg.py`, `lab_msg_watch.py`, `lab_msg_macro.json` (from `PC_KITS/macrodroid/receptionmobile/macros.template.mdr` by `make_macro.py`). Changed: `lab_door.py` (one MOUNTS line),
`lab_staff_push.py` (one more list), `finance_app.py` (three PUBLIC_PATHS; the parent's file, told on the board). Three tables in lab.db, in the encrypted nightly like the rest of it.
**Off at install** (`lab.msg.on`): nothing changes for anyone until he turns it on at `/finance/lab/messages`.
Install: `publish S1554`. Undo: `bash undo_s1554.sh`. Every name and number here is made up.
