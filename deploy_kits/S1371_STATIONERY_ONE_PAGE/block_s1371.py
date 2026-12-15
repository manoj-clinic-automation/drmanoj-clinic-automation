

# ============================================================================================== S1371_STATIONERY_ONE_PAGE
# S1371 (Scan App S713, 15-Dec-2026). The owner's words 15:58, 16:34, 16:42 and his 'build' 16:53 IST on mock-up v10 (canvas
# WqiLTYFAqp3btu5QHHM8Xg). Re-bound here as every block above; nothing above is edited.
#  1 ONE PAGE /stationery: four buttons on top, the Issue / Order side panel beside the list, every section folded. Regular stationery
#    (issue and order) . Printed and numbered (order) . This month's issues . Orders . Who uses what . Count . Variety . Received .
#    Settings. Each old part is the old page's own (S1356's cuts). /stationery?view=old as before.
#  2 ISSUES, two views: BY ISSUE (one place on one day = one issue, its lines under it) and BY ITEM (the item, its dates and places).
#    Void = a second tap on the same button (no dialog); voided lines in their own fold.
#  3 WHO USES WHAT (table stk_use: place . their name . our item): the place's own names come first on the issue list, the search
#    finds them, the issue keeps the name (stationery_move.use_word). A name a place uses is never added as a second item.
#    /stationery/uses -- the owner and Shavez add or remove a name (kept, never deleted).
#  4 The data step (once, undoable): his names; 'Expense copy' merged into the Anmol copy (it is the Lab's name for it).
#  5 The order page's words and the check page (the paper's photo, 'Against the order') as screens 6 and 7.
#  Switches: stationery.one_page (his page, the data step turns it ON) . stationery.one_page_staff (Shavez's, absent = OFF).
S1371 = "S1371"
VERSION = "S1371"                                                     # noqa: F811
ONE_SWITCH_S1371 = "stationery.one_page"
STAFF_SWITCH_S1371 = "stationery.one_page_staff"
SEED_KEY_S1371 = "stationery.s1371_seed"
SEED_BY_S1371 = "S1371 (his list of 15-12-2026)"
PLACE_ORDER_S1371 = ("reception", "sanjeevni", "lab", "xray", "dth", "clinic")
USES_S1371 = (("lab", "CA register", "Register 104 pages"), ("lab", "Expense copy", "Small copy Anmol 96 pages"),
              ("lab", "Lab register", "Register 192 pages"), ("reception", "OPD register", "Register 72 pages"),
              ("reception", "Lab reception register", "Register 104 pages"), ("sanjeevni", "Daily detail", "Copy Classmate 72 pages"))
MERGE_S1371 = ("Expense copy", "Small copy Anmol 96 pages")
DDL_S1371 = ("CREATE TABLE IF NOT EXISTS stk_use(id INTEGER PRIMARY KEY, place TEXT NOT NULL, item_id INTEGER NOT NULL, word TEXT NOT NULL, "
             "by_whom TEXT, at TEXT, removed_at TEXT NOT NULL DEFAULT '', removed_by TEXT NOT NULL DEFAULT '')",)
_s1371_ensure_old = ensure


def ensure(db):                                                       # noqa: F811  (S1371: re-bound -- the old ensure, then stk_use and use_word)
    _s1371_ensure_old(db)
    for d in DDL_S1371:
        try:
            db.execute(d)
        except sqlite3.OperationalError as ex:
            if "already exists" not in str(ex).lower():
                raise
    try:
        if "use_word" not in [r[1] for r in db.execute("PRAGMA table_info(stationery_move)").fetchall()]:
            db.execute("ALTER TABLE stationery_move ADD COLUMN use_word TEXT NOT NULL DEFAULT ''")
    except sqlite3.OperationalError as ex:
        if "duplicate column" not in str(ex).lower():
            raise
    db.commit()


def s1371_on(db, role=None):
    role = _role() if role is None else role
    key = ONE_SWITCH_S1371 if role == "owner" else STAFF_SWITCH_S1371
    return role in ("owner", "manager") and (_setting(db, key, "off") or "").strip().lower() == "on"


# ---------------------------------------------------------------- the names: who calls our item what
def s1371_uses(db):
    """The live names whose item is on the list: [{id, place, item_id, word}], in the places' order."""
    act = {i["id"] for i in item_rows(db, active_only=True)}
    rk = {k: n for n, k in enumerate(PLACE_ORDER_S1371)}
    out = [r for r in _s1214_rows(db, "SELECT * FROM stk_use WHERE removed_at='' ORDER BY id") if r["item_id"] in act and r["place"] in PLACE_WORD]
    return sorted(out, key=lambda r: (rk.get(r["place"], 9), r["word"].lower()))


def _s1371_single(uses):
    """{(place, item id): word} where the place has exactly ONE name for the item."""
    n = {}
    for u in uses:
        n.setdefault((u["place"], u["item_id"]), []).append(u["word"])
    return {k: v[0] for k, v in n.items() if len(v) == 1}


def _s1371_named(db, name):
    """The one active item that some place calls `name` (normalised) -- never when an active item itself has that name."""
    k = norm(name)
    if not k or any(norm(i["name"]) == k for i in item_rows(db, active_only=True)):
        return None
    hit = {u["item_id"] for u in s1371_uses(db) if norm(u["word"]) == k}
    return hit.pop() if len(hit) == 1 else None


_s1371_add_item_old = add_item
_s1371_resolve_old = resolve_product
_s1371_issue_old = issue


def add_item(db, name, unit, rate, low, who=None, paper=None):        # noqa: F811  (S1371: re-bound -- a place's name is never a second item)
    iid = _s1371_named(db, name)
    return (iid, False) if iid else _s1371_add_item_old(db, name, unit, rate, low, who, paper)


def resolve_product(db, name, unit, who, paper):                      # noqa: F811  (S1371: re-bound -- the same, for a challan's line)
    iid = _s1371_named(db, name)
    return (iid, False) if iid else _s1371_resolve_old(db, name, unit, who, paper)


def issue(db, iid, qty, place, who=None, use=None):                   # noqa: F811  (S1371: re-bound -- the issue keeps the place's name)
    it, q, before = _s1371_issue_old(db, iid, qty, place, who)
    word = use if use is not None else _s1371_single(s1371_uses(db)).get((place, iid), "")
    if word:
        db.execute("UPDATE stationery_move SET use_word=? WHERE id=(SELECT MAX(id) FROM stationery_move)", (word,))
    return it, q, before


# ---------------------------------------------------------------- the issues, two views
def _s1371_groups(rows, by, full=False):
    """Lines clubbed: by 'issue' = one place on one day; by 'item' = the item, its dates. Newest first."""
    W = lambda en, hi: _W(en, hi)                                     # noqa: E731
    day = lambda v: W("no date", "date nahi") if v["hist"] else (_dmy(v["day"]) if full else _dmy(v["day"])[:5])  # noqa: E731
    gs, order = {}, []
    for v in rows:
        k = ((v["day"] if not v["hist"] else ""), v["pk"]) if by == "issue" else (v["iid"],)
        if k not in gs:
            gs[k] = []
            order.append(k)
        gs[k].append(v)
    if by == "item":
        order.sort(key=lambda k: gs[k][0]["item"].lower())
    out = []
    for k in order:
        ls = sorted(gs[k], key=lambda v: v["id"]) if by == "issue" else gs[k]     # one issue reads in the order it was entered
        live = [v for v in ls if not v["voided"]]
        if by == "issue":
            n = len({(v["iid"], v["word"]) for v in live})
            who = []
            for v in ls:
                if v["who"] and v["who"] not in who:
                    who.append(v["who"])
            out.append({"a": "%s · %s" % (day(ls[0]), ls[0]["place"]), "b": "%d item%s" % (n, "" if n == 1 else "s"),
                        "c": ("%s %s" % (W("by", "—"), ", ".join(who))) if who and not ls[0]["hist"] else "",
                        "lines": [dict(v, l1=v["word"] or v["item"], l2=v["item"] if v["word"] else "") for v in ls]})
        else:
            n = len({v["day"] for v in live})
            t = sum(v["qty"] for v in live)
            out.append({"a": ls[0]["item"], "b": ("%s %s" % (_plain(t), ls[0]["unit"])).strip() + ("" if full else W(" this month", " is mahine")),
                        "c": W("issued on %d date%s" % (n, "" if n == 1 else "s"), "%d din issue hua" % n),
                        "lines": [dict(v, l1="%s · %s" % (day(v), v["place"]), l2=(W("as ", "") + v["word"]) if v["word"] else "") for v in ls]})
    return out


def s1371_issued(db):
    """This month's live lines, its voided ones, the earlier months and Shavez's undated sheet -- each line with the place's name."""
    ym = _ym()
    byid = {i["id"]: i for i in item_rows(db)}
    lastc = {r["item_id"]: r["t"] for r in _s1214_rows(db, "SELECT item_id, MAX(ts) AS t FROM stationery_count GROUP BY item_id")}
    single = _s1371_single(s1371_uses(db))
    now, void, old, sheet = [], [], [], []
    for x in _s1214_rows(db, "SELECT * FROM stationery_move ORDER BY day DESC, ts DESC, id DESC"):
        v = _issue_view(x, byid, lastc)
        v.update(iid=x["item_id"], pk=x["place"], word=(x.get("use_word") or "") or ("" if v["hist"] else single.get((x["place"], x["item_id"]), "")))
        (sheet if v["hist"] else old if (x["day"] or "")[:7] != ym else void if v["voided"] else now).append(v)
    return {"now": now, "void": void, "old": old, "sheet": sheet,
            "by_issue": _s1371_groups(now, "issue"), "by_item": _s1371_groups(now, "item"),
            "old_issue": _s1371_groups(old, "issue", True), "old_item": _s1371_groups(old, "item", True), "sheet_g": _s1371_groups(sheet, "issue", True)}


