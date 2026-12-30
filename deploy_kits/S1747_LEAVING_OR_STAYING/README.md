# S1747_LEAVING_OR_STAYING (the parent, session 828, 30-Dec-2026)
Shivani forgets to punch out; the reception phone, the calls and Alisha's covered work then stayed in her name all evening. Now, when she has not punched out:
- 16:15 her phone (and the reception phone, while it is hers) asks "Ja rahi hain ya rukengi?"; her home carries the two buttons from 15:45. A Sunday: 15 minutes after her duty ends.
- Leaving, or no answer by 16:30: taken as gone -- phone_desk (the phone), presence (who is at the clinic), cover (an absent person's work). The next person and the owner are told once.
- Staying: asked again at 19:00, passed on at 19:15. "Main yahin hoon", or signing in on the reception phone: hers again from that minute. Nobody else in: it stays with her, the owner is told.
- Never a punch: punches.csv, attendance, the register and the salary are neither read for this nor written.
- NEW portal/stay_ask.py; portal/phone_desk.py, phone_alert.py (its 16:00 line gives way to the question), phone_rec.py (the switch's words), presence.py; finance/cover.py, reception_home.py.
- Proof: walk_s1747.py 34 (the control red), 13 broken copies each caught, the buttons tapped in a real browser; S1533's and S1546's own walks as with the live files; S1541's red on the replaced 16:00 line alone.
- Off: his Reception phone page, or touch /root/finance/_off/S1747.
