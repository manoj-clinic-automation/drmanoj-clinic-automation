# S1252_HEALTH_MAIL_FRESHNESS_OFFDAY — the parent, S682, 13-Dec-2026

**What changes**
1. **F-1993.** The 08:00 clinic health mail gains a **DATA FEEDS** line, read from `freshness.py`'s own record.
   - A STALE / NEVER / ERROR feed, or a record older than 30 h, goes to *ANYTHING NEEDING YOU*.
   - A feed that was shouted today or yesterday but is fine now is named, not flagged.
   - File: `/root/wa/clinic_health_report.py` 670d8388 → TO.
2. **The 10-Dec false alert.** `docterz_missing_alert` no longer takes a follow-up log alone (no slip, no consultation report) as a sign the clinic worked. It still does when the slip table cannot be read.
   - File: `/root/portal/docterz_missing_alert.py` 475db691 → TO.
   - 10-Dec is marked "not sitting" on his word in chat (13-Dec 08:43 IST), through `off_days.mark`, the same as his Off days page.

No service restart (both are cron scripts), no crontab, no setting.
Walk 11/11 on the TOs; control 3/11 (red) on the FROMs.

**Install** (one line, the server):
```
cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1252kit && \cp -rp /root/deploy/repo/deploy_kits/S1252_HEALTH_MAIL_FRESHNESS_OFFDAY /tmp/s1252kit && bash /tmp/s1252kit/install_S1252_HEALTH_MAIL_FRESHNESS_OFFDAY.sh
```
**Undo:**
```
bash /root/deploy/repo/deploy_kits/S1252_HEALTH_MAIL_FRESHNESS_OFFDAY/install_S1252_HEALTH_MAIL_FRESHNESS_OFFDAY.sh --undo
```
