

# ================================================================ S1156 (S641, 07-Dec-2026; F-2045; his 'final' 06:30 on mock-up PNCwouyFAvxCNPejNUpBmE):
# THE RENEWALS ROWS ARE THE ONE RECORD OF A VEHICLE PAPER'S DATE. paper_rows -- read by Darpan's Kaagaz ki yaad, his owner page, the
# jobs card and the vehicle check -- now answers from the Renewals rows through veh_papers.py (the Scan App's own functions). His
# owner page shows the dates read only, each with "Open ›" to the vehicle's page; the typed dates stay below as history; until he has
# answered it, his one-time join page (/finance/monthjobs/owner/papers) is offered at the top. Darpan's Aaj-ka-kaam line asks
# /finance/monthjobs/kaagaz/api/open. Renewals unreadable: NO date shown (never the typed dates), a red line on both pages, the count
# door answers {ok:false} (Darpan's line shows the door fault, never 'nothing due'), and the log says so.
import json as _json_s1156
import sys as _sys_s1156

_s1156_paper_rows_was = paper_rows                                     # kept for reference only; never called (the typed dates are history)


def _s1156_fault(set_to=None):
    """This request's Renewals fault (flask.g -- never shared across requests/threads; sticky within one request). Outside a request: None."""
    from flask import g as _g, has_request_context as _hrc                 # noqa: PLC0415
    if not _hrc():
        return None
    if set_to:
        _g.s1156_fault = set_to
    return getattr(_g, "s1156_fault", None)


def paper_rows(con, today):                                            # noqa: F811 -- S1156
    try:
        import veh_papers as _vp                                       # noqa: PLC0415
        return _vp.paper_rows(con, today, vehicles, PAPERS, strict=True)
    except Exception as _ex:                                           # noqa: BLE001 -- no date shown, said on the page and in the log
        _s1156_fault(str(_ex)[:160] or "fault")
        print("month_jobs S1156: the Renewals list not read, no paper date shown: %s" % _ex, file=_sys_s1156.stderr)
        return [dict(vehicle=v, paper=k, hi=hi, en=en, cur=None, expiry=None, remind=None, due=False, gone=False, renewal_id=None, vkey=None)
                for v in vehicles(con) for k, hi, en in PAPERS]


S1156_FAULT_HTML = ("<div class='card' style='border-color:#8c2f2f;color:#8c2f2f'><b>The Renewals list could not be read just now</b> — no paper "
                    "date is shown. Open again in a minute; if it stays, tell Claude.</div>")


@bp.route(BASE + "/kaagaz/api/open")
def s1156_kaagaz_open():
    """Darpan's Aaj-ka-kaam line: how many papers wait to be renewed (the Renewals rows' own reminder days)."""
    u, _lang = _user("maker", "checker")
    if u is None:
        return _json_resp({"ok": False}, 403)
    con = _db()
    _ensure(con)
    rows = paper_rows(con, _today())
    if _s1156_fault():
        return _json_resp({"ok": False, "err": "the Renewals list not read"})
    due = [r for r in rows if r["due"]]
    n = len(due)
    text = ("Kaagaz ki yaad: %d kaagaz khatm ho rahe hain" % n) if n else "Kaagaz ki yaad: koi kaagaz khatm nahin ho raha"
    return _json_resp({"ok": True, "open": n, "text": text})


def _json_resp(obj, code=200):
    from flask import Response                                         # noqa: PLC0415
    r = Response(_json_s1156.dumps(obj), status=code, mimetype="application/json")
    r.headers["Cache-Control"] = "no-store"
    return r


