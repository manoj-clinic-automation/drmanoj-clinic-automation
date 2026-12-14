# S1342_LAB_PAYMENT_RECEIVED — NK Pathology, session 707, 14-Dec-2026

His FINAL 20:50 on canvas `8C3apYzdezXiisL4eMmk5S` (the balance flow).

| file | from | to |
|---|---|---|
| `/root/finance/lab_journey.py` | 316a5c42 (S1341) | `bal_take` with Date paid (today, or the real day; never before the bill, never after today), Received from, part paid; a staff part payment waits for Dr Bhawna (`part_wait` → `part_ok` + a release on her word / `part_no`); `part_waits`, `part_decide`, `payments_on(day)` (old balances apart, late entries marked), `report_where`, `pay_line`. `lab_bal` gains `paid_on`, `ref`, `from_who` (added at first use). |
| `/root/finance/lab_journey_web.py` | 9323f660 (S1341) | One **Payment received** box (Received from · Cash ₹ · UPI ₹ · Date paid · Save) on the old-balances page (now English: Date · Lab No. · Patient · Due · Report · When paid; Still due / Not to take kept; taps in place), the **Balance** tab (renamed) and the Reports card. `/finance/lab/payments` (Dr Bhawna, him): part payments waiting — Approve all / one by one — and the day's payments, old balances apart. `GET /finance/lab/api/payments` for her tile; module `lab.approvals` live, modules version 2. |

Walk `walk_s1342` 13/13 (the old files 1/13). Earlier walks green on the new files; `walk_s1334`, `walk_s1336`, `walk_s1341` are S1342 editions (they looked for the Hindi labels S1342 renamed). Labmate is never written.
