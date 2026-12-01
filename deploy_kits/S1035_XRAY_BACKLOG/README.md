# S1035_XRAY_BACKLOG — kit S1035 · 01-Dec-2026 · the parent's session 584 · D1196 B (his "pick from 1st Oct", 10:09 IST)

**What it does:**
- **Before 1-Oct: "old, not chased".** Every X-ray with no photo from before 01-Oct-2026 leaves every list: Check karein (every
  login, the red bar), the doctors' view, and Report baaki. One audited step sets `record_setting xray_chase_from = 2026-10-01`; the
  value before and every X-ray it takes off the lists are kept on the server in `/root/finance/logs/xray_backlog_S1035.json`.
  Nothing is deleted or answered: the undo sets the value back and every old X-ray is back on the lists.
- **From 1-Oct: on Shavez's list, whatever their age.** S1028 dropped X-rays older than 30 days from his list; from the cut-off on,
  every X-ray with no photo stays there with its two answers, *File baad mein daalenge* / *X-ray nahi hua*. Reception and the doctors
  as before.
- **The one-time photo sweep** (a photo of the same clinic ID anywhere in time, outside the 14-day window, serving no X-ray day): on
  the 01-Dec copy it found **0** — every photo of those patients already serves another X-ray day. Nothing to match; the count is in
  the audit file.

**Files** (FROM → TO in `TO_PINS.md5`; `make_s1035.py` remakes each from the live bytes): `/root/finance/records.py` 9cbea570 ·
`/root/finance/slip_log.py` 9a771985 (one appended block each) · `s1035_backlog.py` runs from the kit only (--dry / --apply / --undo).

**Proof:** `walk_s1035.py` on a copy of the database: before → applied (nothing before the cut-off on any list, the rest unchanged,
Shavez every one from the cut-off, reception none, the audit file) → applied twice → undone (every list exactly as before) → a bad
setting ignored; the control on the live files RED at X01; `rehearse_s1035.sh` on a made-up root.

**One line** (after his publish):
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1035kit && \cp -rp /root/deploy/repo/deploy_kits/S1035_XRAY_BACKLOG /tmp/s1035kit && bash /tmp/s1035kit/install_S1035_XRAY_BACKLOG.sh`
**Undo:** `bash /tmp/s1035kit/undo_s1035.sh` — or, after a reboot, `bash /root/deploy/repo/deploy_kits/S1035_XRAY_BACKLOG/undo_s1035.sh`
(refused if a later kit changed a file).

**To know:** an X-ray from 1-Oct answered *File baad mein daalenge* comes back on Shavez's list after 3 days, as before; only *X-ray
nahi hua* or the photo closes it — the 4 older than 30 days will keep returning until one of those happens (they are the backlog).