# ---------------------------------------------------------------- the page
WORDS_S1371 = {
    "title": ("Stationery", "Stationery"), "b_issue": ("Issue something", "Issue karo"), "b_order": ("Order", "Order"),
    "b_sets": ("Monthly sets", "Mahine ke set"), "b_recv": ("Received", "Aaya hua"),
    "reg": ("Regular stationery", "Regular stationery"), "reg_s": ("issue and order", "issue aur order"),
    "num": ("Printed and numbered", "Printed aur numbered"), "num_s": ("order only", "sirf order"),
    "iss": ("This month's issues", "Is mahine ke issue"), "ord": ("Orders", "Order"), "map": ("Who uses what", "Kaun kya maangta hai"),
    "map_s": ("each place's own names for our items", "har jagah ka apna naam"), "cnt": ("Count the main stock", "Ginti"),
    "cnt_s": ("last count", "pichhli ginti"), "vs": ("Variety Stationers", "Variety Stationers"),
    "rec": ("Received and new prints", "Aaya hua aur naye print"), "set": ("Settings", "Settings"),
    "set_s": ("the item list · the old page", ""), "by_issue": ("By issue", "Issue ke hisaab se"), "by_item": ("By item", "Item ke hisaab se"),
    "none": ("None yet.", "Abhi kuch nahi."), "void": ("Void", "Void"), "voided": ("The voided lines", "Void ki hui lines"),
    "voided_s": ("wrong lines, struck through, already out of the stock", "galat lines, kaati hui"),
    "earlier": ("Earlier months", "Pichhle mahine"), "sheet": ("Before the opening count", "Pehli ginti se pehle"),
    "sheet_s": ("Shavez's sheet, no dates; not in the stock", "Shavez ki sheet, bina date"),
    "over": ("above the stock then", "stock se zyada"), "pre": ("before the latest count", "pichhli ginti se pehle"),
    "issue": ("Issue", "Issue"), "who": ("Issued to", "Kisko issue kiya?"), "olist": ("Order list", "Order list"),
    "open_order": ("Open the order", "Order dekho"), "check": ("Check the challan", "Challan check karo"), "no_order": ("No order open.", "Koi order khula nahi."),
    "sugg": ("What is low — the suggested order", "Kya kam hai — order ka sujhav"), "see_map": ("Open the list", "List kholo"),
    "says": ("says", "kehta hai"), "we": ("we issue", "hum dete hain"), "map_l": ("Add or change a name here.", "Naam yahan jodo ya badlo."),
    "find": ("Find an item — CA register, expense copy, A4…", "Item dhoondo — CA register, expense copy, A4…"),
}
WJS_S1371 = {
    "item": ("Item", "Item"), "stock": ("In stock", "Stock"), "issue": ("Issue", "Issue"), "order": ("Order", "Order"), "nil": ("stock nil", "stock nil"),
    "less": ("less", "kam"), "more": ("more", "zyada"), "same": ("same item as above", "upar wala hi item"), "addord": ("+ Order", "+ Order"),
    "all": ("All items", "Sab item"), "all_h": ("— pick who it is for, and their own names come first", "— pehle chuno kisko dena hai, phir unke naam upar aayenge"),
    "asks": ("What {p} asks for", "{p} kya maangta hai"), "asks_h": ("— their name on top, our item under it", "— unka naam upar, hamara item neeche"),
    "other": ("Other items", "Baaki item"), "low": ("low", "kam hai"), "nomatch": ("Nothing matches.", "Kuch nahi mila."),
    "inone": ("Nothing picked yet. Tap “Issue something” and press + on an item.", "Abhi kuch nahi chuna — item ke aage + dabao."),
    "isave": ("Save the issue", "Issue save karo"), "pick": ("Choose who it is issued to", "Pehle chuno: kisko"),
    "save": ("Save — {n} to {p}", "Save karo — {n}, {p}"), "saving": ("Saving…", "Save ho raha hai…"), "bad": ("Fix the number in red", "Laal number theek karo"),
    "onone": ("Nothing yet. Press + Order on an item.", "Abhi kuch nahi — + Order dabao."), "omake": ("Make the order", "Order banao"),
    "making": ("Making the order…", "Order ban raha hai…"), "i1": ("item", "item"), "in": ("items", "item"), "books": ("books", "book"), "book1": ("book", "book"),
    "again": ("Tap again to void", "Phir se dabao — void"),
}


def _s1371_parts():
    if PARTS_S1356 is None:
        raise ValueError("S1356's parts")
    src = S1214_STOCK_TPL or STOCK_TPL
    return {"count": _s1356_cut(src, "<div class=card><b>Count</b>", "{% macro s585row", with_b=False),
            "counts": _s1356_cut(src, "<div class=card><b>Counts this month</b>", "{{flow_bottom}}", with_b=False)}


try:
    PARTS_S1371 = _s1371_parts()
except (ValueError, NameError, AttributeError, TypeError) as _ex1371:
    PARTS_S1371 = None
    print("stationery S1371: the old page could not be cut (%s) -- the page before it is served" % _ex1371, file=sys.stderr)

S1371_CSS = """<style>
main{max-width:1240px}
#s1371{font-family:system-ui,-apple-system,'Segoe UI',Roboto,sans-serif;color:#1C1C1A}
#s1371 .top{display:flex;flex-wrap:wrap;align-items:center;gap:10px;margin:0 0 16px}
#s1371 .top h1{margin:0 14px 0 0;font-size:26px;font-weight:700}
#s1371 .top .tb{display:inline-flex;align-items:center;min-height:46px;padding:0 16px;border-radius:10px;border:1px solid #CFCFC8;background:#FFFFFF;color:#1C1C1A;font-size:15px;font-weight:500;text-decoration:none;cursor:pointer}
#s1371 .top .tb.pri{padding:0 22px;border-color:#0F5F5F;background:#0F5F5F;color:#FFFFFF;font-size:16px;font-weight:700}
#s1371 .wrap{display:flex;flex-wrap:wrap;gap:16px;align-items:flex-start}
#s1371 .main{flex:999 1 620px;min-width:0;display:flex;flex-direction:column;gap:10px}
#s1371 .side{flex:1 1 320px;display:flex;flex-direction:column;gap:12px}
@media(min-width:1000px){ #s1371 .side{position:sticky;top:70px;max-width:380px}}
#s1371 details.fold{background:#FFFFFF;border:1px solid #E2E2DC;border-radius:12px;scroll-margin-top:70px}
#s1371 details.fold>summary{display:flex;flex-wrap:wrap;align-items:center;gap:4px 10px;min-height:52px;box-sizing:border-box;padding:8px 16px;font-size:14px;color:#5C5C57;cursor:pointer;list-style:none}
#s1371 details.fold>summary::-webkit-details-marker{display:none}
#s1371 details.fold>summary:before{content:'';width:8px;height:8px;margin-right:4px;border-right:2px solid #5C5C57;border-bottom:2px solid #5C5C57;transform:rotate(-45deg)}
#s1371 details.fold[open]>summary:before{transform:rotate(45deg)}
#s1371 details.fold>summary b{font-size:16px;font-weight:600;color:#1C1C1A}
#s1371 details.fold>.in{padding:0 14px 14px}
#s1371 details.fold>.in>p{margin:0;padding:0 8px;font-size:14px;color:#3A3A36}
#s1371 input.find{display:block;width:100%;max-width:none;box-sizing:border-box;min-height:44px;margin:2px 0 8px;padding:0 12px;border:1px solid #CFCFC8;border-radius:10px;font-size:16px}
#s1371 .gh{padding:10px 8px;margin-top:4px;border-radius:8px;background:#F4F4F1;font-size:14px;color:#4A4A46}#s1371 .gh.m{background:#E6F2F2}#s1371 .gh b{color:#1C1C1A}
#s1371 button,#s1371 input{font-family:inherit}
#s1371 table.t{table-layout:fixed;width:100%;min-width:540px;border-collapse:collapse;background:none;border-radius:0}
#s1371 table.t th{padding:8px;font-size:13px;font-weight:600;color:#5C5C57;background:none;border:0;border-bottom:1px solid #E2E2DC;text-align:left}
#s1371 table.t td{padding:8px;font-size:14px;border:0;border-bottom:1px solid #F0F0EA;vertical-align:middle}
#s1371 table.t .r{text-align:right}#s1371 table.t .c{text-align:center}#s1371 table.t th.i{color:#0F5F5F}#s1371 table.t th.o{color:#8A4B0B}
#s1371 .nm{font-weight:600}#s1371 .sub{font-size:13px;color:#5C5C57}#s1371 .low{font-size:12px;font-weight:600;color:#A14A06}#s1371 .no{font-size:13px;color:#6B6B66}
#s1371 .sp{display:inline-flex;align-items:center;gap:6px}
#s1371 .sp button{width:36px;height:36px;min-height:36px;padding:0;border-radius:8px;border:1px solid #CFCFC8;background:#FFFFFF;color:#1C1C1A;font-size:18px;font-weight:600;cursor:pointer}
#s1371 .sp input{width:50px;max-width:50px;min-height:36px;margin:0;padding:2px;text-align:center;font-size:15px;font-weight:700;border:1px solid transparent;border-radius:8px;background:none}
#s1371 .sp input:focus{border-color:#9DB8D4;background:#FFFFFF}#s1371 .sp input.bad{border-color:#B23A2C;background:#FDECEA}
#s1371 .sp.i .p{border-color:#0F5F5F;background:#E6F2F2;color:#0F5F5F}#s1371 .sp.i input{color:#0F5F5F}
#s1371 .sp.o .p{border-color:#C8792E;background:#FFF7ED;color:#8A4B0B}#s1371 .sp.o input{color:#8A4B0B}
#s1371 .ao{min-height:36px;padding:0 12px;border-radius:8px;border:1px solid #C8792E;background:#FFFFFF;color:#8A4B0B;font-size:13px;font-weight:600;cursor:pointer}
#s1371 .box{background:#FFFFFF;border:1px solid #E2E2DC;border-radius:14px;padding:14px;display:flex;flex-direction:column;gap:10px}
#s1371 .box.o{background:#FFF7ED;border-color:#F2D3AE}#s1371 .box h2{margin:0;font-size:16px;font-weight:700;color:#1C1C1A}#s1371 .box.o h2{color:#8A4B0B}
#s1371 .pl{display:flex;flex-wrap:wrap;gap:6px}#s1371 .pl label{position:relative;margin:0}
#s1371 .pl input{position:absolute;opacity:0;width:1px;height:1px;margin:0;padding:0}
#s1371 .pl span{display:inline-flex;align-items:center;min-height:40px;box-sizing:border-box;padding:0 13px;border-radius:999px;border:1px solid #CFCFC8;background:#FFFFFF;color:#1C1C1A;font-size:14px;font-weight:500;cursor:pointer}
#s1371 .pl input:checked+span{background:#0F5F5F;border-color:#0F5F5F;color:#FFFFFF}#s1371 .pl input:focus-visible+span{outline:2px solid #0F5F5F;outline-offset:2px}
#s1371 .ln{font-size:14px;color:#3A3A36;white-space:pre-line;overflow-wrap:anywhere}#s1371 .ln.ok{font-weight:600;color:#1E6B3A}
#s1371 .go{display:block;width:100%;min-height:46px;border:0;border-radius:12px;color:#FFFFFF;font-size:15px;font-weight:600;cursor:pointer;background:#0F5F5F}
#s1371 .go.o{background:#A85F1C}#s1371 .go:disabled{background:#5F6B6B;cursor:default}#s1371 .go.o:disabled{background:#6F655A}
#s1371 .vt{position:absolute;opacity:0;width:1px;height:1px;margin:0;padding:0}
#s1371 .seg{display:inline-flex;align-items:center;min-height:40px;margin:2px 4px 12px 0;padding:0 18px;border:1px solid #0F5F5F;border-radius:10px;background:#FFFFFF;color:#0F5F5F;font-size:14px;font-weight:600;cursor:pointer}
#s1371 #s1371vi:checked~label[for=s1371vi],#s1371 #s1371vt:checked~label[for=s1371vt]{background:#0F5F5F;color:#FFFFFF}
#s1371 .vt:focus-visible~label{outline-offset:2px}
#s1371 #s1371vi:checked~.vw.t,#s1371 #s1371vt:checked~.vw.i{display:none}
#s1371 .g{border:1px solid #E2E2DC;border-radius:10px;margin:0 0 10px}
#s1371 .g .h{display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 12px;padding:10px 12px;background:#F4F4F1;border-radius:10px 10px 0 0;font-size:13px;color:#4A4A46}
#s1371 .g .h b{font-size:15px;color:#1C1C1A}#s1371 .g .h i{font-style:normal;font-size:15px;font-weight:600;color:#0F5F5F}
#s1371 .g .l{display:flex;align-items:center;gap:12px;padding:6px 12px;border-top:1px solid #F0F0EA;font-size:14px;min-height:36px}
#s1371 .g .l .w{flex:1 1 auto;min-width:0}#s1371 .g .l .w b{font-weight:600}#s1371 .g .l .w span{color:#5C5C57}
#s1371 .g .l .q{flex:none;min-width:64px;text-align:right;font-weight:600}#s1371 .g .l form{margin:0;flex:none}
#s1371 .g .l.x .w,#s1371 .g .l.x .q{text-decoration:line-through;color:#6B6B66}
#s1371 .tag{display:inline-block;padding:1px 8px;border-radius:10px;background:#FFF3E0;color:#8A4B0B;font-size:12px;text-decoration:none}
#s1371 .vb{min-height:34px;padding:0 10px;border-radius:8px;border:1px solid #B9483A;background:#FFFFFF;color:#9B2F22;font-size:13px;font-weight:600;cursor:pointer}#s1371 .vb.arm{background:#B23A2C;color:#FFFFFF}
#s1371 details.sm{margin:4px 0 0}#s1371 details.sm>summary{min-height:40px;display:flex;align-items:center;gap:6px;padding:0 8px;cursor:pointer;color:#0F5F5F;font-size:14px;font-weight:600}#s1371 details.sm>summary span{font-weight:400;color:#5C5C57}
#s1371 .or{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:10px;padding:6px 8px;font-size:14px}
#s1371 a.ob{display:inline-flex;align-items:center;min-height:40px;padding:0 14px;border-radius:8px;border:1px solid #CFCFC8;background:#FFFFFF;color:#0F5F5F;font-size:14px;font-weight:600;text-decoration:none}#s1371 a.ob.f{border-color:#A85F1C;background:#A85F1C;color:#FFFFFF}
@media(max-width:640px){
#s1371 .side{display:contents}#s1371 .main,#s1371 .box{flex:1 1 100%;box-sizing:border-box}#s1371 .side .box:first-child{order:-1}#s1371 .side .box.o{order:1}
#s1371 table.t,#s1371 table.t tbody{display:block;min-width:0}#s1371 table.t tr{display:grid;grid-template-columns:1fr auto;gap:2px 10px;align-items:center;padding:8px 4px;border-bottom:1px solid #F0F0EA}
#s1371 table.t tr:first-child{display:none}#s1371 table.t td{display:block;padding:2px;border:0}#s1371 table.t td.c{text-align:left}#s1371 table.t td.c:last-child:not(:nth-child(3)){text-align:right}
#s1371 #s1371is:not(:disabled){position:fixed;left:10px;right:76px;bottom:12px;width:auto;z-index:65;box-shadow:0 4px 14px rgba(0,0,0,.35)}}
</style>"""

