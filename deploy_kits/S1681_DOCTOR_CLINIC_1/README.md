# S1681_DOCTOR_CLINIC_1 — the parent, S799, 26-Dec-2026

**What:** the five read-only doctor checks of D12 (the parent's own deep review, D1717), project parent, no S1. One file:
`/root/finance/doctor_core.py` 416bea46 → TO_PINS. finance.db is opened read only; the portal's `push_subs.json` and
`clinic_users.json` are read as files; `day_check` and `presence` are imported by path under the doctor's own names. The only thing
written is the doctor's own `clinic_kv` (the staff-push device counts, the day-check's hour).

| check | reads | S2 | S3 | needs you |
|---|---|---|---|---|
| bank-sms | `bank_sms_yes` / `bank_sms_settlement` / `bank_sms_ignored` (times, counts); `logs/refused.log` for `/finance/api/bank-sms` | the settlement SMS 2 days past its own longest gap of 60 days; the door refused the phone in 24 h | no SMS of any kind 48 h over 2 clinic days; the settlement SMS past its longest gap | the S2s, the 'no sms' |
| staff-push | `push_subs.json` (rows per login), `clinic_users.json` (active), `presence.today()` | reception, shivani, alisha, shavez at the clinic with 0 devices | any other login at the clinic with 0 devices; a login's devices fell (one gone), a day | every one: the login presses Allow |
| money-flags | `clinic_money_flag`, `recon_exception` | a bank credit with no counter money open over 3 days | other open flags over 14 clinic days (one line); an old lane over 30 days, once (docterz_vs_upi accepted by rule, D996) | the bank credits; the owner rows |
| statements | `stmt_slot`, `stmt_file`, `card_stmt` | — | a regular monthly slot empty for last month by the 10th; a card 7 days past its usual date; unplaced / locked files over 7 days | the empty slot, the card, the locked files |
| day-check | `day_check.check_day` on the days the register's push left open or holding a live 'don't know' | a 'pmiss' over 3 days; a day with both papers the check could not judge | no tick over 3 clinic days; 'don't know' over 3 clinic days | the pmiss (a person); the 'don't know' (you) |

Evidence: kinds, counts, days, logins, slot names, amounts — never an SMS text, the door's key, a phone number, a day-check line's key
(it holds a clinic ID) or a patient field. The day-check is read again at most once an hour (the last findings kept).

**Proof:** `walk_s1681.py` 28/28 on a copy of finance.db (26-Dec 03:25) at fixed clocks with made-up portal files; the live file red
(6/28); every function of 416bea46 the same code in the new file (W27). The older doctor walks equal on the new file; S1669's R01
('the eight are the last checks') goes red by design and is the only line the installer forgives. Rehearsed on a box-shaped root.

Install: `publish S1681` (Termius) — or after the double-click of PUBLISH_ALL.bat:
`cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/S1681_DOCTOR_CLINIC_1/install_S1681_DOCTOR_CLINIC_1.sh`
Undo: `bash /root/deploy/repo/deploy_kits/S1681_DOCTOR_CLINIC_1/install_S1681_DOCTOR_CLINIC_1.sh --undo`
**check: bank-sms, staff-push, money-flags, statements, day-check.**
