#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""spread_cron.py -- S1490_JOBS_SPREAD (the parent, S738, 19-Dec-2026; F-2316; the owner's word 15:34 and 15:36). About 35 repeating jobs started in the same second.

  (a) each repeating job waits its own number of seconds first: 'sleep N; ' in front of the command. Same minute fields, same command, same log, same mark.
  (b) the medicine-order jobs rest from 9 pm to 9 am: order_rules keeps 05:30 (yesterday's unsent orders) and 09:00 to 20:50; order_flow_due keeps one run at 07:00 (the staff's
      morning duties) and 09:00 to 20:55; order_book 09:00 to 20:50 (its 00:12 run stays).
order_rules waits 0 seconds: it looks for its exact minute. Every job that reads the clock waits less than 60. portal_console stays inside minute :X0, which console_kick leaves to it.
The order inside a round is kept: the lab's reader, its match, then its messages; Marg's files, the spine, the order book, the stock, the order duties.

    spread_cron.py plan  CRON_IN CRON_OUT LINES_OUT      the new crontab and the list of what was changed
    spread_cron.py undo  CRON_IN CRON_OUT LINES_IN       each changed line back as it was; a line changed by somebody else since is only told
Text in, text out: the installer alone talks to crontab."""
import json
import sys

RULES = [                                                     # (the line's times now, a piece of its command, seconds to wait, its new times or None)
    ('*/2 * * * *', 'lab_reader.py', 14, None),
    ('*/2 * * * *', 'inbox_retry.py', 26, None),
    ('*/2 * * * *', 'lab_journey.py', 34, None),
    ('*/2 * * * *', 'lab_activity.py', 48, None),
    ('*/2 * * * *', 'lab_alerts.py', 60, None),
    ('*/2 * * * *', 'lab_staff_push.py', 70, None),
    ('*/2 7-22 * * *', 'lab_staff_fast.py', 80, None),
    ('*/2 8-21 * * *', 'report_warm_s1266.py', 92, None),
    ('*/3 * * * *', 'online_booking.py', 12, None),
    ('*/4 7-22 * * *', 'owner_console.py', 106, None),
    ('*/5 9-20 * * 1-6', 'order_today.py tick', 17, None),
    ('*/5 * * * *', 'pharm_alert.py', 18, None),
    ('*/5 8-21 * * *', 'register_push.py', 19, None),
    ('*/5 * * * *', 'wa_ladder.py --stop-scan', 23, None),
    ('*/5 * * * *', 'server_runner.py', 24, None),
    ('*/5 8-21 * * *', 'callback_clock.py', 25, None),
    ('*/5 * * * *', 'att_silence_watch.py', 28, None),
    ('*/5 * * * *', 'owner_notice.py tick', 30, None),
    ('*/5 * * * *', 'patient_sync_on_arrival.sh', 40, None),
    ('*/5 * * * *', 'phone_check.py tick', 42, None),
    ('*/5 8-20 * * *', 'escalate.py --run', 45, None),
    ('*/5 * * * *', 'kitchen_reader.py', 58, None),
    ('*/5 * * * *', 'marg_ingest.py', 69, None),
    ('*/5 * * * *', 'fu_push_on_arrival.sh', 71, None),
    ('*/5 * * * *', 'reader_watch.py tick', 82, None),
    ('*/5 * * * *', 'expiry_watch.py run', 129, None),
    ('*/5 7-22 * * *', 'order_flow_due.py write', 182, ['0 7 * * *', '*/5 9-20 * * *']),
    ('*/10 5-21 * * *', 'order_rules.py tick', 0, ['30 5 * * *', '*/10 9-20 * * *']),
    ('*/10 7-22 * * *', 'portal_console.py --build', 8, None),
    ('*/10 8-21 * * *', 'batch_swap.py tick', 32, None),
    ('*/10 8-20 * * 1-6', 'morning_push.py', 33, None),
    ('*/10 * * * *', 'pc_upload_watch.py', 38, None),
    ('*/10 * * * *', 'docterz_ingest.py', 41, None),
    ('*/10 8-22 * * *', 'salts_refresh.py', 91, None),
    ('*/10 8-23 * * *', 'spine_evidence.py', 101, None),
    ('*/10 8-22 * * *', 'order_book.py build', 125, ['*/10 9-20 * * *']),
    ('*/10 * * * *', 'stock_record.py', 140, None),
    ('*/10 7-22 * * *', 'xray_match.py --refresh', 273, None),
    ('*/15 * * * *', 'docterz_pickup.py', 16, None),
    ('*/15 * * * *', 'records_worker.py', 117, None),
    ('*/30 7-23 * * *', 'day_resync.py', 20, None),
    ('*/30 * * * *', 'pack_edit.py', 35, None),
    ('*/30 8-20 * * *', 'xray_order.py', 75, None),
    ('*/30 9-19 * * *', 'flag_investigator.py', 121, None),
    ('*/30 * * * *', 'strength_check.py', 137, None),
    ('*/30 9-23 * * *', 'spine_cadence.py', 176, None),
    ('*/30 * * * *', 'xray_filmdate.py', 249, None),
    ('*/30 * * * *', 'kb_sync.py', 283, None),
    ('*/30 9-23 * * *', 'sale_attribution.py', 289, None),
    ('*/30 9-20 * * *', 'portal_gist.py', 296, None),
    ('*/30 8-21 * * *', 'finance_heal.py', 344, None),
    ('*/30 * * * *', 'pack_newname.py', 384, None),
    ('*/30 7-22 * * *', 'xray_settle.py', 498, None)]
MAY_MISS = 3


def parts(line):
    p = line.split(None, 5)
    return (" ".join(p[:5]), p[5]) if len(p) == 6 and not line.lstrip().startswith("#") else (None, None)


def plan(text):
    lines, changed, missing, waits = text.split("\n"), [], [], {}
    out = list(lines)
    for sch, key, s, new in RULES:
        hit = [i for i, l in enumerate(lines) if parts(l)[0] == sch and key in parts(l)[1].split(">>")[0] and not parts(l)[1].startswith("sleep ")]
        if len(hit) != 1 or hit[0] in waits:
            missing.append("%s (%d)" % (key, len(hit)))
            continue
        i = hit[0]
        waits[i] = s
        cmd = ("sleep %d; " % s if s else "") + parts(lines[i])[1]
        nl = ["%s %s" % (t, cmd) for t in (new or [sch])]
        if nl != [lines[i]]:
            out[i] = "\n".join(nl)
            changed.append({"old": lines[i], "new": nl})
    return "\n".join(out), changed, missing


def undo(text, changed):
    lines, left = text.split("\n"), []
    for c in changed:
        at = [lines.index(n) if n in lines else -1 for n in c["new"]]
        if -1 in at:
            left.append(c["new"][0][:90])
            continue
        lines[at[0]] = c["old"]
        for j in sorted(at[1:], reverse=True):
            del lines[j]
    return "\n".join(lines), left


def main(a):
    if len(a) != 4 or a[0] not in ("plan", "undo"):
        print(__doc__)
        return 2
    with open(a[1], encoding="utf-8") as fh:
        text = fh.read()
    if a[0] == "plan":
        new, changed, missing = plan(text)
        if len(missing) > MAY_MISS:
            print("STOP: %d lines are not as they were: %s" % (len(missing), ", ".join(missing)[:300]))
            return 1
        with open(a[3], "w", encoding="utf-8") as fh:
            json.dump(changed, fh, indent=1)
        print("PLAN %d lines changed, %d not found%s" % (len(changed), len(missing), (": " + ", ".join(missing)) if missing else ""))
    else:
        with open(a[3], encoding="utf-8") as fh:
            changed = json.load(fh)
        new, left = undo(text, changed)
        print("UNDO %d lines back, %d left%s" % (len(changed) - len(left), len(left), (": " + " | ".join(left[:3])) if left else ""))
    with open(a[2], "w", encoding="utf-8") as fh:
        fh.write(new)
    return 3 if a[0] == "undo" and left else 0                   # 3: some lines were changed by somebody else since


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