S1371_PAGE_TPL = S1371_CSS + """{% macro groups(gs, kind, can) %}{% for g in gs %}<div class=g><div class=h><b>{{g.a}}</b><i>{{g.b}}</i><span>{{g.c}}</span></div>
{% for x in g.lines %}<div class="l{{' x' if x.voided}}"><span class=w><b>{{x.l1}}</b>{% if x.l2 %} <span>{{x.l2}}</span>{% endif %}{% if x.over %} <span class=tag>{{w.over}}</span>{% endif %}{% if x.pre and not x.voided and not x.hist %} <span class=tag>{{w.pre}}</span>{% endif %}</span><span class=q>{{q(x.qty)}} {{x.unit}}</span>
{% if can and not x.voided %}<form method=post action="{{url_for('s585_void')}}"><input type=hidden name=id value="{{x.id}}"><button class=vb>{{w.void}}</button></form>{% endif %}</div>{% endfor %}</div>{% else %}<p style="margin:0 0 8px;padding:0 8px">{{w.none}}</p>{% endfor %}{% endmacro %}
<div id=s1371>
<div class=top><h1>{{w.title}}</h1><button type=button class="tb pri" data-go=reg>{{w.b_issue}}</button>{% if order_ok %}<button type=button class=tb data-go="reg num">{{w.b_order}}</button>{% endif %}
{% if u.sets %}<a class=tb href="{{u.sets}}">{{w.b_sets}}</a>{% endif %}{% if own %}<button type=button class=tb data-go=rec>{{w.b_recv}}</button>{% endif %}</div>
<form method=post action="{{url_for('s1371_save')}}" id=s1371fi autocomplete=off></form>{% if order_ok %}<form method=post action="{{url_for('s1357_make')}}" id=s1371fo autocomplete=off></form>{% endif %}
<div class=wrap><div class=main>
<details class=fold id=s1371reg{{' open' if open == 'reg'}}><summary><b>{{w.reg}}</b><span>{{w.reg_s if order_ok else w.issue}} · {{n_reg}} items{% if nil_reg %} · {{nil_reg}} nil{% endif %}</span></summary><div class=in>
<input type=search class=find id=s1371q placeholder="{{w.find}}" aria-label="{{w.find}}"><div id=s1371regb></div></div></details>
<details class=fold id=s1371num><summary><b>{{w.num}}</b><span>{{w.num_s}} · {{n_num}} items{% if low_num %} · {{low_num}} {{wjs.low}}{% endif %}</span></summary><div class=in><div id=s1371numb></div></div></details>
<details class=fold id=s1371iss><summary><b>{{w.iss}}</b><span>{{iss.by_issue|length}} issue{{'' if iss.by_issue|length == 1 else 's'}} · {{iss.now|length}} item{{'' if iss.now|length == 1 else 's'}}{% if iss.void %} · {{iss.void|length}} voided{% endif %}</span></summary><div class=in id=s585issues>
<input type=radio class=vt name=s1371v id=s1371vi checked><input type=radio class=vt name=s1371v id=s1371vt><label class=seg for=s1371vi>{{w.by_issue}}</label><label class=seg for=s1371vt>{{w.by_item}}</label>
<div class="vw i">{{groups(iss.by_issue, 'issue', own)}}</div><div class="vw t">{{groups(iss.by_item, 'item', own)}}</div>
{% if iss.void %}<details class=sm id=s1371void><summary>{{w.voided}} ({{iss.void|length}}) <span>— {{w.voided_s}}</span></summary><div class=g>{% for x in iss.void %}<div class="l x"><span class=w><b>{{dmy(x.day)[:5]}} · {{x.place}} · {{x.word or x.item}}</b>{% if x.word %} <span>{{x.item}}</span>{% endif %}</span><span class=q>{{q(x.qty)}} {{x.unit}}</span><span class=no>{{x.vby}} {{dmy(x.vat)[:5]}}</span></div>{% endfor %}</div></details>{% endif %}
{% if iss.old %}<details class=sm id=s585older><summary>{{w.earlier}} ({{iss.old_issue|length}})</summary><div>{{groups(iss.old_issue, 'issue', own)}}</div></details>
<details class=sm><summary>{{w.earlier}} · {{w.by_item}}</summary><div>{{groups(iss.old_item, 'item', own)}}</div></details>{% endif %}
{% if iss.sheet %}<details class=sm id=s585hist><summary>{{w.sheet}} ({{iss.sheet|length}}) <span>— {{w.sheet_s}}</span></summary><div>{{groups(iss.sheet_g, 'issue', own)}}</div></details>{% endif %}
</div></details>
{% if order_ok %}<details class=fold id=s1371ord><summary><b>{{w.ord}}</b><span>{{ord_s}}</span></summary><div class=in>
{% for o in orders %}<div class=or><span><b>{{o.t}}</b> · {{vendor}} · {{o.n}} · {{o.s}}</span><a class=ob href="{{o.url}}">{{w.open_order}}</a></div>{% else %}<p>{{w.no_order}}</p>{% endfor %}
{% for p in waiting %}<div class=or><span><b>{{p.stamp}}</b>{% if p.no %} · challan {{p.no}}{% endif %}{% if p.day %} · {{p.day}}{% endif %}</span><a class="ob f" href="{{p.url}}">{{w.check}} ›</a></div>{% endfor %}
{% if u.order %}<p style="margin-top:8px"><a href="{{u.order}}">{{w.sugg}} ({{low_n}}) ›</a></p>{% endif %}</div></details>{% endif %}
<details class=fold id=s1371map><summary><b>{{w.map}}</b><span>{{w.map_s}} · {{uses|length}}</span></summary><div class=in><div class=or><span>{% if uses %}{{uses[0].place_w}} {{w.says}} <b>{{uses[0].word}}</b>, {{w.we}} <b>{{uses[0].item}}</b>. {% endif %}{{w.map_l}}</span><a class=ob href="{{url_for('s1371_uses')}}">{{w.see_map}} ›</a></div></div></details>
<details class=fold id=s1371cnt><summary><b>{{w.cnt}}</b><span>{% if last_count %}{{w.cnt_s}} {{last_count}}{% endif %}</span></summary><div class=in>{{p_count}}</div></details>
{% if own %}<details class=fold id=s1371vs><summary><b>{{w.vs}}</b><span>{{b.acct_s|replace('Nothing unpaid unpaid', 'nothing unpaid')}}{% if b.st_v != 'Nothing waiting' %} · {{b.st_k}}: {{b.st_v|lower}}{% endif %}</span></summary><div class=in>{{flow_top}}{{flow_bottom}}</div></details>
<details class=fold id=s1371rec><summary><b>{{w.rec}}</b><span>{{m.recvs|length}} received · {{m.prints|length}} print{{'' if m.prints|length == 1 else 's'}}</span></summary><div class=in>{{p_recv}}</div></details>
<details class=fold id=s1371set><summary><b>{{w.set}}</b><span>{{w.set_s}}</span></summary><div class=in>{{p_set}}<p style="margin-top:10px">Opening stock, adding an item of each kind, the Lab shelf: <a href="{{u.old}}">the old full page ›</a></p></div></details>{% endif %}
</div>
<div class=side><div class=box><h2>{{w.issue}}</h2><span style="font-size:13px;font-weight:600;color:#3A3A36">{{w.who}}</span>
<div class=pl role=radiogroup aria-label="{{w.who}}">{% for k, v in places %}<label><input type=radio name=place value="{{k}}" form=s1371fi><span>{{v}}</span></label>{% endfor %}</div>
<span class="ln{{' ok' if saved}}" id=s1371il aria-live=polite>{{saved or wjs.inone}}</span><button class=go id=s1371is form=s1371fi disabled>{{wjs.isave}}</button></div>
{% if order_ok %}<div class="box o"><h2>{{w.olist}} — {{vendor}}</h2><span class=ln id=s1371ol>{{wjs.onone}}</span><button class="go o" id=s1371os form=s1371fo disabled>{{wjs.omake}}</button></div>{% endif %}</div>
</div></div>
<script>(function(){var R=document.getElementById('s1371');if(!R)return;var D={{data|tojson}},W={{wjs|tojson}};
var el=function(t,c,x){var e=document.createElement(t);if(c)e.className=c;if(x!==undefined&&x!==null)e.textContent=x;return e;},$=function(i){return document.getElementById(i);};
var S={place:'',iss:{},ord:{},bad:{},q:'',saved:!!D.saved},IT={},US={},IN={},OC={},FI=$('s1371fi'),FO=$('s1371fo');
D.reg.concat(D.num).forEach(function(r){IT[r.id]=r;});D.uses.forEach(function(x){US['u'+x.id]=x;});
function itemOf(k){return k.charAt(0)==='u'?US[k].item_id:Number(k.slice(1));}
function parse(s){s=String(s||'').replace(/,/g,'').trim();if(!s)return 0;var v=Number(s);return (isFinite(v)&&v>=0)?v:NaN;}
function sumItem(id){return Object.keys(S.iss).reduce(function(t,k){return t+(itemOf(k)===id?S.iss[k]:0);},0);}
function put(m,k,v){if(v>0)m[k]=v;else delete m[k];S.saved=false;}
function pw(){var p=D.places.filter(function(x){return x[0]===S.place;})[0];return p?p[1]:'';}
function cnt(n){return n+' '+(n===1?W.i1:W['in']);}
function fill(t,o){return t.replace('{n}',o.n||'').replace('{p}',o.p||'');}
function say(k){return k.charAt(0)==='u'?US[k].word+' ('+IT[US[k].item_id].name+')':IT[itemOf(k)].name;}
function stepper(kind,key,id){var s=el('span','sp '+kind),m=el('button','m','\\u2212'),i=el('input'),p=el('button','p','+'),M=kind==='i'?S.iss:S.ord,st=kind==='o'?(IT[id].step||1):1,nm=(kind==='i'?say(key):IT[id].name)+': '+(kind==='i'?W.issue:W.order);
m.type=p.type='button';m.setAttribute('aria-label',nm+' '+W.less);p.setAttribute('aria-label',nm+' '+W.more);i.setAttribute('aria-label',nm);i.inputMode='decimal';i.value=String(M[key]||0);
m.addEventListener('click',function(){delete S.bad[kind+key];put(M,key,(M[key]||0)-st);if(kind==='o'&&!M[key]){ordCell(id);}i.value=String(M[key]||0);i.classList.remove('bad');upd();});
p.addEventListener('click',function(){delete S.bad[kind+key];if(kind==='o'||sumItem(id)+1<=IT[id].stock+1e-9)put(M,key,(M[key]||0)+st);i.value=String(M[key]||0);i.classList.remove('bad');upd();});
i.addEventListener('focus',function(){i.select();});
i.addEventListener('input',function(){var v=parse(i.value);if(isNaN(v)){S.bad[kind+key]=1;delete M[key];}else{delete S.bad[kind+key];put(M,key,v);}i.classList.toggle('bad',isNaN(v));upd();});
s.appendChild(m);s.appendChild(i);s.appendChild(p);return s;}
function ordCell(id){var c=OC[id];if(!c)return;c.textContent='';if(S.ord[id]){c.appendChild(stepper('o',id,id));return;}
var b=el('button','ao',W.addord);b.type='button';b.setAttribute('aria-label',IT[id].name+': '+W.order);b.addEventListener('click',function(){put(S.ord,id,IT[id].step||1);ordCell(id);upd();});c.appendChild(b);}
function row(r,key,name,sub,issue,seen){var tr=el('tr'),a=el('td'),b=el('td','r'),c,d;tr.setAttribute('data-key',key);tr.setAttribute('data-item',r.id);a.appendChild(el('div','nm',name));if(sub)a.appendChild(el('div','sub',sub));b.appendChild(el('div','',r.stock_text));if(r.low&&!r.nil)b.appendChild(el('div','low',W.low));tr.appendChild(a);tr.appendChild(b);
if(issue){c=el('td','c');if(r.nil)c.appendChild(el('span','no',W.nil));else c.appendChild(stepper('i',key,r.id));tr.appendChild(c);}
if(D.order){d=el('td','c');if(seen)d.appendChild(el('span','no',W.same));else{OC[r.id]=d;ordCell(r.id);}tr.appendChild(d);}return tr;}
function table(rows,issue){var b=el('div'),t=el('table','t'),h=el('tr');b.style.overflowX='auto';[['',W.item,issue?44:58],['r',W.stock,issue?14:18],['c i',W.issue,issue?21:0],['c o',W.order,D.order?(issue?21:24):0]].forEach(function(x){if(!x[2])return;var c=el('th',x[0],x[1]);c.style.width=x[2]+'%';h.appendChild(c);});t.appendChild(h);rows.forEach(function(x){t.appendChild(x);});b.appendChild(t);return b;}
function head(t,h,m){var g=el('div','gh'+(m?' m':''));g.appendChild(el('b','',t));g.appendChild(document.createTextNode(' '+h));return g;}
function hit(){var s=Array.prototype.join.call(arguments,' ').toLowerCase();return !S.q||s.indexOf(S.q)>=0;}
function drawReg(){var B=$('s1371regb'),mine=[],rest=[],seen={},any=false;B.textContent='';D.reg.forEach(function(r){delete OC[r.id];});
if(S.place)D.uses.forEach(function(x){if(x.place!==S.place||!IT[x.item_id])return;var r=IT[x.item_id],dup=seen[r.id];seen[r.id]=seen[r.id]||0;if(hit(x.word,r.name)){mine.push(row(r,'u'+x.id,x.word,r.name,true,dup));seen[r.id]=1;}});
D.reg.forEach(function(r){if(S.place&&r.id in seen)return;var us=D.uses.filter(function(x){return x.item_id===r.id;}).map(function(x){return x.place_w+': '+x.word;}).join(' \\u00b7 ');if(hit(r.name,us))rest.push(row(r,'i'+r.id,r.name,S.place?'':us,true,false));});
if(mine.length){B.appendChild(head(fill(W.asks,{p:pw()}),W.asks_h,true));B.appendChild(table(mine,true));any=true;}
if(rest.length){B.appendChild(S.place?head(W.other,'',false):head(W.all,W.all_h,false));B.appendChild(table(rest,true));any=true;}
if(!any)B.appendChild(el('p','no',W.nomatch));}
function drawNum(){var B=$('s1371numb');B.textContent='';B.appendChild(table(D.num.map(function(r){return row(r,'n'+r.id,r.name,r.sub,false,false);}),false));}
function setPlace(p){var o={};Object.keys(S.iss).forEach(function(k){var id=itemOf(k),us=D.uses.filter(function(x){return x.place===p&&x.item_id===id;}),w=k.charAt(0)==='u'?US[k].word:'',u=us.filter(function(x){return x.word===w;})[0]||us[0],nk=u?'u'+u.id:'i'+id;o[nk]=(o[nk]||0)+S.iss[k];});S.place=p;S.iss=o;S.bad={};S.saved=false;drawReg();upd();}
function upd(){var ik=Object.keys(S.iss),ok=Object.keys(S.ord),bad=Object.keys(S.bad).length>0,L=$('s1371il'),B=$('s1371is'),s1=FI.getAttribute('data-sent');
if(!S.saved){L.className='ln';L.textContent=bad?W.bad:(ik.length?ik.map(function(k){return say(k)+' \\u2014 '+S.iss[k]+' '+(IT[itemOf(k)].unit||'');}).join('\\n'):W.inone);}
B.disabled=bad||!ik.length||!S.place||!!s1;B.textContent=s1?W.saving:(!ik.length?W.isave:(!S.place?W.pick:fill(W.save,{n:cnt(ik.length),p:pw()})));
if(FO){var s2=FO.getAttribute('data-sent'),O=$('s1371os');$('s1371ol').textContent=ok.length?ok.map(function(k){return IT[k].name+' \\u2014 '+S.ord[k]+(IT[k].book?' '+(S.ord[k]===1?W.book1:W.books):'');}).join('\\n'):W.onone;O.disabled=bad||!ok.length||!!s2;O.textContent=s2?W.making:(ok.length?W.omake+' \\u2014 '+cnt(ok.length)+' \\u203a':W.omake);}}
[[FI,'s1371is',function(){return S.iss;},function(k){return k;}],[FO,'s1371os',function(){return S.ord;},function(k){return 'o'+k;}]].forEach(function(a){var f=a[0];if(!f)return;f.addEventListener('submit',function(e){if($(a[1]).disabled||f.getAttribute('data-sent')){e.preventDefault();return;}
f.textContent='';var m=a[2]();Object.keys(m).forEach(function(k){var i=el('input');i.type='hidden';i.name=a[3](k);i.value=String(m[k]);f.appendChild(i);});f.setAttribute('data-sent','1');upd();});});
window.addEventListener('pageshow',function(e){if(e.persisted){S.iss={};S.ord={};}[FI,FO].forEach(function(f){if(f)f.removeAttribute('data-sent');});if(e.persisted){drawReg();drawNum();}upd();});
Array.prototype.forEach.call(R.querySelectorAll('input[name=place]'),function(i){i.addEventListener('change',function(){if(i.checked)setPlace(i.value);});});
$('s1371q').addEventListener('input',function(){S.q=String(this.value||'').trim().toLowerCase();drawReg();upd();});
var AL={s1214num:'s1371rec',s1214cnt:'s1371num',s1214reg:'s1371reg',s1214shelf:'s1371set',s1356month:'s1371iss',s1356acct:'s1371vs',s1356recv:'s1371rec',s1356set:'s1371set'};
function openTo(id){var e=$(AL[id]||id);if(!e||!R.contains(e))return;var d=e;while(d&&d!==R){if(d.tagName==='DETAILS')d.open=true;d=d.parentElement;}setTimeout(function(){if(e.scrollIntoView)e.scrollIntoView({block:'start'});},0);}
Array.prototype.forEach.call(R.querySelectorAll('[data-go]'),function(b){b.addEventListener('click',function(){var w=b.getAttribute('data-go').split(' ');Array.prototype.forEach.call(R.querySelectorAll('details.fold'),function(d){d.open=w.indexOf(d.id.slice(5))>=0;});var f=$('s1371'+w[0]);if(f&&f.scrollIntoView)f.scrollIntoView({block:'nearest'});});});
R.addEventListener('click',function(e){var b=e.target.closest?e.target.closest('.vb'):null;Array.prototype.forEach.call(R.querySelectorAll('.vb.arm'),function(x){if(x!==b){x.classList.remove('arm');x.textContent=x.getAttribute('data-t');}});if(!b)return;
if(!b.classList.contains('arm')){e.preventDefault();b.setAttribute('data-t',b.textContent);b.classList.add('arm');b.textContent=W.again;}else if(b.getAttribute('data-x')){e.preventDefault();}else{b.setAttribute('data-x','1');}});
var VK='s1371view';try{if(sessionStorage.getItem(VK)==='t')$('s1371vt').checked=true;}catch(e){}
['s1371vi','s1371vt'].forEach(function(i){$(i).addEventListener('change',function(){try{sessionStorage.setItem(VK,i.slice(-1));}catch(e){}});});
var P=new URLSearchParams(location.search),pre=Number(P.get('item')||0);if(pre&&IT[pre]&&!IT[pre].nil&&D.reg.indexOf(IT[pre])>=0)S.iss['i'+pre]=1;
drawReg();drawNum();upd();if(location.hash.length>1){try{openTo(decodeURIComponent(location.hash.slice(1)));}catch(e){}}
if(P.get('saved')&&history.replaceState)history.replaceState(null,'',location.pathname+location.hash);})();</script>"""


