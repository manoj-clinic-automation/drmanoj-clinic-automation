# S1704_LAB_MOBILE_SEND_BUTTON
NK Pathology, session 810, 29-Dec-2026. His 12:00: his patients' short results stopped after 25-Dec.

**Found (read live, his login + two read-only server lines 12:18, 12:20):** the server made and handed every message; the lab mobile
reported each one sent; none went. On the mobile (staff, 12:31): the test message sat typed in WhatsApp, not sent; no screen lock;
MacroDroid's UI Interaction on (12:36); a long press on WhatsApp's send arrow opens *Schedule message* (12:45) -- WhatsApp's new
feature, which renamed the button, so the macro's click on exactly `Send` finds nothing. 13 of his short results 24-29 Dec and,
very likely, the patients' 'sample received' / 'report ready' messages since 25-Dec evening, never went.

**The change** (`/root/finance/lab_msg_macro.json` a02af6ac -> TO_PINS, NK's file): the click finds the button by the pattern
`(?i)^(send|भेजें|भेजिए|भेजे)(,.*| message)?$` -- Send, "Send, ...", "Send message", the Hindi names; never "Send money",
"Send payment" or the message text; the wait after opening WhatsApp 6 -> 8 s; the macro is called *NK WhatsApp v2*. Nothing else.
The file is read by `/finance/api/lab/msg/setup` on each download: no restart.

**After the install, on the lab mobile:** a new set-up code from https://followup.dr-manoj.in/finance/lab/messages ("Give me the code"),
https://followup.dr-manoj.in/finance/api/lab/msg/setup on the mobile, the code typed, the file opened in MacroDroid (import), the old
*NK WhatsApp* macro deleted. A new code makes a new key: the old macro stops by itself.

Proof: `walk_s1704.py` 37/37 on the new file; its control (the old file) red. check: none -- a phone-side file; the doctor's
'phones' check already reads the mobile's poll. Undo: `undo_s1704.sh`.
