#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_expense.py -- S1746_NK_REAL_EXPENSES (NK Pathology, session 829, 30-Dec-2026; D1768). His words, 30-Dec-2026: the reagents come from the scanned NK bills,
not from a fixed figure; bills still missing will be scanned soon; "add a miscellaneous expenses section which can be filled manually".

  month_bills(R, ym)   the lab's scanned bills of a month as rows for expense_feed.py (the one writer of expense_month): reagents, advertisements, any other
  misc(con, ym)        what he typed by hand for a month, as one row for the same table
  section(...)         the expense section of NK's My revenue page: the SAME lines as on Net profit (group_revenue.lines), then the net after expenses
  api()                POST /finance/lab/month/expense, his login only: type a miscellaneous expense, take it back, mark a month's bills as complete, read the bills now

WHICH BILLS. The Scan App's pathology lane, by the Scan App's own rules (expense_doors.lane_rows): live papers, no duplicate, no joined page, no receipt or
statement, a challan only when it is final; the month by its own MONTH_OF, read out of clinic_papers.py so that there is one rule. The lane's total is set beside the
door's own; when the two differ the month says so. assets.db is opened read-only.
ONCE ONLY. A paper that is already on a line of its own is left out and named: the waste company's bill (Biomedical waste), a machine's AMC (spread over its year).
What was bought for the DTH lab stands apart with that lab's lines.
A MONTH THAT IS NOT COMPLETE IS SAID (basis 'part'): a supplier who bills nearly every month has none in it, or a paper has no amount. He can mark it complete."""
import ast
import datetime as dt
import html
import json
import os
import re
import sqlite3

import expense_feed as F

KIT = "S1746_NK_REAL_EXPENSES"
ASSETS = os.environ.get("LAB_ASSETS_DB") or "/root/assetapp/assets.db"
PAPERS = os.environ.get("LAB_CLINIC_PAPERS") or "/root/assetapp/clinic_papers.py"
SRC, TYPED = "the scanned bills of NK Pathology", "typed by you on My revenue"
OFTEN = 4                                                                  # a supplier with bills in so many months is expected in every month
KINDS = (("ads", r"shivam comm|amar ujala|advert|newspaper|wanted"), ("waste", r"envirad|medical waste|biomedical"), ("amc", r"m[eé]rieux|\bamc\b|annual maintenance"),
         ("stationery", r"stationer"), ("reag", r"aastha|gaurav|prachi|reagent|\bkits?\b|strips?\b|vial|\btubes?\b|control|calibrat|diluent|cartridge|serum|media\b"))
MACHINE = re.compile(r"\bmachine\b|analy[sz]er", re.I)
esc = lambda x: html.escape(str(x if x is not None else ""), quote=True)   # noqa: E731
_M = {"at": None, "sql": ""}


# ------------------------------------------------------------------------------------------------- the scanned bills
def month_of():
    """The Scan App's own SQL for the month of a paper (clinic_papers.MONTH_OF), read out of its file: only the plain assignments it is made of are run."""
    at = os.stat(PAPERS).st_mtime_ns
    if _M["at"] != at:
        with open(PAPERS, encoding="utf-8") as fh:
            tree = ast.parse(fh.read())
        ns = {"__builtins__": {}}
        for x in tree.body:
            if isinstance(x, ast.Assign) and len(x.targets) == 1 and isinstance(x.targets[0], ast.Name) and re.match(r"^[A-Z0-9_]+$", x.targets[0].id) and not any(isinstance(y, (ast.Call, ast.Attribute)) for y in ast.walk(x.value)):
                try:
                    exec(compile(ast.Module([x], []), "clinic_papers", "exec"), ns)                                                     # noqa: S102 -- constants only: no call, no attribute, no builtins
                except Exception:                                          # noqa: BLE001 -- a constant made of something else: not needed here
                    continue
                if x.targets[0].id == "MONTH_OF":
                    break
        if not isinstance(ns.get("MONTH_OF"), str):
            raise RuntimeError("the Scan App's month rule could not be read")
        _M.update(at=at, sql=ns["MONTH_OF"])
    return _M["sql"]


