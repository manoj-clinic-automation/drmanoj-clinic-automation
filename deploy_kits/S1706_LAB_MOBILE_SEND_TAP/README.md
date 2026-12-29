# S1706_LAB_MOBILE_SEND_TAP
NK Pathology, session 810, 29-Dec-2026. Follows S1704 (installed 12:5x; the lab mobile set up with v2 at 12:57).

**Found:** the test of 12:58 still stayed typed. The staff's photo of the lab mobile (13:08) shows WhatsApp **Business** with its new
dark round send button at the bottom right; the press by name (v1 exactly 'Send', v2 a pattern) finds no such name.

**The change** (`/root/finance/lab_msg_macro.json` a4efd5d5 -> TO_PINS, NK's file): v2's press by name stays, then two short taps
by place -- 91 % across (right of the typing box, which ends at ~83 %), at 94 % and then 91 % down, a 1 s wait before each (the
button is ~5 % of the screen high, so the two heights cover 89-97 %). A tap that misses lands on the chat background or the bar
below and does nothing; once sent, the same place holds the microphone, which a short tap only explains. Called *NK WhatsApp v3*.

**After the install, on the lab mobile:** a new set-up code, https://followup.dr-manoj.in/finance/api/lab/msg/setup, the code,
the file opened in MacroDroid, *NK WhatsApp v2* deleted.

Proof: `walk_s1706.py` 22/22; its control (v2) red. check: none -- a phone-side file. Undo: `undo_s1706.sh`.
