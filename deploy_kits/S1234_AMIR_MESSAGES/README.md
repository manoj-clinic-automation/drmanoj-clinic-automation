# S1234_AMIR_MESSAGES — Amir's WhatsApp messages (Sanjeevni session 670, 12-Dec-2026)

The owner's OK at 17:33 on mock-up v4 (https://claude.ai/artifact/TKAJ215oH4TyL4qEQWETTK).

- **His visit report** reads clearer: Done in short lines; Left oldest first, each with its age; the purchase returns on one line; the order's bill and the doctor's differences said in full; the Batch Stock export is no longer an item; the last visits in one line.
- **Amir's own copy** (Hinglish): the shop's name in bold on top, "<day> ka kaam", what was done, every pending work by section (purchase bill, purchase return, stock voucher, report, card), "Jaate samay Band dabaiye".
- **Bills alert**: from 10:00, once a day while 5 or more scanned purchase bills wait for Marg entry — one to him, one to Amir (same shop header).
- Amir's number: setting `amir_visit.amir_to`, set once through the owner's door `POST /finance/amir/visit/amir-number` (answered with the last four digits only). Until it is set, Amir's messages are recorded as skipped.
- Switches: `amir_visit.amir_copy`, `amir_visit.bills_alert`, `amir_visit.bills_min` (5), `amir_visit.bills_from` (10:00).

Files: `finance/amir_visit.py` 37c591e2 → 2628b7a6, `finance/amir_day.py` f342387e → eb0984f0 — one block appended to each.
Walk 20 cases; old files red (control); mutants m1 (Batch Stock back), m2 (alert below 5), m3 (late copy), m4 (door open to anyone) each red.
Undo: `bash /root/deploy/repo/deploy_kits/S1234_AMIR_MESSAGES/undo_s1234.sh`