def _s1371_words(d):
    i = 0 if _role() == "owner" else 1
    return {k: v[i] for k, v in d.items()}


def _s1371_places():
    return [(k, PLACE_WORD[k]) for k in PLACE_ORDER_S1371 if k in PLACE_WORD] + [(k, v) for k, v in PLACES if k not in PLACE_ORDER_S1371]


def _s1371_saved(db, v):
    """The line under 'Issue' after a Save: 'Saved ✓ CA register 2, Expense copy 1 → Lab' -- read back from the saved lines."""
    mm = re.fullmatch(r"(\d{1,9})-(\d{1,9})", v or "")
    if not mm or int(mm.group(2)) - int(mm.group(1)) > 200:
        return ""
    byid = {i["id"]: i for i in item_rows(db)}
    ls = _s1214_rows(db, "SELECT * FROM stationery_move WHERE id BETWEEN ? AND ? AND voided_at='' ORDER BY id", (int(mm.group(1)), int(mm.group(2))))
    if not ls or len({x["place"] for x in ls}) != 1:
        return ""
    return "%s ✓ %s → %s" % (_W("Saved", "Save ho gaya"), ", ".join("%s %s" % (x["use_word"] or (byid.get(x["item_id"]) or {}).get("name", "?"), _plain(x["qty"]))
                                                                     for x in ls), PLACE_WORD.get(ls[0]["place"], ls[0]["place"]))


