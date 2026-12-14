# S1334_LAB_BALANCE_LEDGER — NK Pathology, session 705, 14-Dec-2026

**His FINAL 14:23** on the balance ledger (canvas `M2RCeCApPEmLUaUe96GUxZ` v3; his words 14:13–14:19).

| file | from | to |
|---|---|---|
| `/root/finance/lab_journey.py` | 9e6f7f54 | see TO_PINS.md5 — `ledger()`, `bal_take/release/letgo`, `bal_line()`, table `lab_bal`, `hand_over` guarded |
| `/root/finance/lab_journey_web.py` | b1cb7646 | `/finance/lab/balances` (his + Dr Bhawna's, English) · `/finance/lab/r/balance` (reception, Hindi) · `/finance/lab/api/balance_line` · the Reports card's balance block · the बाकी पैसा tab |
| `/root/finance/lab_bhawna.py` | fc9a4e48 | her feed `/finance/lab/api/bhawna_home` gains `"balance"` |

The rules: Labmate's own bill balance (1 NKP bills of the lab PC; DTH and the sugar bulk are never included; the last `lab.balance.days`, default 60) · reception's **बैलेंस लें** (cash / UPI) per bill · staff money per patient (staff_balance gets a 'paid' row per patient) · the line closes when the lab adds the receipt in Labmate (taken here and still open next day → red) · **hand-over to the patient blocked** while the bill owes (`lab.balance.block`, default 1); to a centre's staff allowed (the balance then sits on that staff) · **बैलेंस पर रिपोर्ट देनी है** → Dr Bhawna / Dr Manoj tapped → `lab_alert` to that doctor (bhawna / owner) · **Let go** with a reason: Dr Bhawna and him only. Labmate never written.

Walk `walk_s1334` 14/14 (old files 1/14); the S1330 · S1329 · S1311 · S1304 · S1291 · S1293 · S1295 · S1297 · S1301 · S1302 · S1303 walks green on the new files. (walk_s1308 is 4/6 on the live files already — stale since later kits; not run.)
