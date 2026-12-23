# S1583_OT_VENDOR_COPY — vendor sets at the operation, Copy and WhatsApp; the DTH Hindi for new lines (the parent, S765, 24-Dec-2026)

His words, 03:55 IST on https://followup.dr-manoj.in/finance/ot: "I should be able to select the vendor sets when I am at the relevant surgery and
should be able to use them to copy paste so that to send by a WhatsApp to the vendor or whomsoever I want to"; "Pick up the Hindi lines from DTH1,
DTH2, and populate everywhere".

| file | from | to |
|---|---|---|
| /root/finance/ot_library.py | 7a88fdfb (S1582) | see TO_PINS.md5 |

* Only the page changes. Each operation's list ends with a vendor-set box: pick a set (the ones named like the operation first), its numbered
  text, **Copy** and **Send on WhatsApp**. A vendor set's own page has the same two buttons.
* A new discharge line takes the Hindi line (and frequency, when empty) of DTH (1) / DTH (2) for the same medicine, unticked for his check; a Hindi
  line already written is never replaced. (The existing sets were filled at 04:0x through his own edit door: 13 lines in 6 sets, unticked.)
* No table, no door, no database change. The case pack's OT tab already has its own vendor box (under the OT prep box, WhatsApp).
* Proof in the build: walk_s1583 7/7, control (the live file) 3/7 red; walk_s1582 on the new file; the browser walk 22/22 at 1366 and 390 px;
  the rehearsal on a made-up root.
