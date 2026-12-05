# S1096_AFTERNOON_CHECK — the Docterz check runs in the afternoon too (the parent, S606, 05-Dec-2026)

**His words (05-Dec, 20:3x IST):** "Staff exports consultation report in afternoon, so they need a server check then also, as in evening."

**What changes for staff:** when reception exports the consultation report on a weekday between 11:00 and 17:00, Shavez and reception get the same push as in the evening, now starting with "Dopahar:". For example: "Dopahar: 2 parchi Docterz mein nahi — …", or "Dopahar: ✓ 21-Dec: Docterz aur parchi sab mile — Kuch nahi karna". The slip desk's box says "Dopahar ka check". Only slips written (and last changed) at least 5 minutes before the export are judged. Anything written after the export is left for the evening check. The evening works as it did, and it is told afresh even after a clean afternoon ("… PC band kar sakte hain"). An afternoon answer never says "PC band". Sunday (one session) is unchanged. Exports before 11:00 are left alone.

**What changes for him:** the 21:45 alert (and the 08:15 one) counts the consultation report as come only when one reached the server from 17:00, or when he has marked the day as not sitting. If only the afternoon one came, the alert names it ("the evening consultation report (only an earlier one came, at 2:45 pm) has not come …"), and that report still counts as a sign the clinic worked.

| file | owner | FROM | TO |
|---|---|---|---|
| /root/finance/evening_check.py | the parent | 1b6c79b5 (S1001) | TO_PINS.md5 — `noon_from`, `round_of`, `_noon_cut`, `_late_slips`; `evening_export` admits the afternoon round; `check()` drops the slips written after the afternoon export (−5 min); the push's previous outcome is read within the same round; "PC band" only in the evening round; "Dopahar:" on the afternoon push; the desk box's words; the closing's sweep judges the evening round only |
| /root/portal/docterz_missing_alert.py | the parent | 226ef57b (S915) | TO_PINS.md5 — `read_day` counts the report only from 17:00 (or his not-sitting mark); `cons_noon`; `judge` sign; the wording names the afternoon one |

**A patient with any slip written after the afternoon export** is left to the evening as a whole, so a second film written later never shows as "farq". **A half day** (no slip written after the afternoon report) keeps that report as the day's, and the alert stays quiet. A past day read later is judged on every slip, with no afternoon cut.

**Switches:** `EVCHK_NOON=0` (portal config or the environment) turns the afternoon round of the evening check off, which is the S1001 evening exactly as it was. Other settings: `EVCHK_NOON_FROM` (11:00) and `EVCHK_NOON_GRACE` (5 minutes). The alert has its own setting, `DMA_EVENING_FROM` (17:00, in the cron environment). Setting it to `00:00` puts the alert back as it was. `--undo` puts both files back.

**Proof (device VM, the 05-Dec copy):** walk_s1096 25/25 on the TO (made-up slips and exports on future days of a copy, IDs made at run time, the push caught by a stub); the control on the FROM red; mutants killed (grace, round, sweep, changed-after, patient-level cut, half day); a cold review by a sub-agent (SAFE TO INSTALL, its SHOULDs built in). The installer repeats the walk, the control and shape_s1096 (the last 45 real days read the same by FROM and TO, with the stored exports) on a copy of the live database before placing anything.

**Install (any hour; seconds of clinic-finance restart):** `cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1096kit && \cp -rp /root/deploy/repo/deploy_kits/S1096_AFTERNOON_CHECK /tmp/s1096kit && bash /tmp/s1096kit/install_S1096_AFTERNOON_CHECK.sh`
**Undo:** `bash /tmp/s1096kit/install_S1096_AFTERNOON_CHECK.sh --undo`
**No table, no column, no cron line.** The afternoon push reaches the same logins (EVCHK_TO: shavez, reception).
