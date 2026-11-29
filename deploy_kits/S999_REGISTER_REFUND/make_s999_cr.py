# make_s999 part 1: clinic_register.py + clinic_money.py
R = []

R.append(("clinic_register.py", '''           "ALTER TABLE clinic_register_day ADD COLUMN dress_card_p INTEGER NOT NULL DEFAULT 0"]
''', '''           "ALTER TABLE clinic_register_day ADD COLUMN dress_card_p INTEGER NOT NULL DEFAULT 0",
           # S999 (D1109 screen 2): the register's own refund line -- the cash given back, as the book writes it
           "ALTER TABLE clinic_register_day ADD COLUMN refund_cash_p INTEGER NOT NULL DEFAULT 0",
           "ALTER TABLE clinic_register_day ADD COLUMN refund_line INTEGER NOT NULL DEFAULT 0"]
'''))

R.append(("clinic_register.py", '''def register_row(con, d):
''', '''# --- S999 begin: kit S999_REGISTER_REFUND (session S561, 29-Nov-2026; D1109 screen 2 of the six, FINAL). ---------------------
# THE OWNER, 28/29-Nov-2026 13:10-13:42 IST: the register is entered as written in the book -- what was TAKEN, and on its own
# line what was GIVEN BACK ("Cash wapas diye") -- instead of staff netting a refund in their head. Yesterday's desk entries
# (S998's Refund at the parchi desk) are shown beside the line as one question; a refund in the register with no desk entry,
# or a desk entry missing from the register, becomes one card for Shavez (day_check). The match is gross minus refunds on
# both sides. Every refund is paid in cash: it comes off the cash in the drawer; the UPI figure stays as it came in.
# A day saved with the line carries refund_line=1 and its cells are GROSS; a day saved before it (refund_line 0) is NET and
# is read exactly as before -- nothing already written changes meaning. REGREFUND=0 stops offering the line on new entries.
S999 = "S999.1"
S999_FROM = "2026-11-29"                         # the desk's own refunds began on 29-Nov (S998); no older day gets the line


def s999_on():
    import os as _os                             # noqa: PLC0415
    return _os.environ.get("REGREFUND", "1") != "0"


def s999_gross(reg):
    """True when the day was saved with its refund line: the cells are as taken, the line holds the cash given back."""
    if reg is None:
        return False
    try:
        return int(reg["refund_line"] or 0) == 1
    except (IndexError, KeyError, TypeError, ValueError):
        return False


def refund_p(reg):
    """The register's 'Cash wapas diye' of a gross day, in paise; 0 for a day written net."""
    if not s999_gross(reg):
        return 0
    try:
        return int(reg["refund_cash_p"] or 0)
    except (IndexError, KeyError, TypeError, ValueError):
        return 0


def s999_offered(con, d, reg):
    """The line is offered on a day from S999_FROM that is not entered yet, or was saved with it -- a day saved net keeps its
    shape (re-saving it never turns its net cells into gross ones)."""
    if s999_gross(reg):                          # review: a day saved with the line keeps it, whatever the switch says
        return True
    return s999_on() and str(d) >= S999_FROM and reg is None


def _s999_paid(pm):
    pm = (pm or "").strip().lower()
    if not pm:
        return ""
    return "cash" if "cash" in pm else ("card" if "card" in pm else "upi")


def _s999_whole(con, s):
    """{cons|xray|proc: paise} a whole refund gave back: the slip's paid lines, as the desk reads them (desk_money.slip_lines);
    the slip's own lines (rate - chhoot) or the usual fee when the desk module is not beside this file."""
    heads = {}
    try:
        import desk_money as _dmn                # noqa: PLC0415
        for x in _dmn.slip_lines(con, s):
            sec = {"consult": "cons", "xray": "xray"}.get(x["head"], "proc")
            heads[sec] = heads.get(sec, 0) + int(x["paid_p"] or 0)
        return heads
    except Exception:                            # noqa: BLE001
        heads = {}
    try:
        if s["series"] == "opd":
            import slip_log as _sl               # noqa: PLC0415
            return {"cons": int(_sl.usual_fee(con, s["day"]) or 0)}
        for it in con.execute("SELECT kind, price_p, discount_p FROM slip_item WHERE slip_id=?", (s["id"],)):
            sec = "xray" if it["kind"] == "xray" else "proc"
            heads[sec] = heads.get(sec, 0) + max(0, int(it["price_p"] or 0) - int(it["discount_p"] or 0))
    except Exception:                            # noqa: BLE001
        pass
    return heads


def desk_refunds(con, d):
    """The cash given back ON day d -- the money's own day, whatever the slip's day: every whole refund (slip_adjust's radd
    'returned', pending or approved) and every part given back (a discount row marked refund_t 'cash'). Read only.
    [{id, slip_id, slip_no, series, name, paid, amount_p, heads {cons|xray|proc: paise}, whole, state}]; [] when unread."""
    q = ("SELECT a.*, s.series, s.slip_no, s.name_seen, s.no_id_name, s.paid_mode, s.day AS sday FROM slip_adjust a "
         "JOIN slip s ON s.id=a.slip_id WHERE substr(a.made_at,1,10)=? AND a.state IN ('pending','approved') AND "
         "((a.kind='cancel' AND a.cancel_how='returned') OR (a.kind='discount' AND a.refund_t='cash')) ORDER BY a.id")
    try:
        rows = [dict(r) for r in con.execute(q, (d,))]
    except Exception:                            # noqa: BLE001 -- no refund_t column (before S962): the whole refunds alone
        try:
            rows = [dict(r) for r in con.execute(q.replace(" OR (a.kind='discount' AND a.refund_t='cash')", ""), (d,))]
        except Exception:                        # noqa: BLE001
            return []
    out, seen = [], set()
    for a in rows:
        whole = a["kind"] == "cancel"
        if whole:
            if a["slip_id"] in seen:
                continue
            seen.add(a["slip_id"])
            try:
                s = dict(con.execute("SELECT * FROM slip WHERE id=?", (a["slip_id"],)).fetchone())
            except Exception:                    # noqa: BLE001
                continue
            heads = _s999_whole(con, s)
        else:
            sec = "cons"
            if a.get("item_id") is not None:
                try:
                    k = con.execute("SELECT kind FROM slip_item WHERE id=?", (a["item_id"],)).fetchone()
                    sec = "xray" if (k is not None and k[0] == "xray") else "proc"
                except Exception:                # noqa: BLE001
                    sec = "proc"
            heads = {sec: int(a.get("amount_p") or 0)}
        out.append(dict(id=a["id"], slip_id=a["slip_id"], slip_no=a.get("slip_no"), series=a.get("series") or "",
                        name=(a.get("name_seen") or a.get("no_id_name") or "").strip(), paid=_s999_paid(a.get("paid_mode")),
                        amount_p=sum(heads.values()), heads=heads, whole=whole, state=a["state"]))
    return out


def net_row(con, d, reg=None):
    """The day as the register used to be written -- NET of the cash given back -- for the pages that read it that way
    (clinic_money's match and the owner's console line). The line comes off the cash of the heads the desk gave back on,
    then off whatever cash is written; a day saved without the line is returned as it is."""
    reg = register_row(con, d) if reg is None else reg
    if reg is None or not s999_gross(reg):
        return reg
    out = dict(reg)
    left = refund_p(reg)
    if left <= 0:
        return out
    want = {}
    for r in desk_refunds(con, d):
        for sec, p in r["heads"].items():
            want[sec] = want.get(sec, 0) + int(p or 0)
    for pass_ in (0, 1):
        for sec in (("cons", "xray", "proc") if pass_ == 0 else ("cons", "xray", "proc", "dress")):
            k = "%s_cash_p" % sec
            have = max(0, int(out.get(k) or 0))
            take = min(left, have, want.get(sec, 0)) if pass_ == 0 else min(left, have)
            out[k] = int(out.get(k) or 0) - take
            left -= take
            if pass_ == 0:
                want[sec] = want.get(sec, 0) - take
    if left > 0:                                 # more given back than the cash written: the day's total stays exact
        out["cons_cash_p"] = int(out.get("cons_cash_p") or 0) - left
    return out


def _s999_was(before):
    return {"refund_cash_p": refund_p(before)} if s999_gross(before) else {}


def _s999_form_html(con, d, reg):
    """The 'Cash wapas diye' line under the boxes, the desk's entries of the day as one question, and the day's sum."""
    if not s999_offered(con, d, reg):
        return ""
    w = refund_p(reg) if reg is not None else 0
    v = "" if not w else "%d" % int(round(w / 100.0))
    out = ["<div class='s999' style='border-top:1px solid #E3E7ED;margin-top:12px;padding-top:10px'>"
           "<label for='refund_cash_p' style='font-weight:600;color:#6B3F00'>&#8617; Cash wapas diye "
           "<span class='hint'>(register mein likha refund)</span></label><br>"
           "<input id='refund_cash_p' name='refund_cash_p' value='%s' inputmode='numeric' pattern='[0-9]*' autocomplete='off' "
           "class='amt' style='max-width:160px;border:2px solid #8A5200;background:#FFF9F0'>"
           "<input type='hidden' name='refund_line' value='1'>" % _esc(v)]
    rows = desk_refunds(con, d)
    if rows:
        tot = sum(r["amount_p"] for r in rows)
        what = " ; ".join("Parchi %s &middot; %s &middot; &#8377; %s cash wapas%s%s" % (
            _esc(r["slip_no"]), _esc(r["name"]) if r["name"] else "&mdash;", _r(r["amount_p"]), " (UPI se liya tha)" if r["paid"] == "upi" else "",
            "" if r["state"] == "approved" else " &mdash; Sir ki manzoori baaki") for r in rows)
        out.append("<div style='background:#FFF4E5;border-radius:10px;padding:10px;margin-top:8px;color:#6B3F00'>"
                   "Desk par likha gaya: <b>%s</b> &mdash; register mein bhi yahi hai?<br>"
                   "<button type='button' class='btn' style='margin-top:8px;min-height:44px' "
                   "onclick=\\"document.getElementById('refund_cash_p').value='%d';document.getElementById('s999no').style.display='none'\\">"
                   "Haan, &#8377; %s likha hai</button> "
                   "<button type='button' class='btn' style='margin-top:8px;min-height:44px' "
                   "onclick=\\"document.getElementById('s999no').style.display='block'\\">Register mein nahi hai</button>"
                   "<div id='s999no' style='display:none;margin-top:6px'>Theek hai &mdash; register mein jo likha hai wahi bhariye. "
                   "Fark ho to Shavez ko ek card jaayega.</div></div>"
                   % (what, int(round(tot / 100.0)), _r(tot)))
    if reg is not None and s999_gross(reg):
        g = sum(int(reg[f] or 0) for f in FIELDS)
        c = sum(int(reg["%s_cash_p" % sec] or 0) for sec, _ in SECTIONS)
        u = sum(int(reg["%s_upi_p" % sec] or 0) for sec, _ in SECTIONS)
        out.append("<p class='mut' style='margin-top:8px'>Register &#8377; %s &minus; wapas &#8377; %s = <b>&#8377; %s</b><br>"
                   "Galle mein cash: &#8377; %s &minus; &#8377; %s = <b>&#8377; %s</b> &middot; UPI &#8377; %s (jaisa aaya)</p>"
                   % (_r(g), _r(w), _r(g - w), _r(c), _r(w), _r(c - w), _r(u)))
    out.append("</div>")
    return "".join(out)
# --- S999 end ---


def register_row(con, d):
'''))