def kind_of(vendor, items):
    """(what a bill is for, True when it bought a machine)."""
    v, t = str(vendor or "").lower(), " ".join(items).lower()
    machine = bool(items) and bool(MACHINE.search(items[0]))
    for k, rx in KINDS:
        if re.search(rx, v):
            return ("machine" if machine else k), machine
    for k, rx in KINDS:
        if re.search(rx, t):
            return ("machine" if machine else k), machine
    return ("machine" if machine else "other"), machine


def who(v):
    w = re.sub(r"[^A-Za-z ]", "", str(v or "")).split()
    return " ".join(x.capitalize() for x in w[:1]) or "No name"


def open_bills():
    a = sqlite3.connect("file:%s?mode=ro" % ASSETS, uri=True, timeout=15)
    a.row_factory = sqlite3.Row
    return a


def bills(a):
    """Every paper of the lane that counts: [{ym, vendor, kind, p or None, id}], and the papers with no amount that may still become a bill."""
    mo = month_of()
    live = "b.status<>'rejected' AND b.dup_of IS NULL AND b.page_of IS NULL"
    held = set(r[0] for r in a.execute("SELECT bill_id FROM rm_job_paper WHERE COALESCE(voided_at,'')=''"))
    held |= set(r[0] for r in a.execute("SELECT bill_id FROM assets WHERE bill_id IS NOT NULL AND COALESCE(kind,'Asset')<>'Consumable' AND COALESCE(category,'')<>'Document / Licence'"))
    items = {}
    for i, n in a.execute("SELECT bill_id, item_name FROM bill_items ORDER BY id"):
        items.setdefault(i, []).append(str(n or ""))
    out, blank = [], []
    for r in a.execute("SELECT b.id, b.vendor, b.total_amount, COALESCE(b.doc_kind,'bill') dk, COALESCE(b.challan_state,'') cs, " + mo + " ym FROM bills b WHERE b.lane='lab_purchase' AND " + live + " ORDER BY b.id"):
        if r["id"] in held or r["dk"] in ("receipt", "statement", "credit_note"):
            continue
        k, _m = kind_of(r["vendor"], items.get(r["id"], []))
        x = dict(id=r["id"], ym=r["ym"], vendor=who(r["vendor"]), kind=k, p=None if r["total_amount"] is None else int(round(float(r["total_amount"]) * 100)))
        if r["dk"] == "challan" and r["cs"] != "final":
            if x["p"] is None and k != "stationery":
                blank.append(x)
            continue
        out.append(x)
        if x["p"] is None and k != "stationery":
            blank.append(x)
    for r in a.execute("SELECT b.id, b.total_amount, h.vendor, h.id hid, " + mo + " ym FROM credit_note c JOIN bills b ON b.id=c.cn_bill_id AND COALESCE(b.created_at,'')=c.cn_created_at JOIN bills h ON h.id=c.against_bill_id "
                       "AND COALESCE(h.created_at,'')=c.against_created_at WHERE c.voided_at='' AND b.doc_kind='credit_note' AND " + live + " AND h.status<>'rejected' AND h.dup_of IS NULL AND h.lane='lab_purchase'"):
        if r["hid"] not in held and r["total_amount"] is not None:
            out.append(dict(id=r["id"], ym=r["ym"], vendor=who(r["vendor"]), kind=kind_of(r["vendor"], items.get(r["hid"], []))[0], p=-abs(int(round(float(r["total_amount"]) * 100)))))
    return out, blank


def regular(B):
    """The reagent suppliers who bill nearly every month."""
    by = {}
    for x in B:
        if x["kind"] == "reag" and x["p"]:
            by.setdefault(x["vendor"], set()).add(x["ym"])
    return sorted(v for v, ms in by.items() if len(ms) >= OFTEN)


