# S1637_DOCTOR_MESSAGES — the reception phone's messages on the Doctor card (the parent, S779, 25-Dec-2026; doctor plan D7b item 3; his "Go" 23:45)

**What he gets.** One more line on the Doctor card, **"The reception phone's messages"** — the queue the reception phone sends from (payment notices, orders, month summaries, stationery and X-ray film orders, renewals, GST). Each is an **S2** finding, closing by itself when the message goes:

| what | finding |
|---|---|
| the phone took a message over an hour ago and never said it went | S2, **needs a person**: on the Orders page's phone card, *Send again* or *Remove* (it may already have gone) |
| a message failed five times (the queue stops trying, and no list shows it) | S2 |
| messages waiting over two hours for the phone, 08:30–21:00 | S2 ("is the phone on and its app running?") |

His tests, the daily phone check and his visit report are never findings; an order taken and not reported settles itself.

**Why no automatic re-send (the allow-list's item 3).** Read first: the WhatsApp ladder's six lists are all OFF, and its rule 6 never tries a row twice. The reception-phone queue already retries a refused payment message itself; a message "taken, never reported" may well have gone, so the queue keeps it for a person (S898, F-960). A doctor re-send could send a supplier the same payment notice twice. So the doctor **watches and tells**; it never sends.

**Files.** `/root/finance/doctor_core.py` 160e3b89 (S1636) → TO_PINS (+ check `messages`, read-only on `supplier_msg`, Sanjeevni's table: kinds, counts and row ids only — never a number, a name or a text). Calibrated on 25-Nov … 24-Dec: the phone took every message within 37 minutes and reported it sent within a minute; on today's data nothing fires.

**Proof.** `walk_s1637.py` **16/16**; the control on the live file goes red (0/16). S1636's walk 25/25, S1632's 20/20, S1627's and S1623's the same on the new file as on the live one. `rehearse_s1637.sh` covers the installer.

**Install:** after his publish, on the server: `bash /root/deploy/repo_pull_s822.sh && bash /root/deploy/repo/deploy_kits/S1637_DOCTOR_MESSAGES/install_S1637_DOCTOR_MESSAGES.sh`
**Undo:** `bash /root/deploy/repo/deploy_kits/S1637_DOCTOR_MESSAGES/install_S1637_DOCTOR_MESSAGES.sh --undo`
**check:** messages (new) — its `DOCTOR_CHECKS` row at the close (v4).
