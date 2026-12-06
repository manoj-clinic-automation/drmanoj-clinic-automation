

# ====================================================================================================== S1141_RENEWAL_MAIL_TABLE
# V5 of S624_VEHICLES_RENEWALS_PLAN (mock-up v2 FINAL, "Morning renewal mail"). api/due also returns `html`: one table -- Status ·
# What · Expires · Open · Done? -- every link complete. Open: the vehicle's own page when the row names one of the vehicles (rm_vehicle's
# words, read only), else the Renewals list; Done ✓: that row's Done box (#s1130x<id>). Below it the two addresses, and nothing else.
# The Janitor (Renewal_Nag.gs) sends it as htmlBody; the text, the subject and the cadence are unchanged -- the text stays the fallback.
K_MAIL = "S1141"
PUBLIC = "https://followup.dr-manoj.in/scanapp"


def _mail_vehicle(db, r):
    """(vkey, name) of the vehicle the row names, or None. rm.py's own table, read only; absent -> None."""
    try:
        rows = db.execute("SELECT vkey, name, words FROM rm_vehicle WHERE active=1 ORDER BY sort, id").fetchall()
    except sqlite3.Error:
        return None
    t = "%s %s" % (r["what"] or "", r["note"] or "")
    for v in rows:
        try:
            if v["words"] and re.search(v["words"], t, re.I):
                return v["vkey"], v["name"]
        except re.error:
            continue
    return None


def mail_html(db, items, on=None):
    """The 08:42 mail as a table (inline styles only: a mail reader keeps no <style>). '' when there is nothing."""
    on = on or today()
    if not items:
        return ""
    td = "padding:8px 10px;border:1px solid #dfe3ea;text-align:left;font-size:14px"
    rows = []
    for x in items:
        d, rem = int(x["days"]), int(x["remind_days"])
        st = state_of(d, rem)
        word = ("%d day%s over" % (-d, "" if d == -1 else "s")) if d < 0 else ("today" if d == 0 else "%d day%s" % (d, "" if d == 1 else "s"))
        if st == "red":
            bg, word = "#fdecec", '<b style="color:#8a0016">%s</b>' % esc(word)
        elif st == "amber":
            bg, word = "#fff4e5", '<b style="color:#8a4b00">%s</b>' % esc(word)
        else:
            bg, word = "#ffffff", esc(word)
        r = {"what": x["what"], "note": x.get("note") or ""}
        veh = _mail_vehicle(db, r)
        if veh:
            opn = '<a href="%s/rm/vehicles/%s">%s</a>' % (PUBLIC, esc(veh[0]), esc(veh[1]))
        else:
            opn = '<a href="%s/renewals">Renewals</a>' % PUBLIC
        done = '<a href="%s/renewals?all=1#s1130x%d">Done ✓</a>' % (PUBLIC, int(x["id"]))
        what = esc(x["what"]) + ((" …%s" % esc(x["last4"])) if x.get("last4") else "")
        rows.append('<tr style="background:%s"><td style="%s">%s</td><td style="%s">%s</td><td style="%s">%s</td><td style="%s">%s</td>'
                    '<td style="%s">%s</td></tr>' % (bg, td, word, td, what, td, esc(dmy(x["expires_on"])), td, opn, td, done))
    head = "".join('<th style="%s;background:#eef1f5">%s</th>' % (td, h) for h in ("Status", "What", "Expires", "Open", "Done?"))
    return ('<div style="font-family:Arial,Helvetica,sans-serif;color:#1d2430">'
            '<table style="border-collapse:collapse;width:100%%;max-width:900px"><tr>%s</tr>%s</table>'
            '<p style="font-size:14px;margin:14px 0 0">All renewals: <a href="%s/renewals">%s/renewals</a> · Vehicles: '
            '<a href="%s/rm/vehicles">%s/rm/vehicles</a></p></div>'
            % (head, "".join(rows), PUBLIC, PUBLIC, PUBLIC, PUBLIC))