def s1371_page(db, open_="", flow=None):
    own = _role() == "owner"
    oo = s1357_order_ok(db)
    if oo:
        s1357_settle(db)
    w, wjs = _s1371_words(WORDS_S1371), _s1371_words(WJS_S1371)
    m = s1214_model(db)
    reg, prn = s1357_issue_rows(db, True)
    meta = s1214_meta(db)
    lows = {r["id"] for r in m["num"] + m["cnt"] + m["reg"] if r.get("is_low")}
    cnt = {r["id"]: r for r in m["cnt"]}
    byid = {i["id"]: i for i in item_rows(db, active_only=True)}
    for r in reg:
        r["stock"] = r["stock"] or 0
        r["low"] = r["id"] in lows
        r.pop("often", None)
    for r in prn:
        kind, _p, src, _s = _s1214_kind(meta, r["id"])
        r.update(low=r["id"] in lows, nil=False, book=kind == "numbered", step=ENV_PRINT_S1364 if src in ENV_SRC_S1214 else 1, unit="")
        if r["id"] in cnt:
            c = cnt[r["id"]]
            r["sub"] = " · ".join(x for x in (_W("%s a month", "%s mahine mein") % _s1214_n(c["used"]) if c.get("used") else "",
                                              _W("printed %d at a time", "ek baar mein %d chhapte hain") % ENV_PRINT_S1364 if src in ENV_SRC_S1214 else "") if x) or r["sub"]
    uses = [{"id": x["id"], "place": x["place"], "place_w": PLACE_WORD[x["place"]], "word": x["word"], "item_id": x["item_id"], "item": byid[x["item_id"]]["name"]}
            for x in s1371_uses(db)]
    orders, waiting = [], []
    if oo:
        paper = received_rows(db)
        extra = _s1214_rows(db, "SELECT * FROM stk_recv WHERE voided_at=''")
        prints = _s1214_rows(db, "SELECT * FROM stk_print WHERE voided_at=''")
        for o in _s1214_rows(db, "SELECT * FROM stk_order WHERE closed_at='' ORDER BY id DESC"):
            ls = _s1357_order_state(db, o, paper, extra, prints)
            came = any(l["came"] for l in ls)
            s = _W("part came, the rest still to come", "thoda aaya, baaki hai") if came else \
                (_W("sent, waiting", "bhej diya, intezaar") if (o["how"] or "made") in DONE_HOW_S1357 else _W("made, not sent yet", "bana hai, bheja nahi"))
            orders.append({"id": o["id"], "t": "Order %s" % _dmy(o["day"])[:5], "n": "%d item%s" % (len(ls), "" if len(ls) == 1 else "s"), "s": s,
                           "url": url_for("s1357_order_view", oid=o["id"])})
        if may_sort(db):
            for p in _s1357_waiting(db):
                arg = {"order": orders[0]["id"]} if orders else {}
                waiting.append({"stamp": p["stamp"], "no": p["b"]["bill_no"] or "", "day": _dmy((p["b"]["bill_date"] or p["b"]["created_at"] or "")[:10]),
                                "url": url_for("s1357_check", bid=p["b"]["id"], **arg)})
    ord_s = _W("%d open" % len(orders), "%d khula" % len(orders)) + ((" · " + _W("%d challan%s to check" % (len(waiting), "" if len(waiting) == 1 else "s"),
                                                                                 "%d challan check karna hai" % len(waiting))) if waiting else "") + \
        ((" · " + _W("%d low" % m["low_n"], "%d kam hai" % m["low_n"])) if m["low_n"] else "")
    vf = AR.app.view_functions
    q = lambda x: _plain(x) if x is not None else "—"                # noqa: E731
    u = {"sets": url_for("stationery_sets") if "stationery_sets" in vf else "", "order": (m.get("order_url") or "") if oo else "", "old": url_for("s568_stock", view="old")}
    ctx = dict(w=w, wjs=wjs, own=own, order_ok=oo, u=u, open=open_, iss=s1371_issued(db), orders=orders, waiting=waiting, ord_s=ord_s, low_n=m["low_n"], uses=uses,
               n_reg=len(reg), nil_reg=len([r for r in reg if r["nil"]]), n_num=len(prn), low_num=len([r for r in prn if r["low"]]), vendor=S1235_VENDOR,
               places=_s1371_places(), saved=_s1371_saved(db, request.args.get("saved")), last_count=m["last_count"], q=q, dmy=_dmy, m=m,
               data={"reg": reg, "num": prn, "uses": uses, "places": _s1371_places(), "order": bool(oo), "saved": bool(request.args.get("saved"))})
    if own:
        ym = _ym()
        inv = inventory(db, ym)
        fx = flow_ctx(db, ym)
        p = PARTS_S1356
        n = lambda x: _s1214_n(x) if x is not None else "—"          # noqa: E731
        ctx.update(b=_s1356_boxes(fx), flow_top=flow_top(db, ym, fx), flow_bottom=flow_bottom(db, ym, fx),
                   p_count=Markup(render_template_string(PARTS_S1371["count"] + PARTS_S1371["counts"], inv=inv, q=q, dmy=_dmy, href=_href)),
                   p_recv=Markup(render_template_string(p["style"] + "<div id=s1214>" + p["recv"] + "<section><h2 style=\"font-size:17px\">A new print of a numbered item</h2>"
                                                        + p["print"] + "</section></div>" + p["print_js"], m=m, n=n, wheres=WHERES_S1214)),
                   p_set=Markup(render_template_string(p["items"], inv=inv, units=UNITS, plain=_plain, kindsel=_s1214_kindsel(meta))))
    else:
        ctx["p_count"] = Markup(render_template_string(GINTI_TPL, items=list(byid.values())))
    return AR.page(S1371_PAGE_TPL, flow=flow or AR._flow("Stationery", url_for("s551_desk") if "s551_desk" in vf else url_for("bills_list")), **ctx)


