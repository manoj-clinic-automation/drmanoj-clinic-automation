# REPORT S1775_NK_DTH_AUTO (NK Pathology, session 829, 31-Dec-2026, installed 20:31 IST)

**For Dr Manoj**
- The system now confirms DTH's Ayushman and TPA statements by itself, where the patient's name, date and amount agree with our record and the lines add up to the printed total.
- Only the differences come to you, in one short list on the DTH payments page. 13 lines are on it now. Until you answer, those are not marked paid.
- All 16 statements of 2026 are confirmed: 142 cases (Rs 2,73,080) are marked paid.
- Any answer can be changed. You alone can take a whole statement back.

**For the chat**

| file (/root/finance) | from | to (read back) |
|---|---|---|
| lab_dthauto.py | new | a98ddd84 |
| lab_dthsum.py | de373db7 | 91dcfd79 |
| lab_dthread.py | 95cbf535 | f0037a93 |
| lab_dthpay.py | df8428c9 | d12d6428 |
| lab_dthpdf.py | 2bd092af | 8920f19b |

- Walk: 88 of 88 on the new files; the control (live files) 13 red. Older checks walk the way by hand (the system's confirm switched off for them), which stays for a statement taken back.
- Backups: `finance.db.bak_S1775_20261231_202333`, `lab.db.bak_S1775_20261231_202333`, `.bak_S1775_<old pin>` beside the four files; and `lab.db.bak_auto_20261231_203204`, taken just before the system confirmed. Restarted: clinic-finance. healthz 200. Lock released.
- The sweep was run once on the server after the install, on Dr Manoj's yes of 20:01. Login `system` stands on the 16 statements, their lines and the log.
- After it: owed 219 cases (Rs 3,83,300) = 7 waiting for an answer + 212 truly left (Rs 3,67,500). Every statement's lines come to its printed total. Dr Manoj's own monthly DTH figures did not move.
- The 13 lines: no certain case 5 (Ayushman Jun 1, Sep 2, Nov 2); name or day written differently 5 (TPA Sep 1, Ayushman Oct 1, Nov 3, the IPD 1388 one among them); another amount 3 (TPA Oct 2, Ayushman Nov 1).
- Ayushman Oct, DTH Rs 1,200 against our Rs 600, is not asked: Labmate's own bills of that stay come to Rs 1,200.
- Cases the Excel already had as paid are not asked. Three of them carry another amount and stand under Differences, with three of the 27 older cases.
- "Check against paper" no longer lists the lines of the statements; its two open stays are as before.
- DUTY_MAP unchanged.
