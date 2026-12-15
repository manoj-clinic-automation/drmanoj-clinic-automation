# S1366_CASH_CARD_OWNER_FOR_HER — the owner can tap 'received' for Dr Bhawna on the cash card (Sanjeevni S703, 15-Dec-2026)

His 12:14: "rest 3 show waiting for Dr Bhawna in command console, but I tap for her in Sanjeevni Hub, need this tap here also".
The 'Sanjeevni cash' card (S1328; on his command console and Kal ka hisaab) showed the owner "waiting for Dr Bhawna's count" on her days.
Now the owner gets Save on those days too (her name stays the receiver, Darpan's amount is filled in); 'Not received' stays hers alone.
Dr Bhawna's own card is unchanged. The server is unchanged: api/log already lets the owner name either doctor.

- `finance/darpan_cash_card.js` 3d90ca1d → TO (TO_PINS.md5): two lines + a header note. Served from disk: no restart.
- Offline (jsdom): walk_s1366.js 10/10 (C1–C10: his day, her day for him, her day for her, the confirm, the save's body, the header);
  the old file 6/10; mutants m1 still blind · m2 owner says not received · m3 anyone saves, each with a case of its own.
- On the box: walk_s1366_server.py 3/3 on a copy of today's database (S1 accepted · S2 received, receiver Dr Bhawna, amount kept ·
  S3 a second Save refused).
- Undo: `bash /root/deploy/repo/deploy_kits/S1366_CASH_CARD_OWNER_FOR_HER/undo_s1366.sh`
