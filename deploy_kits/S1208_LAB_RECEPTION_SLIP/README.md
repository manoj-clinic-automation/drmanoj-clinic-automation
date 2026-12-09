# S1208_LAB_RECEPTION_SLIP — reception types the slip no. and the Lab No.; checked against Labmate (NK Pathology, session 666, 09-Dec-2026)

**Why.** The owner, 11:29 09-Dec: "the booking slip number might be missed by staff in Labmate, so reception entry
should help in such cases — they will enter lab serial number and booking slip number both." The screen follows
mock-up v5 (A-D265) "सैंपल आया"; its payment boxes come later (Labmate stays the record of money, A-D257).

**Pages.**
- `/finance/lab/aaya` (Hindi, the lab staff logins; the owner): **बुकिंग स्लिप नं.** + **Lab No.** (Labmate's day serial)
  + Urgent → **मिला — सेव करें**. The slip book is read from the number (TPA 6601–6700 … Lab counter 8200–8299 …
  Dr Renuka 8300–8399). Today / yesterday tabs. Each entry against Labmate's "Req. No" (`bills.req_no`, S1207):
  **Labmate में मिला ✓** · **स्लिप नं. नहीं — यहाँ से जुड़ गया** (the case he asked for) · **Labmate में स्लिप X लिखा है —
  कौन सही?** · **Labmate में अभी नहीं** · the slip on another Lab No. in Labmate. The day's Labmate bills with a slip
  number nowhere are listed with one box each. A slip number is used once; a Lab No. once a day; an entry can be
  removed by its maker within 24 h, by the owner any time.
- `/finance/lab/slips` (English, the owner): per day for 14 days — Labmate bills, slip in both, only Labmate, only
  reception, different, none, reception not yet in Labmate; the list to act on; use per slip book.
- The morning list `/finance/lab/subah` gains one button: **सैंपल आया — स्लिप नं. + लैब नं. ›**.

**Files (NK's own).** NEW `/root/finance/lab_reception.py` (writes only its table `lab_reception` in lab.db, A-D262;
Labmate never written, A-D264) · `lab_door.py` 2d63e1ec → TO (one mount block) · `lab_staff.py` 3bc49ce0 → TO (one
button). Setting `lab.reception.on` = 1 (logins: `lab.reception.logins`, else `lab.staff.logins`). **Installs
S1207_LAB_REQ_NO first** when the reader is not at 614e776c.

**Proof.** `walk_s1208.py` 18/18 through the real Flask mount on a made-up lab.db (gate · logins · saving and every
refusal · the five states · the missing list and its box · cancel rules · yesterday · the owner's counts and list ·
bills never written · pages still answer before S1207's column · the morning-list button) · `control_s1208.py` 9/9
mutants red · rehearsal DRY / S1207 chained / red@4 / red@5 / install / ALREADY on a made-up root. [5/6]
`live_s1208.py` on the live lab.db, read only, counts only.

**Install:** his publish, then the one line in the installer's header. **Undo:** `bash undo_s1208.sh`.
