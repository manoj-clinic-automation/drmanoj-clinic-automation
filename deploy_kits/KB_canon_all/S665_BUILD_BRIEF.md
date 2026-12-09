# S665 — BUILD BRIEF (the owner's paper) — the NK Pathology chat, 09-Dec-2026

**What you asked:** complete the lab database; find out why the lab PC went off and set it up properly; a WhatsApp message for Ranjit; set up the lab PC agent.

**Now live:**
- **The lab database is complete.** From every Labmate copy it now keeps every test result with its unit and normal range (312,176 result lines); when each report was first printed, last reprinted, reported and promised (17,392 bills); Labmate's activity log (11,604 entries from 28-Jul-2026 — kept for good on our server even if a line is later removed inside Labmate, and in the nightly backup); and who took each receipt.
- **The lab PC can no longer be switched off by accident.** It went off at 08:15 because Windows' "fast startup" made Shut down a deep sleep — and on 6 of the last 10 nights the power was cut after that, a risk to Labmate's data. Now Shut down is a real shutdown, and the power button does nothing while Windows is running (staff shut down from the Start menu).
- **A fresh Labmate copy reaches the server every 15 minutes** from 07:30 to 21:30 (every 3 hours otherwise; nothing is sent when nothing changed). The empty Captdata file is no longer copied; the false Chrome warning is gone; Google Drive is restarted if it closes. The server keeps every copy for 2 days, then the last copy of each day for 30 days.

**Seen:** almost every receipt and entry is made under one shared Labmate login (AAR), so the log cannot yet say which person did what. The lab monitor has a vertical line fault (hardware — it usually gets worse).

**Waiting on you:** say whether the booking-slip number goes in Labmate's **"Req. No"** box, and have the staff type it there. Decide whether each staff member gets their own Labmate login.

**What comes next (session 666, Opus):** confirm the slip number arrives, then build the journey apps from mock-up v5 — reception first.

**Publish:** `D:\dr-manoj-git\drmanoj-clinic-automation\PUBLISH_ALL.bat` (records only; nothing follows it).
