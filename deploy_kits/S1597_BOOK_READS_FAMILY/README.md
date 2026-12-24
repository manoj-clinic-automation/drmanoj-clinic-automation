# S1597_BOOK_READS_FAMILY — the order book reads one medicine under several packs (Sanjeevni S762, 24-Dec-2026)

`S760_RESTART_PLAN` kit B · F-2132's book half. `/root/finance/order_book.py` (one block at its end, hooked where S1500 hooks): a dealer's
Marg bill of one pack of a family (`med_names.families`, S1594) is the arrival of that dealer's order line of another pack, counted in
tablets — ONKET DT ordered 12-12 reads "came as ONKET DT 15T (new pack) on bill 1339 11-12". Its own pack first; the rest of a bill goes
back in its own strips. Two old LINVIZ lines (Oct–Nov) are now counted in tablets too (wording only; both already closed).
Setting `book.families` ('0' = the book exactly as before).

Install (phone): `publish S1597` — or after PUBLISH_ALL.bat on the PC:
`cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/S1597_BOOK_READS_FAMILY/install_S1597_BOOK_READS_FAMILY.sh`

Undo: `bash /root/deploy/repo/deploy_kits/S1597_BOOK_READS_FAMILY/undo_s1597.sh`.
Proof: walk 14/14 on the 24-Dec copy (control: the old file 5 red), 9/9 mutants red, Python 3.9.25, MATCH_AGREE red 0, installer rehearsed.
