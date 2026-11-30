# S1023_BLOOD_REPORT_RULES — kit S1023 · 30-Nov-2026 · the parent's session 577 · D1182 K4 (blood reports, the same discipline)

**What it does** (his word 21:05 IST "blood report", on the S574 plan he passed 20:15 IST — `S574_XRAY_BLOOD_FLOW_PLAN.md` K4):
- **One window.** A lab report settles a blood order when it arrives up to **14 days** after the order (was 7) — on Report baaki
  (`slip_log._report_for`, `LAB_WINDOW_DAYS`) and on Check karein (`records.check_items`) alike. A mail with no ID is matched by name over
  the same 14 days. (The plan's "one day before" was left out: no real case needed it, and it would have made the no-slip lists disagree.)
- **One start.** Check karein first shows a blood order when it is LATE — Report baaki's own *der ho gayi* (`slip_log.blood_due`: the end
  of the day; a test taken after 5 pm, 11:00 the next morning) — not 2 days after the order.
- **One age.** Report baaki keeps an open order 30 days (was 14; an order the lab missed still leaves at 14, as before). After 30 days a
  blood / no-PDF / lab-ID item leaves the staff logins' Check karein and stays on the doctors' and the lab logins' (Shavez's).
- **A moved report settles its order.** When a person moves a blood PDF to the right patient (Check karein "moved", "ID corrected"), the
  lab report record follows it at the next read (`records.s1023_settle`: only when every PDF of that mail sits on one ID; reads first,
  writes only what differs, never inside another write; each move noted as `record_check` `s1023:<mail>`). The one past case settles itself.
- A lab report with no blood slip is looked for 14 days back (`check_screens.LAB_WEEK`). The orphan and name lists keep their 7 days.

**Files** (FROM → TO in `TO_PINS.md5`), each the live file + one appended block: `/root/finance/slip_log.py` 66d2916c ·
`/root/finance/records.py` 6db24d22 · `/root/finance/check_screens.py` 98acaf9f (S1022's). No table, no crontab line, no setting.

**Not in this kit** (with K1–K3 on the 01-Dec bundle): the Aaj ka kaam blood lines (`claude_code_briefs/DUTY_MAP.json`
`alisha.check_blood`, `sukhveer.blood_mail` — still day..+7, start −2 days, 14 days; shared with Sanjeevni, the REWRITE fit re-run, F-1024)
and the date strip's blood state (`check_screens.day_strip`, +7) behind the 09:30 / evening pushes. On today's data neither differs.

**Proof:** `walk_s1023.py` 29/29 on a copy of the live database with made-up 9999… IDs (the window's edges, the start at 10:30 / 12:00,
the 30-day age per login, the lab-missed 14 days, the move and its two guards, no transaction left open, the readers); the control on the
live files RED; 11 mutants killed; `rehearse_s1023.sh` 10/10. Cold review (NOT SAFE: the settle's open write and two data-bound tests —
both fixed) and second look (lab-missed and orphans returning, the day-before gaps — fixed; the Aaj ka kaam lines — with K1–K3), then a
re-review.

**One line** (after his publish):
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1023kit && \cp -rp /root/deploy/repo/deploy_kits/S1023_BLOOD_REPORT_RULES /tmp/s1023kit && bash /tmp/s1023kit/install_S1023_BLOOD_REPORT_RULES.sh`
**Undo:** `bash /tmp/s1023kit/undo_s1023.sh` (refused if a later kit changed a file; a report record already settled stays with its PDF).