R.append(("clinic_register.py", '''    phy = physio_row(con, d)
    if phy is not None:
        total += phy["cash_p"]
    return total
''', '''    phy = physio_row(con, d)
    if phy is not None:
        total += phy["cash_p"]
    total -= refund_p(reg)                       # S999: the cash given back leaves the drawer (UPI stays as it came in)
    return total
'''))

R.append(("clinic_register.py", '''            for f in FIELDS + PHYSIO_FIELDS:
                p, e = _paise(request.form.get(f))
                if e:
                    bad.append("%s — %s" % (f.replace("_p", "").replace("_", " "), e))
                else:
                    vals[f] = p
''', '''            for f in FIELDS + PHYSIO_FIELDS:
                p, e = _paise(request.form.get(f))
                if e:
                    bad.append("%s — %s" % (f.replace("_p", "").replace("_", " "), e))
                else:
                    vals[f] = p
            _s999_val = 0                                                     # S999: the "Cash wapas diye" line
            _s999_take = request.form.get("refund_line") == "1" and s999_offered(con, date, register_row(con, date))
            if _s999_take:
                p, e = _paise(request.form.get("refund_cash_p"))
                if e:
                    bad.append("Cash wapas diye — %s" % e)
                else:
                    _s999_val = p
'''))

R.append(("clinic_register.py", '''                pb = physio_row(con, date)
''', '''                if _s999_take:                                                # S999: written with the day, in the same commit
                    con.execute("UPDATE clinic_register_day SET refund_cash_p=?, refund_line=1 WHERE business_date=?",
                                (_s999_val, date))
                pb = physio_row(con, date)
'''))

