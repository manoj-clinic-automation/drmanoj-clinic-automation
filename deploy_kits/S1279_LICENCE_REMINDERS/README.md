# S1279_LICENCE_REMINDERS — Scan App S689, 13-Dec-2026

His word 19:53 IST, and "Daily right after the 3rd".

**What changes**
- `/root/assetapp/licences.py` 4616e064 → one appended block (nothing above it changes): each licence has a reminder pattern —
  *standard* (the renewals list's own pace), *fire* (30, 23, 16 days before, then daily from 15 days before), *weekly* (weekly until done,
  daily once overdue) — and an optional vendor WhatsApp from the reception phone at 1 month (and 7 days) before. Table `lic_plan`.
  A box "How you are reminded" on each licence's page (owner sets; Shavez reads).
- NEW `/root/assetapp/licence_wa.py` — the hourly sender; `--check` reads only.
- One cron line `# S1279_LICENCE_WA` (09:28–20:28 IST, ALL_OFF guard, flock), the same shape as S1262's.
- Data step (once): both fire refills → *fire*, 30 days; Nagar Nigam municipal taxes → due 30 June each year, *weekly* from 1 May;
  PI Dr Bhawna → Namit on Variety Stationers' number, 1 month + 7 days; PI Dr Manoj → Rakesh (HICL), 1 month (vendor made without a
  number — he adds it on the Vendors page); NK's paramedic line renamed "provisional degree (B.Sc. MLT)".

**Switch** — the existing `renewal_wa.on` (his, ON since 13-Dec 13:25) gates these messages too; the estate's ALL_OFF stops the cron.

**Install** — one line on the server:
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1279kit && \cp -rp /root/deploy/repo/deploy_kits/S1279_LICENCE_REMINDERS /tmp/s1279kit && bash /tmp/s1279kit/install_S1279_LICENCE_REMINDERS.sh`

**Undo** — `bash /tmp/s1279kit/undo_s1279.sh` (cron line out, licence_wa.py off, licences.py back; data values stay).

**Proof** — walk 23/23 twice; control 22 red on the live file; mutants (fire boundary, fire weekly-only, weekly never daily, no 1m
fallback, no dedupe, switch ignored, no 3-day gap, wording by stage, no carry) each red; cold review SAFE WITH SHOULDS, all six applied; the earlier kits' walks (S1229, S1246, S1265, S1270, S1273) the same;
live shape on a copy of the live database (stub queue: nothing sent); rehearsal on a made-up root including the cron table.