_s1371_stock_page_old = stock_page
_s1371_many_page_old = many_page


def stock_page():                                                     # noqa: F811  (S1371: re-bound -- the one page behind its switch)
    _s1371_reg()
    db = AR.get_db()
    if PARTS_S1371 is None or request.args.get("view") == "old" or not s1371_on(db):
        return _s1371_stock_page_old()
    try:
        return s1371_page(db, (request.args.get("open") or "")[:8])
    except Exception as ex:                                          # noqa: BLE001
        print("stationery S1371: the one page failed (%r) -- the page before it is served" % ex, file=sys.stderr)
        return _s1371_stock_page_old()


def many_page(db, ok, flow):                                          # noqa: F811  (S1371: re-bound -- 'Stationery issue' is the one page, its list open)
    if not ok or PARTS_S1371 is None or not s1371_on(db):
        return _s1371_many_page_old(db, ok, flow)
    try:
        return s1371_page(db, "reg", dict(flow, name="Stationery") if isinstance(flow, dict) else None)
    except Exception as ex:                                          # noqa: BLE001
        print("stationery S1371: the issue screen failed (%r) -- the screen before it is served" % ex, file=sys.stderr)
        return _s1371_many_page_old(db, ok, flow)


def s1371_save_post():
    """The one Save: u<use id> / i<item id> = quantity, one place, one transaction. The same Save again within 20 seconds (a double
    tap, a resend) is answered with the first one's lines, never issued twice."""
    db = AR.get_db()
    if not may_issue(db):
        return OFF_LINE, 403
    home = "s568_stock" if _role() == "owner" else "s568_issue"
    back = lambda **a: redirect(url_for(home, **(dict(a, open="reg") if home == "s568_stock" else a)))  # noqa: E731
    place = (request.form.get("place") or "").strip()
    uses = {x["id"]: x for x in s1371_uses(db)}
    act = {i["id"] for i in item_rows(db, active_only=True)}
    got, bad = [], ""
    for k, v in request.form.items():
        mm = re.fullmatch(r"([iu])(\d{1,9})", k)
        if not mm or not str(v).strip():
            continue
        n = _num(v)
        x = uses.get(int(mm.group(2))) if mm.group(1) == "u" else None
        iid = x["item_id"] if x else (int(mm.group(2)) if mm.group(1) == "i" else 0)
        if n is None or n < 0 or iid not in act or (x and x["place"] != place):
            bad = bad or str(v)[:20]
        elif n > 0:
            got.append((iid, float(n), x["word"] if x else None))
    if bad or place not in PLACE_WORD or not got:
        flash(_W("Nothing was saved — " + ("“%s” could not be taken; pick again." % bad if bad else "choose who it is for and at least one item."),
                 "Kuch save nahi hua — " + ("“%s” theek nahi; phir se chuno." % bad if bad else "kisko aur kya, dono chuno.")))
        return back()
    single = _s1371_single(list(uses.values()))
    want = sorted((i, q, w if w is not None else single.get((place, i), "")) for i, q, w in got)
    last = _s1214_rows(db, "SELECT * FROM stationery_move WHERE place=? AND COALESCE(by_whom,'')=? AND ts>? AND voided_at='' ORDER BY id", (place, _who(), time.time() - 20))
    if last and sorted((x["item_id"], float(x["qty"]), x["use_word"]) for x in last[-len(want):]) == want:
        return back(saved="%d-%d" % (last[-len(want)]["id"], last[-1]["id"]))
    try:
        ids = []
        for iid, n, word in got:
            issue(db, iid, n, place, use=word)
            ids.append(db.execute("SELECT MAX(id) FROM stationery_move").fetchone()[0])
        db.commit()
    except (ValueError, sqlite3.Error) as e:
        db.rollback()
        flash("%s %s" % (str(e) if isinstance(e, ValueError) else _W("The database refused.", "Database ne mana kiya."), _W("Nothing was saved.", "Kuch save nahi hua.")))
        return back()
    return back(saved="%d-%d" % (ids[0], ids[-1]))


# ---------------------------------------------------------------- Who uses what
WORDS_U_S1371 = {
    "title": ("Who uses what", "Kaun kya maangta hai"), "item": ("Our item", "Hamara item"), "calls": ("What each place calls it", "Har jagah ka naam"),
    "sup": ("Supplier writes", "Supplier likhta hai"),
    "lead": ("The same item has a different name at each place. These names show on the issue screen, and the search finds them.",
             "Ek hi item ka har jagah alag naam hai. Yahi naam issue screen par dikhte hain, aur dhoondne par milte hain."),
    "same": ("the same name everywhere", "sab jagah yahi naam"), "add": ("+ Add a name", "+ Naam jodo"), "save": ("Save", "Save karo"),
    "ph": ("what they call it", "wo kya kehte hain"), "place": ("Place", "Jagah"), "rm": ("Remove", "Hatao"), "back": ("Stationery", "Stationery"),
}
S1371_USES_TPL = """<style>
main{max-width:1240px}
#s1371u{font-family:system-ui,-apple-system,'Segoe UI',Roboto,sans-serif;color:#1C1C1A}
#s1371u h1{margin:4px 0;font-size:26px}#s1371u .lead{margin:0 0 14px;font-size:14px;color:#4A4A46}
#s1371u .b{background:#FFFFFF;border:1px solid #E2E2DC;border-radius:14px;overflow-x:auto}
#s1371u table{width:100%;min-width:760px;border-radius:0;background:none}#s1371u th,#s1371u td{border:0;border-bottom:1px solid #F0F0EA;padding:10px 14px;font-size:14px;background:none;color:#1C1C1A;vertical-align:middle}
#s1371u .c{display:flex;flex-wrap:wrap;align-items:center;gap:8px}
#s1371u .chip{display:inline-flex;align-items:center;gap:6px;min-height:40px;margin:0;padding:0 4px 0 12px;border-radius:999px;background:#E6F2F2;color:#3A3A36}#s1371u .chip b{color:#0A4545}
#s1371u .chip button{width:32px;height:32px;padding:0;border-radius:999px;background:transparent;color:#3A3A36;font-size:16px;font-weight:600}
#s1371u summary{display:inline-flex;align-items:center;min-height:38px;padding:0 14px;border-radius:8px;border:1px dashed #0F5F5F;color:#0F5F5F;font-weight:600;cursor:pointer;list-style:none}#s1371u summary::-webkit-details-marker{display:none}
#s1371u form.n{display:flex;flex-wrap:wrap;gap:8px;margin:8px 0 0}#s1371u form.n select,#s1371u form.n input{width:auto;min-height:40px;margin:0}#s1371u form.n button{min-height:40px;border-radius:8px;background:#0F5F5F;font-weight:600}
</style><div id=s1371u><a href="{{back}}" style="font-size:14px">← {{w.back}}</a><h1>{{w.title}}</h1><p class=lead>{{w.lead}}</p>
<div class=b><table><tr><th style="width:25%">{{w.item}}</th><th>{{w.calls}}</th><th style="width:19%">{{w.sup}}</th></tr>
{% for r in rows %}<tr id="u{{r.id}}"><td style="font-weight:600">{{r.name}}</td><td><div class=c>
{% for c in r.chips %}<form class=chip method=post action="{{url_for('s1371_use_remove')}}"><input type=hidden name=id value="{{c.id}}"><span>{{c.place}}:</span><b>{{c.word}}</b><button aria-label="{{w.rm}}: {{c.place}} {{c.word}}" title="{{w.rm}}">×</button></form>{% endfor %}
{% if not r.chips %}<span style="color:#5C5C57">{{w.same}}</span>{% endif %}
<details><summary>{{w.add}}</summary><form class=n method=post action="{{url_for('s1371_use_add')}}"><input type=hidden name=item value="{{r.id}}"><select name=place aria-label="{{w.place}}">{% for k, v in places %}<option value="{{k}}">{{v}}</option>{% endfor %}</select><input name=word required maxlength=60 placeholder="{{w.ph}}" aria-label="{{w.ph}}"><button>{{w.save}}</button></form></details>
</div></td><td style="color:#5C5C57">{{r.sup or '—'}}</td></tr>{% endfor %}</table></div></div>"""


def s1371_uses_page():
    db = AR.get_db()
    if not may_issue(db):
        abort(403)
    uses, meta, sup = s1371_uses(db), s1214_meta(db), {}
    for r in _s1214_rows(db, "SELECT item_id, name, COUNT(*) AS n, MAX(ts) AS t FROM stationery_line WHERE voided_at='' AND item_id IS NOT NULL AND name<>'' "
                             "GROUP BY item_id, name ORDER BY n DESC, t DESC"):
        sup.setdefault(r["item_id"], []).append(r["name"])
    rows = []
    for i in item_rows(db, active_only=True):
        if _s1214_kind(meta, i["id"])[0] != "regular":
            continue
        rows.append({"id": i["id"], "name": i["name"], "chips": [{"id": x["id"], "place": PLACE_WORD[x["place"]], "word": x["word"]} for x in uses if x["item_id"] == i["id"]],
                     "sup": ", ".join([s for s in sup.get(i["id"], []) if norm(s) != norm(i["name"])][:2])})
    rows.sort(key=lambda r: (not r["chips"], r["name"].lower()))
    back = url_for("s568_stock") if _role() == "owner" else url_for("s568_issue")
    return AR.page(S1371_USES_TPL, rows=rows, places=_s1371_places(), w=_s1371_words(WORDS_U_S1371), back=back, flow=AR._flow("Stationery", back))