R.append(("clinic_register.py", '''                               before=({k: before[k] for k in FIELDS}
                                       if before is not None else None),
                               after=vals, who=who)''', '''                               before=(dict({k: before[k] for k in FIELDS}, **_s999_was(before))
                                       if before is not None else None),
                               after=(dict(vals, refund_cash_p=_s999_val) if _s999_take else vals), who=who)'''))

R.append(("clinic_register.py", '''          %s</tbody></table>
        <p><label class="mut" for="note">Note (optional)</label><br>''', '''          %s</tbody></table>
        %s
        <p><label class="mut" for="note">Note (optional)</label><br>'''))

R.append(("clinic_register.py", '''"".join(rows), phys,''', '''"".join(rows), phys, _s999_form_html(con, date, reg),'''))

R.append(("clinic_money.py", '''def _register(con, d):
    if not _table(con, "clinic_register_day"):
        return None
    return con.execute("SELECT * FROM clinic_register_day WHERE business_date=?", (d,)).fetchone()
''', '''def _register(con, d):
    if not _table(con, "clinic_register_day"):
        return None
    row = con.execute("SELECT * FROM clinic_register_day WHERE business_date=?", (d,)).fetchone()
    try:                                         # S999 (D1109 screen 2): a day written with its own refund line is read NET here,
        import clinic_register                   # noqa: PLC0415  as the register was always written for this match
        return clinic_register.net_row(con, d, row)
    except Exception:                            # noqa: BLE001 -- the match stands on the row as it is
        return row
'''))

R.append(("clinic_register.py", '''before={k: before[k] for k in FIELDS}, after=None, who=who)''',
          '''before=dict({k: before[k] for k in FIELDS}, **_s999_was(before)), after=None, who=who)'''))
