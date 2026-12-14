# S1328_CASH_CARD (S687, Sanjeevni, 14-Dec-2026)
His word 11:20-11:55 (mock-up v2 OK): one 'Sanjeevni cash' card for him and Dr Bhawna, Save -> Confirm -> Saved.
- (1) Darpan gave -- type what you counted (his figure filled in; Not received). (2) Darpan hasn't entered -- type what you received
  (expected cash shown as the system's figure, not Darpan's; Remind Darpan; he picks me / Dr Bhawna). Saving = the existing api/log
  (S1327 keeps Darpan's figure beside a different count).
- darpan_kal.py fbe031bd -> TO (S1328 block): GET api/s1328/card . POST api/s1328/not_received (the owner's 'ask' with a note; her own day
  too) . POST api/s1328/remind . GET api/s1328/asks . /finance/darpan/kal/card (the card alone, to embed) . /finance/darpan/kal/cash_card.js.
- darpan_kal.html 01698fe2 -> TO: the card replaces the old 'Cash received' block (both doctors); Darpan's page lists the open asks
  (Hindi, his page) linking to each day.
- NEW darpan_cash_card.js / darpan_cash_card.html.
- Walk 16/16 (db copy); old 4/16; mutants m1-m6 each red. Card rendered in jsdom for both logins: owner 3 to count + 3 not entered;
  hers 1 + 3; Save -> 'Save Rs 15,000 for 12-Dec as received by you? ... less than expected' -> Confirm -> 'Saved -- ...'.
- Undo: undo_s1328.sh. Off: /root/finance/_off/S1328_OFF.
- TO THE PARENT: embed https://followup.dr-manoj.in/finance/darpan/kal/card (iframe; posts its height as {kind:'s1328_height'}) in
  place of the console's 'Darpan's cash not marked received' line and on Dr Bhawna's home 'Sanjeevni cash' tile.