@bp.route(BASE + "/owner/papers", methods=["GET", "POST"])
def s1156_join():
    u = _owner()
    if u is None:
        return _denied("hi")
    con = _db()
    _ensure(con)
    import veh_papers as _vp                                           # noqa: PLC0415
    msg = ""
    if request.method == "POST":
        try:
            _vp.apply(con, vehicles, PAPERS, request.form.get("vkey") or "", request.form.get("kind") or "", request.form.get("decision") or "",
                      _who(u), _stamp())
            return redirect(BASE + ("/owner" if request.form.get("decision") == "done" else "/owner/papers"))
        except Exception as ex:                                        # noqa: BLE001 -- said on the page, nothing half-done
            msg = str(ex)[:160]
    out = ["<p class='mut'><a class='back' href='%s/owner'>← Monthly jobs</a></p><h2 class='pt'>One record for the vehicle papers</h2>" % BASE]
    try:
        m = _vp.join_model(con, vehicles, PAPERS)
    except Exception as ex:                                            # noqa: BLE001 -- the page says it, never a 500
        print("month_jobs S1156 join: %s" % ex, file=_sys_s1156.stderr)
        return _shell("Vehicle papers", "".join(out) + S1156_FAULT_HTML, "en")
    if msg:
        out.append("<div class='card' style='border-color:#8c2f2f;color:#8c2f2f'>Not saved: %s</div>" % _esc(msg))
    if m["done"]:
        out.append("<div class='card'><p>Done — the Renewals list is the record. Monthly jobs, Darpan's Kaagaz ki yaad and your month view read it.</p></div>")
        return _shell("Vehicle papers", "".join(out), "en")
    out.append("<p class='sm'>Today the dates live in two places: the ones you typed on 1 Nov (Monthly jobs) and the Renewals list (the 08:42 "
               "mail, the vehicle pages). From now on the <b>Renewals list is the only record</b>. Answer each row once; the typed dates stay as history.</p>")

    def btn(it, decision, word, primary=False):
        return ("<form method='post' style='display:inline'><input type='hidden' name='vkey' value='%s'><input type='hidden' name='kind' value='%s'>"
                "<input type='hidden' name='decision' value='%s'><button class='mini'%s>%s</button></form>"
                % (_esc(it["vkey"]), _esc(it["kind"]), decision, " style='background:#0B5F5F;color:#fff'" if primary else "", _esc(word)))

    def ans(it):
        return {"keep": "Renewals kept ✓", "use": "your date put on Renewals ✓", "add": "added to Renewals ✓",
                "leave": "left off for now ✓"}.get(it["answer"], "")
    rows = []
    for it in m["A"]:
        act = ans(it) or (btn(it, "keep", "Keep Renewals", True) + " " + btn(it, "use", "Use %s" % dmy(it["old"])))
        rows.append("<tr><td><b>%s</b> · %s</td><td>%s%s</td><td>%s</td><td>%s</td></tr>"
                    % (_esc(it["name"]), it["paper"], dmy(it["old"]), " · expired" if it["old"] < _today().isoformat() else "", dmy(it["new"]), act))
    out.append("<div class='card'><b>A · Dates that differ — check against the paper (%d)</b><table class='grid'><thead><tr><th>Paper</th>"
               "<th>Typed 1 Nov</th><th>Renewals list</th><th></th></tr></thead><tbody>%s</tbody></table>"
               "<p class='sm'>\"Use\" saves your date on the Renewals row as a correction (the Scan App's own Save the date).</p></div>"
               % (len(m["A"]), "".join(rows) or "<tr><td colspan=4>None.</td></tr>"))
    rows = []
    for it in m["B"]:
        rows.append("<tr><td><b>%s</b> · %s</td><td>%s</td><td>%s</td></tr>" % (_esc(it["name"]), it["paper"], dmy(it["old"]), ans(it) or (btn(it, "add", "Add to Renewals", True) + " " + btn(it, "leave", "Leave it off"))))
    for it in m["N"]:
        rows.append("<tr><td><b>%s</b> · %s</td><td class='amb'>%s</td><td>%s</td></tr>"
                    % (_esc(it["name"]), it["paper"], "this vehicle is not on the Renewals vehicle list" if it.get("unknown") else "no date anywhere",
                       "tell Claude" if it.get("unknown") else "stays open — Add it here on the vehicle's page when you have the paper"))
    out.append("<div class='card'><b>B · Not on the Renewals list yet (%d)</b><table class='grid'><thead><tr><th>Paper</th><th>Your typed date</th>"
               "<th></th></tr></thead><tbody>%s</tbody></table></div>" % (len(m["B"]) + len(m["N"]), "".join(rows) or "<tr><td colspan=3>None.</td></tr>"))
    out.append("<div class='card'><b>C · Already the same (%d) ✓</b><p class='sm'>%s</p></div>"
               % (len(m["C"]), " · ".join("%s %s %s" % (_esc(it["name"]), it["paper"], dmy(it["new"])) for it in m["C"]) or "—"))
    left = sum(1 for it in m["A"] + m["B"] if it["answer"] is None)
    if left:
        out.append("<p class='sm'>%d row%s still to answer; then <b>Done</b> appears here.</p>" % (left, "" if left == 1 else "s"))
    else:
        out.append("<form method='post'><input type='hidden' name='decision' value='done'><button class='mini' style='background:#0B5F5F;color:#fff;"
                   "padding:10px 16px'>Done — the Renewals list is the record</button></form>")
    return _shell("Vehicle papers", "".join(out), "en")


S1156_RE_FORM = re.compile(r"<form method='post' action='%s/owner/paper' class='pd'><input type='hidden' name='vehicle_id' value='(\d+)'>.*?</form>"
                           % re.escape(BASE), re.S)
S1156_RE_INTRO = re.compile(r"<p class='sm'>On Darpan's list and yours:.*?the old one is kept below\.</p>", re.S)
S1156_RE_LEAD = re.compile(r"<label class='ld'>(?:Pollution|Insurance|RC) <input class='tx sm2' name='lead_(\w+)_n' value='(\d+)' inputmode='numeric'>"
                           r"<select name='lead_\w+_u'>(.*?)</select> before</label>", re.S)


