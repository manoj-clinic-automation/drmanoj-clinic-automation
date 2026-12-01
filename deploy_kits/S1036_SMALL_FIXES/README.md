# S1036_SMALL_FIXES — kit S1036 · 01-Dec-2026 · the parent's session 584 · S582's review notes (his "small fixes here" 10:24 IST)

**What it does:**
- **A re-uploaded stuck X-ray settles itself.** When a stuck filing's X-ray day already has the same photo filed (the photo's md5)
, `xray_settle.py` takes the old row off the plan ('gone', its verdict says why). It no longer waits on the doctors'
  list for "Dekh liya". Only identical bytes: a different film of the same day, a picture that is gone, or one parked in X-ray
  check is never closed this way (cold review: a gone picture with a later sibling film could be a second film).
- **His English day check page shows refusals in English** (the radd's "digits only" ID rule and slip_adjust's other refusals).
- **Report baaki's X-ray tab works the X-ray match out once per page**, not twice (within one request, while nothing is written).
- **The evening message names Report baaki's total** ("Report baaki mein kul N X-ray") when it differs from today's count, so the
  two figures never look wrong to each other.
Nothing deleted; no table, no crontab line, no setting. Left for later: the reception agent's box closed by a stray Enter (a
reception-PC job, his YES).

**Files** (FROM pins in `FROM_PINS.md5`, TO in `TO_PINS.md5`; `make_s1036.py` remakes each from the live bytes): `/root/finance/
xray_settle.py` 6338191e · `day_check.py` 672ba212 · `slip_log.py` 5e7cc769 · `xray_day_messages.py` beb03753 (its block before
the `__main__` guard).

**Proof:** `walk_s1036.py` on a copy of the database, Drive from stub files, made-up pictures: superseded by the same md5 only, a gone
picture / a different film / a parked picture kept, the dry look, the doctors' list, the English refusals, one match per request, the evening total (also on the cron's read-only connection);
the control on the live files RED at V01; S1032's and S1035's walks green on the new set; `rehearse_s1036.sh` on a made-up root.

**One line** (after his publish):
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1036kit && \cp -rp /root/deploy/repo/deploy_kits/S1036_SMALL_FIXES /tmp/s1036kit && bash /tmp/s1036kit/install_S1036_SMALL_FIXES.sh`
**Undo:** `bash /tmp/s1036kit/undo_s1036.sh` (or from `/root/deploy/repo/deploy_kits/S1036_SMALL_FIXES/`; refused if a later kit changed a file).
