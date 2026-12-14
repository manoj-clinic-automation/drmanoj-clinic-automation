# S1327_BHAWNA_COUNTS_CASH (S687, Sanjeevni, 14-Dec-2026)
His word 10:14-10:18: Kal ka hisaab must be relevant for Dr Bhawna; she must enter the amount she actually receives.
- darpan_kal.py ad7ea70a -> TO: one S1327 block. On a day Darpan typed for her, an amount different from his is saved as hers (the day
  re-decided and landed as the owner's correction does; received by her); Darpan's figure kept in darpan_kal_s1327; the owner's api/day
  carries day.s1327. A day handed to Dr Manoj, a received day, or one the owner has decided: refused as before. Switch: _off/S1327_OFF,
  _off/ALL_OFF, setting darpan_kal.s1327_count=0.
- darpan_kal.html 6857d462 -> TO: her page opens on any day (before: 'Yeh din aapko nahin diya gaya.' whenever yesterday was not hers);
  date box hidden for her; Darpan-typed days with an amount box (his figure filled in); English Received; last 7 days + older folded;
  the green bar's title follows the page title; the owner's day shows 'Counted by ... · Darpan had typed ...'.
- darpan_kal.html TO 01698fe2, darpan_kal.py TO fbe031bd.
- Walk 17/17 (db copy); old files 5/16 (11 red); mutants m1-m6 each red. Her screen rendered in his browser from the live page + these
  edits with her data mocked: bar 'Cash handed to you', date box hidden, amount box on 11-Dec, 7 rows + 'Older days (2)'.
- Undo: undo_s1327.sh.
