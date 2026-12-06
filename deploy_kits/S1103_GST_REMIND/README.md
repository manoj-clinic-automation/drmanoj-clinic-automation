# S1103_GST_REMIND — Sanjeevni's GST on the packs page, with Hemant Maurya's daily WhatsApp (the parent, S606, 06-Dec-2026)

**His words (06-Dec, 06:41–07:14 IST):** boxes for the GST returns with timely reminders; a WhatsApp to Hemant Maurya every day until the return is done. The message is in his own words. Hemant's messages start on the 7th of the due month. No Marg → Tally line. His own reminders come with Hemant's, daily, until done. He can tick done, or mark it done provisionally with the papers still to come, and the GST department's SMS can confirm it.

**What changes:** a new section, **Sanjeevni GST — CMP-08 and GSTR-4**, on https://followup.dr-manoj.in/finance/packs:

- **CMP-08 each quarter** — due on the 18th after the quarter; papers are Marg's CMP-08 report and the paid challan.
- **GSTR-4 each year** — due 30 June; the paper is the acknowledgement.
- **Each line shows** its due date, a status chip (Not due / Open / Due soon / N days overdue / Done / Done · papers to come / Done · GST SMS), an upload for each paper, and when Hemant's messages run. Lines that need something come first.
- **Marking done:** *Done — filed and paid* (*Done — filed* for GSTR-4) or *Done — papers to come* stops everything for that line; *Undo* resumes it.
- **Hemant's number** is typed once on the page; it is kept on the server and never shown again.
- **Every day at 10:00 IST**, the cron line # S1103_GST_REMIND runs `packs.s1103_daily()`:
  - it reads the GST department's SMS (posted to the bank-SMS door; kept masked in bank_sms_ignored) — a CMP-08 / GSTR-4 "filed" SMS after the line opened marks it *Done · GST SMS*;
  - for every line still open from the 7th of its due month, it queues ONE WhatsApp to Hemant for the reception phone (supplier_msg, kind 'gst' — Sanjeevni's queue, as Amir's visit report goes);
  - it sends ONE reminder to the owner (the private ntfy topic).
- **Message:** "Sanjeevni Medicos, Bareilly: GST CMP-08 for Oct–Dec 2026 is due on 18-Jan-2027 (6 days left). Please file it and send the paid challan.  — Dr Manoj Agarwal"
- **First lines:** CMP-08 Oct–Dec 2026 (Hemant from 07-Jan-2027) and GSTR-4 FY 2026-27 (from 07-Jun-2027). Nothing past is chased (settings gst.first_quarter / gst.first_fy).

| file | owner | FROM | TO |
|---|---|---|---|
| /root/finance/packs.py | the parent | b3a4cc97 (S1100) | TO_PINS.md5. One appended block: tables gst_task / gst_paper / gst_log; routes /finance/packs/api/gst, /gst/mark, /gst/hemant, /gst/upload, /finance/packs/gst/file/<id> (owner only); `s1103_daily()`. Papers stored in /root/finance/gst_papers/. |
| /root/finance/packs.html | the parent | cc0e15ff (S1100) | TO_PINS.md5. The GST section and its drawing. |
| root's crontab | the parent | — | + `# S1103_GST_REMIND` 10:00 daily (behind ALL_OFF, under flock). |

**Proof (device VM, the 05-Dec copy, days set by hand):** walk_s1103 passed 18/18:

- in December nothing is sent;
- on 06-Jan nothing is sent; from 07-Jan one line opens;
- with no number, the message is kept as "number not set" and his reminder says so;
- a wrongly shaped number is refused;
- 12-Jan's message reads exactly in his words, once a day;
- the page shows the number only as "set";
- "Done — papers to come" stops both; Undo resumes, and after the due date the message says "overdue";
- a GSTR-4 SMS does not close a CMP-08 line, and the CMP-08 SMS does;
- April and June lines come in time;
- the challan uploads and opens back;
- the page script parses, and node draws the table.

The control on the FROM goes red. 4 mutants were killed; 1 is equivalent (the day's message twice — the queue's own unique key holds it). The rehearsal covers install, again, undo, a red at [5/6] and a kill at [4/6] (files and crontab back), and drift. **S1100 must be installed first.**

**Install:** `cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1103kit && \cp -rp /root/deploy/repo/deploy_kits/S1103_GST_REMIND /tmp/s1103kit && bash /tmp/s1103kit/install_S1103_GST_REMIND.sh` · **Undo:** `bash /tmp/s1103kit/install_S1103_GST_REMIND.sh --undo`