def marked(con, m):
    try:
        return con.execute("SELECT 1 FROM lab_expense_entry WHERE kind='complete' AND ym=? AND gone_at IS NULL LIMIT 1", (m,)).fetchone() is not None
    except sqlite3.OperationalError:
        return False


def month_bills(R, m):
    """expense_feed's source 'lab_bills'."""
    got = getattr(R, "_lab_bills", None)
    if got is None:
        a = open_bills()
        try:
            got = R._lab_bills = bills(a)
        finally:
            a.close()
    B, blank = got
    mine = [x for x in B if x["ym"] == m and x["p"] is not None]
    tot = lambda *k: sum(x["p"] for x in mine if x["kind"] in k)           # noqa: E731
    reag = [x for x in mine if x["kind"] == "reag"]
    by = {}
    for x in reag:
        by[x["vendor"]] = by.get(x["vendor"], 0) + x["p"]
    said, miss, run, done = [" · ".join("%s %s" % (v, F._rs(p)) for v, p in sorted(by.items()))] if by else [], [], m == F.today().isoformat()[:7], marked(R.con, m)
    no = [v for v in regular(B) if v not in by]
    if no:
        miss.append("no bill of %s" % " or ".join(no))
    n = sum(1 for x in blank if x["ym"] == m)
    if n:
        miss.append("%d paper%s with no amount" % (n, "" if n == 1 else "s"))
    door = R.scan("/papers/api/lanes", m)
    if door is not None:                                                   # the lane's own total, by the Scan App itself
        d = next((int(x["paid_p"] or 0) + int(x["unpaid_p"] or 0) for x in door["lanes"] if x["lane"] == "pathology" and x["unit"] == "lab"), 0)
        s = sum(x["p"] for x in mine)
        if min(abs(d - s), abs(d - s + tot("stationery"))) > 100:
            miss.append("the Scan App counts ₹ %s for the lab, this reading ₹ %s" % (F._rs(d), F._rs(s)))
            done = False
    if done:
        basis, amount = "feed", tot("reag")
        said.append("you marked this month's bills as complete")
    elif not reag:
        basis, amount = "wait", None
        miss = (["no reagent bill is scanned for this month yet"] + [x for x in miss if not x.startswith("no bill of")])
    else:
        basis, amount = "part" if miss or run else "feed", tot("reag")
    if miss and not done:
        said.append(("INCOMPLETE: " if reag else "") + ", ".join(miss))
    elif run and reag and not done:
        said.append("the month is still running")
    out = [F.row("lab", "reag", "Reagents, kits and consumables", amount, basis, SRC, " · ".join(said)[:215])]
    for k, h, nm in (("ads", "bills_ads", "Advertisements for staff"), ("other", "bills_other", "Other scanned bills of the lab")):
        if any(x["kind"] == k for x in mine):
            out.append(F.row("lab", h, nm, tot(k), "feed", SRC, " · ".join("%s %s" % (x["vendor"], F._rs(x["p"])) for x in mine if x["kind"] == k)[:215]))
    if tot("machine"):
        out.append(F.row("dth", "bills_machine", "Machine bought, scanned bill", tot("machine"), "apart", SRC, " · ".join("%s %s" % (x["vendor"], F._rs(x["p"])) for x in mine if x["kind"] == "machine")[:215]))
    return out


# ------------------------------------------------------------------------------------------------- what he types by hand
def typed(con, m):
    try:
        return [dict(id=r[0], what=r[1], p=int(r[2]), at=r[3]) for r in con.execute("SELECT id, what, amount_p, at FROM lab_expense_entry WHERE kind='misc' AND ym=? AND gone_at IS NULL ORDER BY id", (m,))]
    except sqlite3.OperationalError:
        return []


def misc(R, m):
    """expense_feed's source 'lab_misc'."""
    xs = typed(R.con, m)
    return [F.row("lab", "misc", "Miscellaneous, typed by hand", sum(x["p"] for x in xs), "feed", TYPED, " · ".join("%s %s" % (x["what"], F._rs(x["p"])) for x in xs)[:215] or "nothing typed for this month")]