def s1371_use_add_post():
    db = AR.get_db()
    if not may_issue(db):
        abort(403)
    f = request.form
    place, word = (f.get("place") or "").strip(), re.sub(r"\s+", " ", f.get("word") or "").strip()[:60]
    iid = int(f.get("item")) if re.fullmatch(r"\d{1,9}", f.get("item") or "") else 0
    it = next((i for i in item_rows(db, active_only=True) if i["id"] == iid), None)
    here = {i["id"]: i["name"] for i in item_rows(db, active_only=True)}
    clash = next((x for x in s1371_uses(db) if x["place"] == place and norm(x["word"]) == norm(word)), None)
    own = next((i for i in item_rows(db, active_only=True) if norm(i["name"]) == norm(word) and i["id"] != iid), None)
    if it is None or place not in PLACE_WORD or not norm(word):
        flash(_W("Pick the place and type what they call it. Nothing was saved.", "Jagah chuno aur naam likho. Kuch save nahi hua."))
    elif clash:
        flash(_W("%s already says “%s” for %s. Remove that one first.", "%s mein “%s” pehle se %s ke liye hai. Pehle use hatao.") % (PLACE_WORD[place], clash["word"], here.get(clash["item_id"], "?")))
    elif own:
        flash(_W("“%s” is another item on our own list. Nothing was saved.", "“%s” hamari list ka doosra item hai. Kuch save nahi hua.") % own["name"])
    else:
        cur = db.execute("INSERT INTO stk_use(place, item_id, word, by_whom, at) VALUES(?,?,?,?,?)", (place, iid, word, _who(), _now()))
        _audit(db, "stationery_use_added", {"id": cur.lastrowid, "place": place, "item": iid, "word": word})
        db.commit()
        flash(_W("Saved: %s says “%s” for %s.", "Save ho gaya: %s mein “%s” = %s.") % (PLACE_WORD[place], word, it["name"]))
    return redirect(url_for("s1371_uses") + ("#u%d" % iid if iid else ""))


def s1371_use_remove_post():
    db = AR.get_db()
    if not may_issue(db):
        abort(403)
    uid = int(request.form.get("id")) if re.fullmatch(r"\d{1,9}", request.form.get("id") or "") else 0
    r = db.execute("SELECT * FROM stk_use WHERE id=? AND removed_at=''", (uid,)).fetchone()
    if r is not None:
        db.execute("UPDATE stk_use SET removed_at=?, removed_by=? WHERE id=?", (_now(), _who(), uid))
        _audit(db, "stationery_use_removed", {"id": uid, "place": r["place"], "item": r["item_id"], "word": r["word"]})
        db.commit()
        flash(_W("Removed: %s “%s”. Old issues keep the name.", "Hata diya: %s “%s”.") % (PLACE_WORD.get(r["place"], r["place"]), r["word"]))
    return redirect(url_for("s1371_uses") + ("#u%d" % r["item_id"] if r is not None else ""))


# ---------------------------------------------------------------- the order page's words (screen 6) and the check page (screen 7)
for _k1371, _v1371 in (("made", "Order ready"), ("order", "Ordered"), ("s2", "The goods came"), ("s2note", "Reception scans the challan or bill, and it waits here to be checked."),
                       ("check", "Check the scanned challan"), ("s3", "The order closes by itself"),
                       ("s3note", "When everything has come. Anything short stays under “Still to come”."), ("back", "Stationery")):
    WORDS_V_S1357[_k1371] = (_v1371, WORDS_V_S1357[_k1371][1])
WORDS_C_S1357["title"] = ("Order came — check the challan", WORDS_C_S1357["title"][1])

S1371_CHECK_ADD = """<style>
main{max-width:1240px}#s1371c{display:flex;flex-wrap:wrap;gap:16px;align-items:flex-start}#s1371c .l{flex:999 1 640px;min-width:0}#s1371c .r{flex:1 1 300px;background:#FFFFFF;border:1px solid #E2E2DC;border-radius:14px;padding:14px;display:flex;flex-direction:column;gap:12px;box-sizing:border-box}
#s1371c img{width:100%;border-radius:10px;display:block}#s1371c .go{min-height:48px;border:0;border-radius:12px;background:#0F5F5F;color:#FFFFFF;font-size:15px;font-weight:700}
@media(min-width:900px){ #s1371c .r{position:sticky;top:70px}}@media(min-width:601px){ #s1371c .s674 .ln{grid-template-columns:minmax(180px,2fr) 70px 100px 140px 84px minmax(110px,1fr)}}
#s1371c .ag{font-size:13px;color:#5C5C57;padding-top:6px}#s1371c .ag.ok{color:#1E6B3A}#s1371c .ag.sh{color:#8A4B0B;font-weight:600}</style>
<div id=s1371c><div class=l>@@L@@</div><div class=r>{% if photo %}<a href="{{paper_url}}"><img src="{{photo}}" alt="{{w.see}}"></a>{% else %}<a href="{{paper_url}}">{{w.see}} ›</a>{% endif %}<button type=button class=go id=s1371ok>{{aw.ok}}</button><span id=s1371say aria-live=polite style="font-size:13px;font-weight:600;color:#A14A06"></span></div></div>
<script>(function(){var R=document.getElementById('s1371c');if(!R)return;var O={{against|tojson}},A={{aw|tojson}},f=R.querySelector('form[data-paper]'),b=document.getElementById('s1371ok');
if(!f||!f.querySelector('button.btn')){b.style.display='none';return;}var say0=document.getElementById('s1371say');b.addEventListener('click',function(){if(b.disabled)return;var miss=[];Array.prototype.forEach.call(f.querySelectorAll('.ln:not(.h)'),function(r){var n=r.querySelector('input[name^=n]');if(n&&n.value.trim()&&!r.querySelector('input[type=radio]:checked'))miss.push(n.value.trim());});say0.textContent=miss.length?A.side+' '+miss.join(', '):'';if(miss.length)return;if(f.requestSubmit){f.requestSubmit();}else{f.querySelector('button.btn').click();}});
f.addEventListener('submit',function(){setTimeout(function(){b.disabled=true;},0);});window.addEventListener('pageshow',function(){b.disabled=false;});
if(!O)return;var L=Array.prototype.slice.call(f.querySelectorAll('.ln')),key=function(s){return String(s||'').toLowerCase().replace(/[^a-z0-9]+/g,' ').trim();};
L.forEach(function(r){var c=document.createElement('div');if(r.classList.contains('h')){c.textContent=A.col;r.appendChild(c);return;}c.className='ag';r.appendChild(c);var n=r.querySelector('input[name^=n]'),q=r.querySelector('input[name^=q]');
function say(){var k=key(n&&n.value),o=O[k],v=Number(String(q&&q.value||'').replace(/,/g,''));c.className='ag';if(!k){c.textContent='';return;}if(!o){c.textContent=A.not;return;}
var w=o.left===null?o.want:o.left,s=(isFinite(w)&&isFinite(v))?w-v:0;if(s>0){c.className='ag sh';c.textContent=o.text+' '+A.ord+' \\u00b7 '+s+' '+A.sh;}else{c.className='ag ok';c.textContent='\\u2713 '+o.text+' '+A.ord;}}
var k0=O[key(n&&n.value)],cl=r.querySelector('input[type=radio][value=clinic]');if(k0&&cl&&!r.querySelector('input[type=radio]:checked'))cl.checked=true;say();f.addEventListener('input',say);f.addEventListener('change',say);});})();</script>"""
WORDS_A_S1371 = {"ok": ("All correct — save", "Sahi hai — save karo"), "col": ("Against the order", "Order se"), "not": ("not in the order", "order mein nahi tha"),
                 "ord": ("ordered", "mangaya tha"), "sh": ("short", "kam"), "side": ("Choose Clinic or NK for:", "Clinic ya NK chuno:")}
_S1371_CARD = "{% if p %}<div class=card>"
S1371_CHECK_TPL = None
if S1357_CHECK_TPL.count(_S1371_CARD) == 1 and S1357_CHECK_TPL.count("{% endif %}\n<p style=\"font-size:14px\">") == 1:
    _i1371, _j1371 = S1357_CHECK_TPL.index(_S1371_CARD), S1357_CHECK_TPL.index("{% endif %}\n<p style=\"font-size:14px\">") + len("{% endif %}")
    S1371_CHECK_TPL = S1357_CHECK_TPL[:_i1371] + S1371_CHECK_ADD.replace("@@L@@", S1357_CHECK_TPL[_i1371:_j1371]) + S1357_CHECK_TPL[_j1371:]
else:
    print("stationery S1371: the check page could not be cut -- it is served as before", file=sys.stderr)
_s1371_check_old = s1357_check


def s1371_check(bid):
    """Screen 7: S1357's check (S674's own form and post) beside the paper's photo, each line set against the order."""
    db = AR.get_db()
    if S1371_CHECK_TPL is None or not s1371_on(db) or not s1357_order_ok(db) or not may_sort(db):
        return _s1371_check_old(bid)
    oid = request.args.get("order") or ""
    f = flow_view(db, _ym())
    p = next((x for x in f.get("to_sort") or [] if x["b"]["id"] == bid), None)
    owner = _role() == "owner"
    has = str(oid).isdigit()
    against = None
    if has:
        o = db.execute("SELECT * FROM stk_order WHERE id=?", (int(oid),)).fetchone()
        if o is not None:
            now = {i["id"]: i["name"] for i in item_rows(db)}
            against = {norm(now.get(l["item_id"], l["name"])): {"want": l["wantn"], "left": l["left"], "text": _plain(l["wantn"]) if l["wantn"] is not None else l["want"]} for l in _s1357_order_state(db, o)}
    nm = (p["b"]["source_orig"] or p["b"]["source_stored"] or "").lower() if p else ""
    back_url = url_for("s1357_order_view", oid=int(oid)) if has else (url_for("s568_stock") if owner else url_for("s568_issue"))
    return AR.page(S1371_CHECK_TPL, f=f, p=p, owner=owner, words=OWNER_WORDS if owner else STAFF_WORDS, units=UNITS, dmy=_dmy, plain=_plain, rs=rs, href=_href,
                   statepill=_statepill, back=("order:%s:%d" % (oid, bid)) if has else "sort", back_url=back_url, paper_url=_href(bid), w=_s1357_words(WORDS_C_S1357),
                   photo=url_for("bill_file", bid=bid) if re.search(r"\.(jpe?g|png|webp|gif)$", nm) else "", against=against, aw=_s1371_words(WORDS_A_S1371),
                   flow=AR._flow("Check", back_url))


# ---------------------------------------------------------------- the data step, once: his names; 'Expense copy' is the Anmol copy
def _s1371_find(items, name):
    k = norm(name)
    hit = [i for i in items if norm(i["name"]) == k] or [i for i in items if norm(i["name"]).startswith(k + " ")]
    return hit[0] if len(hit) == 1 else None


