# ====================================================================================================== S1228_RM_UPKEEP_LOGS
# His words 08:42 IST 12-Dec-2026 on the R&M page's Recurring upkeep (https://followup.dr-manoj.in/scanapp/rm?view=list#rmupkeep):
# "it also doesn't show scooty dec job done and 9th January due". The scooty's December service sits on its Service log (S1213:
# a log's 'next due'), which the portal tile (S1226) and the Vehicles page read but Recurring upkeep did not. Now:
#   Recurring upkeep (the list view)   a second table under the R&M repeat jobs -- 'From the machines' service logs': each machine
#        whose newest log names a next due: the service, the machine, last done, next due (overdue marked), done by, and 'Log the
#        next one' (opens that machine on the R&M page, its '+ Log a service' there). The count in the heading includes them.
#   The R&M page                        'Needs attention' lists a service-log due within 30 days ('Upkeep due 09-01 . Scooty ...');
#        the Recurring upkeep tile counts them and shows the earliest next date.
# Same people as before (Shavez never sees Dr MK's own machines). Read only: nothing stored. Re-bound at load (F-2038): MAIN_TPL by two
# counted replacements (an anchor not found once = the section as it was, said in the log), _ctx (one name added) and s1221_model.
# Nothing above this line changes.
K19 = "S1228"


def s1228_log_upkeep(db, owner):
    """[{aid, name, what, last, due, by, href}] -- each visible machine whose newest log naming a next due names one; earliest first."""
    ms = dict(machines(db, owner))
    out = []
    try:
        aids = [r[0] for r in db.execute("SELECT DISTINCT asset_id FROM service_logs WHERE asset_id IS NOT NULL")]
    except sqlite3.Error:
        return out
    for aid in aids:
        if aid not in ms:
            continue
        logs = _s1213_logs(db, aid)
        s, d = _s1213_log_due(logs)
        if not d:
            continue
        out.append({"aid": aid, "name": ms[aid], "what": _s1213_log_what(s), "last": max((r["log_date"] or "") for r in logs), "due": d,
                    "by": (s["done_by"] or "").strip(), "href": url_for("s1059_rm") + "?machine=%d" % aid})
    out.sort(key=lambda x: (x["due"], x["name"]))
    return out


S1228_EDITS = (
    ('<section id=rmupkeep><div class=gh><h3>Recurring upkeep ({{up|length}})</h3>',
     '{% set lu = s1228_lu() %}<section id=rmupkeep><div class=gh><h3>Recurring upkeep ({{up|length + lu|length}})</h3>'),
    ('{% else %}<p class=muted style="margin:10px 16px">None yet. Set “Repeat every N months” on a job card.</p>{% endif %}',
     '{% elif not lu %}<p class=muted style="margin:10px 16px">None yet. Set “Repeat every N months” on a job card.</p>{% endif %}'
     '{% if lu %}<div class=gh style="margin-top:12px"><h3 style="font-size:15px">From the machines’ service logs ({{lu|length}})</h3>'
     '<span class=sub>a Service-log entry’s “next due” · log the next one and its date moves forward</span></div>'
     '<div class=scroll><table><tr><th>Service</th><th>Machine</th><th>Last done</th><th>Next due</th><th>Done by</th><th></th></tr>'
     '{% for x in lu %}<tr><td>{{x.what}}</td><td>{{x.name}}</td><td>{{dmy(x.last)}}</td><td><b>{{dmy(x.due)}}</b>{% if x.due < today %} '
     '<span class="bdg amber">overdue</span>{% endif %}</td><td>{{x.by or \'—\'}}</td>'
     '<td style="text-align:right"><a class=btn href="{{x.href}}">Log the next one</a></td></tr>{% endfor %}</table></div>{% endif %}'),
)
S1228_PLACED = all(MAIN_TPL.count(a) == 1 for a, _b in S1228_EDITS)
if S1228_PLACED:
    for _a, _b in S1228_EDITS:
        MAIN_TPL = MAIN_TPL.replace(_a, _b)
else:
    print("S1228 upkeep from the service logs NOT placed: an anchor of the R&M list view was not found once", file=sys.stderr)

_ctx_pre1228 = _ctx


def _ctx():
    c = _ctx_pre1228()

    def lu():
        try:
            return s1228_log_upkeep(AR.get_db(), _owner())
        except Exception as ex:                                      # noqa: BLE001 -- the section as it was, and said
            print("S1228 service-log upkeep: %s" % ex, file=sys.stderr)
            return []
    c["s1228_lu"] = lu
    return c


_s1221_model_pre1228 = s1221_model


def s1221_model(db, owner):
    """S1221's model, with the machines' service-log next-due dates in Needs attention (within 30 days) and the Recurring upkeep tile."""
    m = _s1221_model_pre1228(db, owner)
    try:
        lu = s1228_log_upkeep(db, owner)
        t = _today()
        soon = (t + datetime.timedelta(days=30)).isoformat()
        due = [x for x in lu if x["due"] <= soon]
        for x in due:
            m["need"].append({"text": "Upkeep %s %s · %s — %s (service log)" % ("overdue since" if x["due"] < t.isoformat() else "due",
                                                                                        dmy(x["due"])[:5], x["name"], x["what"]),
                              "href": x["href"], "act": "log the next one"})
        if due and "upkeep due" not in (m.get("need_sub") or ""):
            m["need_sub"] = " · ".join([b for b in [m.get("need_sub") or ""] if b] + ["upkeep due %s" % dmy(due[0]["due"])[:5]])
        if lu:
            up = upkeep(db, owner, jobs(db, owner))
            m["up_n"] = len(up) + len(lu)
            m["up_next"] = dmy(min([u["due"] for u in up[:1]] + [lu[0]["due"]]))[:5]
    except Exception as ex:                                          # noqa: BLE001 -- the page as it was, and said
        print("S1228 needs attention: %s" % ex, file=sys.stderr)
    return m


# ==================================================================================================== S1228 end