def act(con, u, j):
    """One tap -> (what went wrong or '', the months to read again, the sources)."""
    now, cur = F.now().strftime("%Y-%m-%d %H:%M:%S"), F.today().isoformat()[:7]
    if j.get("read"):
        return "", None, ("lab_bills",)
    if "drop" in j:
        r = con.execute("SELECT ym FROM lab_expense_entry WHERE id=? AND kind='misc' AND gone_at IS NULL", (int(j["drop"]) if str(j["drop"]).isdigit() else 0,)).fetchone()
        if not r:
            return "This line is not there any more. Open the page again.", None, ()
        con.execute("UPDATE lab_expense_entry SET gone_at=?, gone_by=? WHERE id=?", (now, u, int(j["drop"])))
        return "", [r[0]], ("lab_misc",)
    m = str(j.get("m") or "")
    if not re.match(r"^20\d\d-(0[1-9]|1[0-2])$", m) or not F.START <= m <= cur:
        return "This month is not right. Open the page again.", None, ()
    if "complete" in j:
        if str(j["complete"]) == "1":
            if m == cur:
                return "The month is still running.", None, ()
            if not marked(con, m):
                con.execute("INSERT INTO lab_expense_entry (ym, kind, what, amount_p, who, at) VALUES (?, 'complete', '', 0, ?, ?)", (m, u, now))
        else:
            con.execute("UPDATE lab_expense_entry SET gone_at=?, gone_by=? WHERE ym=? AND kind='complete' AND gone_at IS NULL", (now, u, m))
        return "", [m], ("lab_bills",)
    what = re.sub(r"\s+", " ", str(j.get("what") or "")).strip()[:80]
    if len(what) < 2:
        return "Please type what it was for.", None, ()
    try:
        p = int(round(float(str(j.get("amount") or "").replace(",", "").replace("₹", "").strip()) * 100))
    except (ValueError, OverflowError):
        return "Please type the rupees as a number.", None, ()
    if not 0 < p <= 500000000:
        return "Please type the rupees as a number.", None, ()
    con.execute("INSERT INTO lab_expense_entry (ym, kind, what, amount_p, who, at) VALUES (?, 'misc', ?, ?, ?, ?)", (m, what, p, u, now))
    return "", [m], ("lab_misc",)


def api():
    from flask import jsonify, request                                     # noqa: PLC0415
    import lab_staff as LS                                                 # noqa: PLC0415
    u = LS.user()
    j = request.get_json(silent=True) if request.is_json else None
    if not isinstance(j, dict):
        return jsonify(ok=False, error="JSON only"), 415
    if not LS.is_owner(u):
        return jsonify(ok=False, error="Only Dr Manoj can do this."), 403
    c = F.connect()
    try:
        F.ensure(c)
        bad, ms, src = act(c, u, j)
    finally:
        c.close()
    if bad:
        return jsonify(ok=False, error=bad), 400
    d = F.read_all("NK, %s" % u, only=src, ms=ms, wait=10)
    if not d.get("ok") or d.get("failed"):
        return jsonify(ok=False, error="Kept, but the expense table could not be refreshed just now. It is read again tonight." if not j.get("read") else "The bills could not be read just now."), 503
    return jsonify(ok=True)


# ------------------------------------------------------------------------------------------------- the section on My revenue
JS = ("<script>function ex(b,el){var s=document.getElementById('exsay');if(el)el.disabled=true;s.className='sm';s.textContent='Saving…';fetch('/finance/lab/month/expense',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify(b)})"
      ".then(function(r){return r.json()}).then(function(j){if(j.ok)location.reload();else{if(el)el.disabled=false;s.textContent=j.error||'Not saved.';s.className='bad'}}).catch(function(){if(el)el.disabled=false;s.textContent='No connection. Not saved.';s.className='bad'})}</script>")