def s1371_merge(con, src, dst, word, at, out=print):
    """The item `src` was only a place's name for `dst`: its challan lines, issues and received lines become dst's, its set lines,
    the Lab shelf and open orders too; src is retired. src's shelf counts stay with it (they were never dst's). What src still had
    by the book is carried over. Returns what moved, for the undo."""
    a0, b0 = stock_book(con)[src["id"]]["stock"], stock_book(con)[dst["id"]]["stock"]
    s, d = src["id"], dst["id"]
    ids = lambda sql, *a: [r[0] for r in con.execute(sql, a).fetchall()]  # noqa: E731
    z = {"src": s, "dst": d, "lines": ids("SELECT id FROM stationery_line WHERE item_id=?", s), "moves": ids("SELECT id FROM stationery_move WHERE item_id=?", s),
         "worded": ids("SELECT id FROM stationery_move WHERE item_id=? AND use_word=''", s), "recv": ids("SELECT id FROM stk_recv WHERE item_id=?", s),
         "sets": ids("SELECT id FROM stk_set WHERE item_id=? AND removed_at=''", s), "orders": [], "carry": 0, "shelf": [], "shelf_counts": [], "low": dst["low_level"]}
    for t, k in (("stationery_line", "lines"), ("stationery_move", "moves"), ("stk_recv", "recv"), ("stk_set", "sets")):
        for i in z[k]:
            con.execute("UPDATE %s SET item_id=? WHERE id=?" % t, (d, i))
    for i in z["worded"]:
        con.execute("UPDATE stationery_move SET use_word=? WHERE id=?", (word, i))
    for p in ids("SELECT place FROM stk_shelf WHERE item_id=?", s):
        if not con.execute("SELECT 1 FROM stk_shelf WHERE item_id=? AND place=?", (d, p)).fetchone():
            z["shelf"].append([p, con.execute("SELECT label FROM stk_shelf WHERE item_id=? AND place=?", (s, p)).fetchone()[0]])
            con.execute("UPDATE stk_shelf SET item_id=?, label=CASE WHEN label='' THEN ? ELSE label END WHERE item_id=? AND place=?", (d, word, s, p))
            z["shelf_counts"] += ids("SELECT id FROM stk_shelf_count WHERE item_id=? AND place=?", s, p)
    for i in z["shelf_counts"]:
        con.execute("UPDATE stk_shelf_count SET item_id=? WHERE id=?", (d, i))
    for r in con.execute("SELECT id, lines FROM stk_order WHERE closed_at=''").fetchall():
        ls = json.loads(r[1] or "[]")
        if any(l.get("item_id") == s for l in ls):
            z["orders"].append([r[0], r[1]])
            con.execute("UPDATE stk_order SET lines=? WHERE id=?", (json.dumps([dict(l, item_id=d) if l.get("item_id") == s else l for l in ls], ensure_ascii=False), r[0]))
    if dst["low_level"] is None and src["low_level"] is not None:
        con.execute("UPDATE stationery_item SET low_level=? WHERE id=?", (src["low_level"], d))
    con.execute("UPDATE stationery_item SET active=0 WHERE id=?", (s,))
    c = stock_book(con)[d]["stock"]
    if a0 > 1e-9 and c < a0 + b0 - 1e-9:
        z["carry"] = con.execute("INSERT INTO stk_recv(item_id, qty, day, ts, note, by_whom, at) VALUES(?,?,?,?,?,?,?)",
                                 (d, a0 + b0 - c, _today().isoformat(), time.time(), "was counted as “%s”" % src["name"], SEED_BY_S1371, at)).lastrowid
    c = stock_book(con)[d]["stock"]
    out("merged: '%s' into '%s' -- %d challan line(s), %d issue(s), %d received, %d set line(s), %d open order(s); in stock %s + %s -> %s"
        % (src["name"], dst["name"], len(z["lines"]), len(z["moves"]), len(z["recv"]), len(z["sets"]), len(z["orders"]), _plain(a0), _plain(b0), _plain(c)))
    return z


def s1371_seed(db_path, out=print):
    """ONE transaction, once: the names, the merge, his page ON. The stock of every other item is unchanged or it all rolls back."""
    con = sqlite3.connect(db_path, timeout=30)
    con.row_factory = sqlite3.Row
    con.isolation_level = None
    try:
        ensure(con)
        con.execute("BEGIN IMMEDIATE")
        if _setting(con, SEED_KEY_S1371, None):
            con.execute("ROLLBACK")
            out("ALREADY: the data step is done")
            return 0
        at = _now()
        before = {k: v["stock"] for k, v in stock_book(con).items()}
        z = {"uses": [], "merge": None, "was_on": _setting(con, ONE_SWITCH_S1371, None)}
        src = next((i for i in item_rows(con, active_only=True) if norm(i["name"]) == norm(MERGE_S1371[0])), None)
        dst = _s1371_find(item_rows(con, active_only=True), MERGE_S1371[1])
        if src is not None and dst is not None:
            z["merge"] = s1371_merge(con, src, dst, MERGE_S1371[0], at, out)
        else:
            out("merge: skipped -- %s" % ("no separate 'Expense copy' on the list" if src is None else "the Anmol copy was not found"))
        for place, word, name in USES_S1371:
            it = _s1371_find(item_rows(con, active_only=True), name)
            if it is None:
                out("name: skipped -- no item '%s' (%s: %s)" % (name, PLACE_WORD[place], word))
                continue
            if not con.execute("SELECT 1 FROM stk_use WHERE place=? AND lower(word)=lower(?) AND removed_at=''", (place, word)).fetchone():
                z["uses"].append(con.execute("INSERT INTO stk_use(place, item_id, word, by_whom, at) VALUES(?,?,?,?,?)", (place, it["id"], word, SEED_BY_S1371, at)).lastrowid)
        skip = {z["merge"]["src"], z["merge"]["dst"]} if z["merge"] else set()
        moved = [k for k, v in stock_book(con).items() if k not in skip and abs(v["stock"] - before.get(k, 0)) > 1e-9]
        if moved:
            con.execute("ROLLBACK")
            out("REFUSED: the stock of another item changed (%s); rolled back, nothing written" % moved)
            return 1
        con.execute("INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)", (ONE_SWITCH_S1371, "on"))
        con.execute("INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)", (SEED_KEY_S1371, json.dumps(z, ensure_ascii=False)))
        con.execute("INSERT INTO desk_audit(at, who, action, detail) VALUES(?,?,?,?)", (at, SEED_BY_S1371, "stationery_s1371_seed", json.dumps(z, ensure_ascii=False)[:500]))
        con.execute("COMMIT")
        out("APPLIED: %d name(s); his page ON" % len(z["uses"]))
        return 0
    except Exception:
        if con.in_transaction:
            con.execute("ROLLBACK")
        raise
    finally:
        con.close()


def s1371_unseed(db_path, out=print):
    """The undo: the merge's own rows put back (from the step's own record), the seeded names removed (kept), the switch as it was."""
    con = sqlite3.connect(db_path, timeout=30)
    con.row_factory = sqlite3.Row
    con.isolation_level = None
    try:
        con.execute("BEGIN IMMEDIATE")
        raw = _setting(con, SEED_KEY_S1371, None)
        if not raw:
            con.execute("ROLLBACK")
            out("NOTHING: the data step was not done")
            return 0
        z, at = json.loads(raw), _now()
        for i in z["uses"]:
            con.execute("UPDATE stk_use SET removed_at=?, removed_by='undo S1371' WHERE id=? AND removed_at=''", (at, i))
        g = z.get("merge")
        if g:
            for t, k in (("stationery_line", "lines"), ("stationery_move", "moves"), ("stk_recv", "recv"), ("stk_set", "sets"), ("stk_shelf_count", "shelf_counts")):
                for i in g[k]:
                    con.execute("UPDATE %s SET item_id=? WHERE id=?" % t, (g["src"], i))
            for i in g["worded"]:
                con.execute("UPDATE stationery_move SET use_word='' WHERE id=?", (i,))
            for p, label in g["shelf"]:
                con.execute("UPDATE stk_shelf SET item_id=?, label=? WHERE item_id=? AND place=?", (g["src"], label, g["dst"], p))
            for i, ls in g["orders"]:
                con.execute("UPDATE stk_order SET lines=? WHERE id=?", (ls, i))
            if g["carry"]:
                con.execute("UPDATE stk_recv SET voided_at=?, voided_by='undo S1371' WHERE id=?", (at, g["carry"]))
            con.execute("UPDATE stationery_item SET low_level=? WHERE id=?", (g["low"], g["dst"]))
            con.execute("UPDATE stationery_item SET active=1 WHERE id=?", (g["src"],))
        if z.get("was_on") is None:
            con.execute("DELETE FROM settings WHERE key=?", (ONE_SWITCH_S1371,))
        else:
            con.execute("INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)", (ONE_SWITCH_S1371, z["was_on"]))
        con.execute("DELETE FROM settings WHERE key=?", (SEED_KEY_S1371,))
        con.execute("COMMIT")
        out("PUT BACK: %d name(s) off; %s" % (len(z["uses"]), "'Expense copy' its own item again" if g else "no merge to undo"))
        return 0
    except Exception:
        if con.in_transaction:
            con.execute("ROLLBACK")
        raise
    finally:
        con.close()


def _s1371_reg():
    try:
        sw = sys.modules.get("switches")
        if sw is not None and hasattr(sw, "register"):
            sw.register(ONE_SWITCH_S1371, "Stationery on one page (yours)", "Stock & procedure room",
                        "Your Stationery page: Issue and Order beside the list, every section folded. OFF = the page before it.", "off")
            sw.register(STAFF_SWITCH_S1371, "Stationery on one page (Shavez)", "Stock & procedure room",
                        "The same page for Shavez, in Hinglish, with only his sections. OFF = his issue screen as before.", "off")
    except Exception:                                                # noqa: BLE001
        pass


_s1371_init_old = init


def init(ar):                                                         # noqa: F811  (S1371: re-bound -- the whole mount, then the new doors)
    v = _s1371_init_old(ar)
    app, vf = ar.app, ar.app.view_functions
    app.add_url_rule("/stationery/issue/save", "s1371_save", ar.checker_required(s1371_save_post), methods=["POST"])
    app.add_url_rule("/stationery/uses", "s1371_uses", ar.checker_required(s1371_uses_page))
    app.add_url_rule("/stationery/uses/add", "s1371_use_add", ar.checker_required(s1371_use_add_post), methods=["POST"])
    app.add_url_rule("/stationery/uses/remove", "s1371_use_remove", ar.checker_required(s1371_use_remove_post), methods=["POST"])
    if "s1357_check" in vf:
        vf["s1357_check"] = ar.checker_required(s1371_check)
    _s1371_reg()
    return v