def _s1156_owner_html(html, con):
    try:
        import veh_papers as _vp                                       # noqa: PLC0415
        vk = {v["id"]: _vp.vkey_of(v["name"]) for v in vehicles(con, active_only=False)}
        done = _vp.answers(con).get(("_all", "_all")) is not None
    except Exception:                                                  # noqa: BLE001
        return html

    def open_link(mo):
        k = vk.get(int(mo.group(1)))
        return ("<a class='mini' href='/scanapp/rm/vehicles/%s'>Open ›</a>" % k) if k else ""

    def lead_hidden(mo):
        unit = "months" if "value='months' selected" in mo.group(3) else "days"
        return "<input type='hidden' name='lead_%s_n' value='%s'><input type='hidden' name='lead_%s_u' value='%s'>" % (mo.group(1), mo.group(2), mo.group(1), unit)
    intro = ("<p class='sm'>Read from the <b>Renewals list</b> — the one record. To change a date or add a paper, open the vehicle. Darpan is "
             "told by each Renewals row's own reminder (PUC 7 · insurance 30 · RC 45 days by rule). The dates typed here before stay below as history.</p>")
    if not done:
        intro = ("<p><a class='mini' style='background:#0B5F5F;color:#fff;padding:8px 12px' href='%s/owner/papers'>One record for the vehicle papers — "
                 "answer once ›</a></p>" % BASE) + intro
    if _s1156_fault():
        intro = S1156_FAULT_HTML + intro
    html = S1156_RE_FORM.sub(open_link, html)
    html = S1156_RE_INTRO.sub(lambda _m: intro, html, count=1)
    html = html.replace("<summary class='sm'>Paper date history</summary>", "<summary class='sm'>Typed dates (history, no longer read)</summary>", 1)
    html = S1156_RE_LEAD.sub(lead_hidden, html)
    return html


S1156_FAULT_HI = ("<div class='card' style='border-color:#8c2f2f;color:#8c2f2f'><b>Renewals list abhi nahin padhi ja saki</b> — koi tareekh "
                  "nahin dikh rahi. Thodi der baad kholiye; phir bhi aisa ho to Dr Manoj ko bataiye.</div>")


def _s1156_hub_html(html):
    """Darpan's hub: on a fault his Kaagaz card never says 'nothing ending' with a green chip."""
    if not _s1156_fault():
        return html
    i = html.find("<div class='sec'>KAAGAZ KI YAAD</div>")
    if i < 0:
        return html
    tail = html[i:].replace("abhi koi kaagaz khatm nahin ho raha", "Renewals list abhi nahin padhi ja saki — tareekh nahin dikh rahi", 1)
    tail = tail.replace("<span class='chip done'>Ho gaya</span>", "<span class='chip due'>Dekhiye</span>", 1)
    return html[:i] + tail


def _s1156_gaadi_html(html):
    return html.replace("<h2", S1156_FAULT_HI + "<h2", 1) if _s1156_fault() else html


def _s1156_kaagaz_html(html):
    if _s1156_fault():
        html = html.replace("<h2", "<div class='card' style='border-color:#8c2f2f;color:#8c2f2f'><b>Renewals list abhi nahin padhi ja saki</b> — "
                            "koi tareekh nahin dikh rahi. Thodi der baad kholiye; phir bhi aisa ho to Dr Manoj ko bataiye.</div><h2", 1)
    html = html.replace("<p class='mut'>Tareekh sirf Dr Manoj likhte hain.</p>",
                        "<p class='mut'>Tareekh sirf Dr Manoj likhte hain — Renewals list par (gaadi ke page par). Yahan sirf dikhta hai.</p>", 1)
    return html.replace("Darpan sees this until you enter the new date on your page.", "Darpan sees this until the new date is on the Renewals list (the vehicle's page).")


_s1156_init_was = init


def init(app, db_getter, require_fn, audit_fn=None, unit="medical"):  # noqa: F811 -- S1156
    """Mount only; touches no database (F-303). S1156: this module's own init, then its two pages' words."""
    out = _s1156_init_was(app, db_getter, require_fn, audit_fn, unit)
    try:
        for ep, fix in (("month_jobs.owner_page", "owner"), ("month_jobs.kaagaz_page", "kaagaz"), ("month_jobs.hub", "hub"), ("month_jobs.gaadi_page", "gaadi")):
            vf = app.view_functions.get(ep)
            if vf is None:
                raise RuntimeError("%s not found" % ep)

            def wrapped(*a, _vf=vf, _fix=fix, **k):
                r = _vf(*a, **k)
                try:
                    def fx(t):
                        if _fix == "owner":
                            return _s1156_owner_html(t, _db())
                        return {"kaagaz": _s1156_kaagaz_html, "hub": _s1156_hub_html, "gaadi": _s1156_gaadi_html}[_fix](t)
                    if isinstance(r, str):
                        return fx(r)
                    if getattr(r, "status_code", 0) == 200 and "html" in (getattr(r, "mimetype", "") or ""):
                        r.set_data(fx(r.get_data(as_text=True)))
                except Exception as _ex:                               # noqa: BLE001 -- the page as it was
                    print("month_jobs S1156 page words: %s" % _ex, file=_sys_s1156.stderr)
                return r
            wrapped.__name__ = vf.__name__
            app.view_functions[ep] = wrapped
        print("month_jobs vehicle papers S1156", file=_sys_s1156.stderr)
    except Exception as _ex_s1156:                                     # noqa: BLE001
        print("month_jobs vehicle papers NOT S1156: %s" % _ex_s1156, file=_sys_s1156.stderr)
    return out
