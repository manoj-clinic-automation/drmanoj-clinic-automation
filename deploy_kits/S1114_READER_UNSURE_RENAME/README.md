# S1114_READER_UNSURE_RENAME (06-Dec-2026, Sanjeevni S621)

Follow-up of S1112. S1112's side-by-side showed 6 tracker pairs dropped because the reader said "another item". Four were right or were
wrong learnt names (ANKLE BINDER L/M struck by the owner's door). Two were the reader being too sure:

- LINVIZ 600TAB (learnt = LINVIZ 600 6T) vs the order item LINVIZ 600 -- one tablet under two Marg names.
- (Unison) Knee Immobilizer Long-XL vs KNEE IMMOBILIZER UNISON XL -- its key KNEE IMMOBILIZER UNI is not on the item list (a Marg rename
  not yet joined).

Fix: bill_name.verdict and order_track's reader step say "another item" only when both keys are on the item list and the two current
names are not kin (kin = the same once a pack count, a unit, or a form one side does not print is put aside). Today 5 kin pairs among 392
items: CORCIUM K2/15T . CROCAL/CROCAL SACHET . FOLITRAX 15/15 MG TAB . LINVIZ 600/6T . TRAMATEE P TAB/15T. Such pairs fall back to the old
name score -- never a forced pair.

Files: finance/bill_name.py 5ece2a07 -> TO . finance/order_track.py f6a46aec -> TO. provisional_s781.py unchanged (asks verdict).
Walk 7/7, control 3/7 red (S1112's files), compare gate (S1112 vs S1114 on the real data; a change the reader's new word does not explain
stops the install). Switch: setting order.reader_pair '0' as before. Undo: undo_s1114.sh.
