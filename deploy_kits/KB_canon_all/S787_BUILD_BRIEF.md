# S787 — BUILD BRIEF for Dr Manoj (26-Dec-2026, morning)

**What changed for you**
- **The lab's "busy, press again" is fixed.** The lab's reader used to lock the lab database for about 43 seconds (up to 95) each time a Labmate copy came from the lab PC, about 27 times a day. Now it prepares the copy first and locks for about 4 seconds. Staff taps wait up to 20 seconds, so they no longer run into it.
- **A money save can no longer be written twice.** Petty cash, physio money, the day's money and the slip desk now carry a once-only key. A double press, a "resend form?", or a network blip writes one entry. If a save broke half-way, it is not repeated: staff are told to check the page.
- **The Doctor card watches more:** how long the lab database stays locked, centre samples "on the way" for more than 2 days, and saves sent twice. The lab PC is no longer flagged in the morning before it is switched on.
- **The nightly backup now carries the lab's own program files** (code only, never patient data).
- **S785's three plans** (the Fable session) are now in the records. Its close had not been made.

**What waits on you**
- Nothing now. Publish this close: double-click `D:\dr-manoj-git\drmanoj-clinic-automation\PUBLISH_ALL.bat` (records only; nothing follows it).
- Next Clinic session (788): a new chat on **OPUS**, type `start`.

**What to know**
- The Doctor card keeps one S2 about the lab lock for today, from this morning's two slow reads (09:17). It clears by itself tomorrow.
- One S3: `push_patient_mirror.py` ended with an error at 08:00. Its cause is read on the server next session.
