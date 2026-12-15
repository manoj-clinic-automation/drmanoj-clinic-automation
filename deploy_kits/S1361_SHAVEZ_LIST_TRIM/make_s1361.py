#!/usr/bin/env python3
"""make_s1361.py <dir with the live files> <out dir> -- S1361: exact, once-only edits on the live bytes (pins in TO_PINS.md5)."""
import json, os, sys
F, T = sys.argv[1], sys.argv[2]
def edit(name, pairs, tail=None):
    s = open(os.path.join(F, name), encoding="utf-8").read()
    for a, b in pairs:
        if s.count(a) != 1:
            sys.exit("!! %s: %d hits for %r" % (name, s.count(a), a[:80]))
        s = s.replace(a, b)
    open(os.path.join(T, name), "w", encoding="utf-8", newline="\n").write(s)

OFF = lambda i, hi, en, when: ("{'id': '%s',\n             'hi': %s,\n             'en': %s,\n             'when': '%s',\n             'on': True," % (i, hi, en, when))
def off(block, why):
    return block, block.replace("'on': True,", "'on': False,                                   # S1361: %s" % why)
edit("aaj_seed.py", [
 off("'en': 'Checks the day reception has matched. His check closes the day.',\n             'when': 'first',\n             'on': True,", "the day check took this over (S641)"),
 off("'en': \"Reception's missed Docterz reports, shown to Shavez as a reminder.\",\n             'when': 'first',\n             'on': True,", "reception's own job; its own alert"),
 off("'en': \"X-ray photos with no patient yet, and lab reports that came with no blood slip -- one queue on his PC.\",\n             'when': 'first',\n             'on': True,", "the red Check karein bar is on every page of his"),
 ("{'id': 'shavez.week_cheque_register', 'hi': 'Cheque register check kijiye', 'en': 'Cheque register checked.', 'when': 'week', 'on': True, 'opens': ''},\n",
  "{'id': 'shavez.week_cheque_register', 'hi': 'Cheque register check kijiye', 'en': 'Cheque register checked.', 'when': 'week', 'on': True, 'opens': 'Vendor payments'},\n"),
 ("            {'id': 'shavez.week_purchase_orders',\n             'hi': 'Purchase orders dekhiye: kaun se gaye, kaun se aaye, kaun se der se',\n             'en': 'Purchase orders reviewed: sent, arrived, late.',\n"
  "             'when': 'week',\n             'on': True,\n             'opens': 'Purchase orders'},\n"
  "            {'id': 'shavez.week_slip_audit',\n             'hi': 'Parchi ki haftewar jaanch padhiye, khule sawaal niptaiye',\n             'en': 'Weekly slip audit read, open questions cleared.',\n"
  "             'when': 'week',\n             'on': True,\n             'opens': 'OPD & X-ray/Proc Slips'},\n",
  "            # S1361 (15-Dec-2026, the owner's 'Suggestions are ok' 11:12): the weekly 'purchase orders' and 'slip audit' ticks left the list\n"),
 ("'hi': 'Mahine ki do report nikaliye: Stock valuation aur Stock expiry (1 se 7 tareekh)',\n             'en': '1st to 7th: Stock valuation and Stock expiry as on the last day of the month before.',",
  "'hi': 'Mahine ki Stock valuation report nikaliye (1 se 7 tareekh)',\n             'en': '1st to 7th: Stock valuation as on the last day of the month before.',   # S1361: Stock expiry retired (D822)"),
])
edit("aaj_duties.json", [
 ('   "hi": "Cheque register check kiya",\n   "en": "Shavez: cheque register checked (weekly)",\n   "tile": null,\n   "door": null\n',
  '   "hi": "Cheque register check kiya",\n   "en": "Shavez: cheque register checked (weekly)",\n   "tile": "Vendor payments",\n   "door": "/finance/purchase/page/pay"\n'),
 ('  {\n   "id": "shavez.week_purchase_orders",\n   "person": "shavez",\n   "kind": "tick",\n   "period": "week",\n   "group": "week",\n'
  '   "hi": "Purchase orders dekhe: kaun se gaye, kaun se aaye, kaun se der se",\n   "en": "Shavez: purchase orders reviewed (weekly)",\n   "tile": "Purchase orders",\n   "door": "/finance/porders"\n  },\n'
  '  {\n   "id": "shavez.week_slip_audit",\n   "person": "shavez",\n   "kind": "tick",\n   "period": "week",\n   "group": "week",\n'
  '   "hi": "Parchi ki haftewar jaanch padhi, khule sawaal nipta diye",\n   "en": "Shavez: weekly slip audit read, open exceptions cleared",\n   "tile": "OPD & X-ray/Proc Slips",\n   "door": "/finance/slips"\n  },\n', ''),
])
json.load(open(os.path.join(T, "aaj_duties.json"), encoding="utf-8"))
edit("morning_entry.py", [
 ("def render_strip(m):\n", '''def after_days(day, at):
    """S1361: how many days after its own morning a line was filled (0 = the same day)."""
    try:
        return max(0, (dt.date.fromisoformat(str(at)[:10]) - dt.date.fromisoformat(str(day)[:10])).days)
    except (TypeError, ValueError):
        return 0


def filled_late(con, today, back=7, recent=2):
    """S1361 (the owner, 15-Dec-2026 11:12): who answered mornings of an EARLIER day in the last `recent` days, for his console.
    -> [(name, n, first morning, last morning, filled day, from, to)]"""
    t = dt.date.fromisoformat(str(today)[:10])
    lo, since = (t - dt.timedelta(days=back + 7)).isoformat(), (t - dt.timedelta(days=recent - 1)).isoformat()
    out = {}
    for day, _ln, who, at in con.execute("SELECT day, line, by_whom, at FROM morning_answer WHERE answer='nahi' AND day >= ? AND substr(at,1,10) >= ? "
                                         "AND substr(at,1,10) > day ORDER BY at", (lo, since)):
        out.setdefault((str(at)[:10], who), []).append((str(day), hm(at)))
    return [(name_of(w), len(v), min(x[0] for x in v), max(x[0] for x in v), f, min(x[1] for x in v), max(x[1] for x in v)) for (f, w), v in sorted(out.items(), reverse=True)]


def render_strip(m):
'''),
 ("            st, _at = m.cell(key, d, live, mk)\n            h.append(\"<td class=c-%s><a href='/finance/subah/day/%s'>%s</a></td>\" % (st, d.isoformat(), CELL[st]))",
  "            st, _at = m.cell(key, d, live, mk)\n            _n = after_days(d.isoformat(), _at) if st == \"late\" else 0    # S1361: filled after its own day\n"
  "            h.append(\"<td class=c-%s><a href='/finance/subah/day/%s'>%s</a></td>\" % (\"miss\" if _n else st, d.isoformat(), (\"+%dd\" % _n) if _n else CELL[st]))"),
 ("✓ on time · late = done after its time · ✗ missed", "✓ on time · late = done after its time · +3d = filled 3 days later · ✗ missed"),
 ("                 % (esc(r[\"en\"]), r[\"state\"], esc(word[r[\"state\"]]), (\" \" + esc(hm(r[\"at\"]))) if r[\"at\"] else \"\", esc(r[\"what\"])))",
  "                 % (esc(r[\"en\"]), \"miss\" if after_days(day, r[\"at\"]) else r[\"state\"],\n"
  "                    (\"filled late — %s\" % esc(dmw(str(r[\"at\"])[:10]))) if after_days(day, r[\"at\"]) else esc(word[r[\"state\"]]),\n"
  "                    (\" \" + esc(hm(r[\"at\"]))) if r[\"at\"] else \"\", esc(r[\"what\"])))"),
])
edit("month_read.py", [
 ('who="each a question for Shavez" if unpaid else "",\n                   who_href=P["aaj"] % "shavez" if unpaid else None,',
  'who="for your information — nobody is asked; the day check settles the money, and the open ones are on Slips not in Docterz" if unpaid else "",   # S1361\n                   who_href="/finance/clinic/not-in-docterz" if unpaid else None,'),
])
edit("owner_console.py", [
 ('# ---- S1278 end ---------------------------------------------------------------------------------------------------------------------------\n',
  '''# ---- S1278 end ---------------------------------------------------------------------------------------------------------------------------
# ---- S1361 (the parent, S712, 15-Dec-2026; his 11:12): a morning entry answered "nothing happened" after its own day is said here, by name
_sec_work_before_s1361 = sec_work


def sec_work(con, cx):                                   # noqa: F811 -- S1361
    r = _sec_work_before_s1361(con, cx)
    try:
        import morning_entry as ME                                   # noqa: PLC0415
        add = []
        for name, n, d0, d1, f, h0, h1 in ME.filled_late(con, cx["today"]):
            days = dmy(d0) if d0 == d1 else "%s to %s" % (dmy(d0), dmy(d1))
            add.append(L("w", "Morning entries filled late: %s answered %d old line%s (%s) as 'nothing happened'" % (name, n, "" if n == 1 else "s", days),
                         who="all on %s, %s" % (dmy(f), h0 if h0 == h1 else "%s to %s" % (h0, h1)), href="/finance/subah/strip", link="Morning entries"))
        return dict(r, lines=list(r.get("lines") or []) + add) if add else r
    except Exception as e:                                           # noqa: BLE001 -- the section as it was
        print("S1361 filled late: %r" % (e,), file=sys.stderr)
        return r


ORDER = tuple((k, sec_work if k == "work" else f) for k, f in ORDER)
# ---- S1361 end ---------------------------------------------------------------------------------------------------------------------------
'''),
])
print("made")
