# S1289_PACKS_WA_LINES — the packs page's WhatsApp lines (the parent, S693, 13-Dec-2026)

His word 20:31 IST 13-Dec (memory `areas/bank-accounts.md`), "go" 22:15.

**What he sees — https://followup.dr-manoj.in/finance/packs** — a new card under the GST card, *WhatsApp from the reception phone*:
- **Accountant 1** (Hemant Maurya — his number is taken from the GST box until one is typed here) and **Accountant 2**: a short WhatsApp each time he presses *Send to accountants* — "the accounts pack for <month> (bank statements, card statements, income sheets) has been emailed to you — please check your mail". These two numbers are the income tax page's too (one number, typed once, serves both pages).
- **Vikrant (Yes Bank)** and **Shadab (ICICI Bank)**: on the 1st of every month at 09:05 — "please mail me the <last month> statements of all my <bank> accounts". Made up to the 5th if the box was down on the 1st; never twice for a month.
- Each row: the number's last 4 (or *not set — nothing is sent*), a name box, a number box, Save; Clear on two taps (no dialog). Below: the last 12 messages with their state (on the phone · waiting · not sent · refused).
- A Send pressed after 21:00 waits and goes at 09:05 the next morning (the reception phone sends 08:00–21:00 only).
- **Not** an email: Vikrant's request mails are already scheduled in his own Gmail (A-D290). Shadab's mail — later, on his word.

**Files**
- `/root/finance/packs.py` a06dd265 → TO: one block appended at the end (the file's own rebind pattern, as S1098/S1099): `send_pack` wrapped — after a send that went, one WhatsApp per accountant; `s1289_run` (the hourly run); two owner doors `/finance/packs/api/wa` and `/finance/packs/api/wa/number`; its own table `pack_wa`.
- `/root/finance/packs.html` 7701c4e3 → TO: the card after the GST card, `s1289Load()` beside `s1103Load()`, the card's script.
- Data (`data_s1289.py --apply`, reversible): `supplier_msg.local_kinds` + `pack`, `supplier_msg.local_callers` + `packs` (Sanjeevni's S1261 door; board line `planned_S693_pack`).
- Cron `# S1289_PACK_WA` (09:05–20:05 hourly; ALL_OFF honoured). `clinic-finance` restarted (seconds).

**One server line (the VPS):**
```
cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1289_PACKS_WA_LINES/install_S1289_PACKS_WA_LINES.sh
```
**Undo:** the same script with `--undo` (the numbers typed stay).

**Proof (the device VM, the 13-Dec bundle's packs.py and packs.html — read whole first, F-2002):** `walk_s1289.py` 19/19 on the REAL packs module with the REAL S1261 door (made-up finance.db, mail stubbed): the page and its card, the owner-only doors, the numbers kept where the tax page keeps them, a refused send makes no WhatsApp, the door refusing the kind before the data step and the hour at night, the 09:05 run sending the held ones, the bank asks on the 1st once a month, the make-up to the 5th, a cleared number skipped, a door that raises never retried, a busy database never touching the send; control on today's files 0/19. Rehearsed on a made-up root. Cold review by a sub-agent: SAFE WITH SHOULDS — applied (own connection for the WhatsApp step; a failed door call never retried; the undo takes out only what the data step added; numbers masked in notes; the clear of accountant 1 says it falls back to Hemant's number), then walked again.

S1289_PACKS_WA_LINES · the parent S693 · 13-Dec-2026
