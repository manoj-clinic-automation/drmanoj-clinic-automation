# S1537_PHONE_MACRO -- the reception phone sends its recordings by itself (the parent, S754, 22-Dec-2026)

His 07:41: "Instead of one needing manual taps and chrome opening, make macrodroid set-up for complete automation of this all".

| file | was | what |
|---|---|---|
| `/root/portal/phone_rec.py` | 879b9d01 (S1536) | MacroDroid's two doors `/portal/phone/md/tick` and `/md/put` (own key), the macro and its page `/portal/phone/macro`, the battery and the silence, his notice of them; Chrome never asks for a tap again |
| `/root/portal/phone_desk.py` | dd31cdf0 (S1536) | current(): which phone is set up |

- MyOperator's own calls on this phone (saved there as 'My Opreator ...'; his photo of 08:20) are recorded by Samsung too: left alone, they are on the Call Console already.
- One macro, 'Clinic recordings': every two minutes, and when the recorder makes a file, it posts the file's name and the battery; the server names the one recording it wants; the macro sends it.
  Left-alone calls are never asked for: their audio does not leave the phone (their file's name reaches the server and is not kept, but for a name that merely looks like his).
- The macro's File Changed trigger is added by hand: no export we hold shows its shape. The way to name a file in an HTTP body is not in an export either: both ways are in the macro, the server tries
  one, then the other, and keeps the one that worked (kv md_way; md_bad says what a failed one brought).
- The macro's key is made from the phone's id: 'Remove' on his page ends it. 'Sanjeevni Whatsapp' is not touched: a .macro file adds one macro and replaces none.
- S1536 not installed: this installer runs S1536's first.
- Proof: walk_s1537.py green, control red; both screens driven in a browser; the installer rehearsed on both grounds. The macro itself is proven only by the phone: the set-up page's three ticks.