def section(LM, m, net, own):
    """(html, the net after expenses or None). LM = lab_month, whose table() and inr() draw it; the lines are Net profit's own."""
    import group_revenue as G                                              # noqa: PLC0415 -- one list of lines for both pages
    con = sqlite3.connect("file:%s?mode=ro" % F.DB, uri=True, timeout=20)
    try:
        L, xs, done, last = G.lines("lab", F.month_rows(con, m)), typed(con, m), marked(con, m), F.last_run(con)
    finally:
        con.close()
    run = m == F.today().isoformat()[:7]
    h = "<section id=expenses><h2>4 · Expenses of the month%s</h2>" % (", so far" if run else "")
    if not L:
        return h + "<div class=bad>The expenses have not been read yet.</div></section>", None
    word = {"feed": "", "std": "your set figure", "wait": "<b class=bad>to come</b>", "part": "<b class=bad>incomplete</b>"}
    rows = [("", [esc(x["name"]) + ("<div class=sm>%s</div>" % esc(x["note"]) if x["note"] else ""), word.get(x["basis"], ""), "—" if x["p"] is None else LM.inr(x["p"] / 100.0)]) for x in L]
    exp = sum(x["p"] for x in L if x["p"] is not None) / 100.0
    short = [x["name"].split(":")[0].split(" — ")[0] for x in L if x["p"] is None or x["basis"] == "part"]
    h += LM.table(["Expense", "", ">₹"], rows + [("to", ["Expenses" + (" so far" if run or short else ""), "", LM.inr(exp)])])
    if short:
        h += "<div class=bad role=status>Not final: %s. The net below will come down when the rest is in.</div>" % esc(", ".join(short))
    h += "<div class=sm>The same lines and figures as on Net profit. Scanned bills are read every night%s.</div>" % (", last on %s" % esc(last["at"][:16]) if last else "")
    if own:
        ask = any(x["key"] == "reag" and x["basis"] in ("part", "wait") for x in L)
        h += "<div class='f np'><button class=b onclick='ex({read:1},this)'>Read the scanned bills now</button>%s</div>" % (
            "<button class=b onclick=\"ex({m:'%s',complete:0},this)\">Not complete after all</button>" % m if done else "<button class=b onclick=\"ex({m:'%s',complete:1},this)\">All bills of this month are scanned</button>" % m if ask and not run else "")
        h += "<h2>Miscellaneous expenses, typed by hand</h2>"
        if xs:
            h += LM.table(["What for", ">₹", ""], [("", [esc(x["what"]), LM.inr(x["p"] / 100.0), "<button class='b np' onclick='ex({drop:%d},this)'>Remove</button>" % x["id"]]) for x in xs])
        h += ("<div class='f np'><label>What for<input id=exw maxlength=80></label><label>Amount ₹<input id=exa inputmode=decimal style='width:130px'></label><button class='b g' onclick=\"ex({m:'%s',what:document.getElementById('exw').value,amount:document.getElementById('exa').value},this)\">Add to %s</button></div>"
              % (m, esc(LM.name(m)))) + "<div id=exsay role=status class=sm></div>" + JS
    h += "</section>"
    after = round(net - exp, 2)
    h += "<section class=z><h2>5 · Net profit of the lab%s</h2>%s<div class=sm>Work done in the month less the expenses of the same month.</div></section>" % (
        ", so far" if run or short else "", LM.two([("", "Net revenue, by work done", LM.inr(net)), ("", "less expenses", "− " + LM.inr(exp)), ("to", "Net profit", LM.inr(after))]))
    return h, after


if __name__ == "__main__":                                                 # reads only: every paper of the lane, what it was taken for
    a_ = open_bills()
    B_, k_ = bills(a_)
    for x_ in sorted(B_, key=lambda z: (z["ym"] or "", z["id"])):
        print(json.dumps(x_, ensure_ascii=False))
    print("no amount:", [(x_["id"], x_["ym"], x_["vendor"]) for x_ in k_], "regular:", regular(B_), dt.date.today())
