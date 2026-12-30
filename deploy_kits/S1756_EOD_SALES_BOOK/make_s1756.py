#!/usr/bin/env python3
"""make_s1756.py -- builds the changed files from their live bytes. python3 make_s1756.py  (was/ -> to/, pc/marg_txt_was.py -> pc/marg_txt.py)"""
import hashlib, json
FROM = {"was/signatures.json": "19eb5f91", "was/marg_take.py": "3aa1208b", "was/marg_ingest.py": "09cd260a", "was/darpan_eod.py": "a704431d", "pc/marg_txt_was.py": "30b891ec"}
def rd(p):
    b = open(p, "rb").read(); assert hashlib.md5(b).hexdigest()[:8] == FROM[p], p; return b.decode("utf-8")
def ed(t, reps):
    for a, b in reps:
        assert t.count(a) == 1, (t.count(a), a[:90]); t = t.replace(a, b)
    return t
def wr(p, t): open(p, "wb").write(t.encode("utf-8"))
SIG = {"type": "SALE_BOOK", "variant": "", "title_regex": "^\\s*CONSOLIDATED\\s+SALES\\s+BOOK\\s+FROM\\s+\\d{2}-\\d{2}-\\d{4}\\s+TO\\b",
       "header": ["DATE", "BILL NO.", "LABEL", "BILL AMT."], "end_row": ["TOTAL"], "deep_verify": "structural", "uploadable": False,
       "_note": "S1756 (D1775, 30-Dec-2026): Marg's CONSOLIDATED SALES BOOK, Darpan's evening report -- the text converted on the medical PC by marg_txt "
                "S1756 into one row a bill (day, number, a label word or nothing -- the party's name and number are never written -- amount, a credit note "
                "negative), the TOTAL row last. Read by marg_sale_book.py for the evening sheet only; never the day's sale report."}
A = '\n    }\n  ],\n  "_EXAMPLE_adding_a_new_type"'
s = ed(rd("was/signatures.json"), [(A, '\n    },\n' + "\n".join("    " + l for l in json.dumps(SIG, indent=2).split("\n")) + '\n  ],\n  "_EXAMPLE_adding_a_new_type"')])
json.loads(s); wr("to/signatures.json", s)
wr("to/marg_take.py", ed(rd("was/marg_take.py"), [
 ('def take(raw, name="", source="manual", db=None, archive=None):\n', '''def _s1756_book(con, md5, path, stamp=""):
    """S1756 (D1775): Darpan's evening report, Marg's CONSOLIDATED SALES BOOK -> mi_sale_book / mi_sale_book_line, name-free
    (marg_sale_book.py). Never raises -> (lines read, note)."""
    try:
        import marg_sale_book                                 # noqa: PLC0415
        return marg_sale_book.store_path(con, md5, path, MI.now_ist().isoformat(), MI._readers().open_sheet, stamp)
    except Exception as e:                                    # noqa: BLE001
        return 0, "not read: %s" % str(e)[:100]


def take(raw, name="", source="manual", db=None, archive=None):
'''),
 ('            if typ == "ORDER_PENDING" and verdict == "VERIFIED":  ', '''            if typ == "SALE_BOOK" and verdict == "VERIFIED":                        # S1756 (D1775): Darpan's evening report, name-free
                nlines, _n1756 = _s1756_book(con, md5, local, stamp)
                if _n1756.startswith("not read: "):
                    phi = True                                                      #   a sheet not read: no file of it kept
            if typ == "ORDER_PENDING" and verdict == "VERIFIED":  ''')]))
wr("to/marg_ingest.py", ed(rd("was/marg_ingest.py"), [
 ('''                except Exception:                                              # noqa: BLE001
                    nlines = 0
            kept = 0
''', '''                except Exception:                                              # noqa: BLE001
                    nlines = 0
            if typ == "SALE_BOOK" and verdict == "VERIFIED" and not dry:           # S1756 (D1775): Darpan's evening report, name-free
                try:
                    import marg_sale_book                                      # noqa: PLC0415
                    nlines, _n1756 = marg_sale_book.store_path(con, f["md5"], local, now_ist().isoformat(), R.open_sheet, stamp)
                    if _n1756.startswith("not read: "):
                        phi = True                                             #   a sheet not read: no file of it kept
                except Exception:                                              # noqa: BLE001
                    nlines = 0
            kept = 0
''')]))
# ------------------------------------------------------------------ the evening sheet
e = rd("was/darpan_eod.py")
e = ed(e, [
 ('VERSION = "S1731 1.3" ', 'VERSION = "S1756 1.4" '),
 ('''def export_state(con, iso):
    """The newest sale report pushed for this day: came / not yet, its export time, md5, status."""
''', '''def _day_iso(stamp):
    return "%s-%s-%s" % (stamp[:4], stamp[4:6], stamp[6:8]) if re.match(r"^\\d{8}-", stamp or "") else ""


def book_of(con, iso):
    """S1756 (D1775): the newest sound CONSOLIDATED SALES BOOK (Darpan's evening report) covering this day, or None."""
    try:
        r = con.execute("SELECT md5, stamp, stored_at FROM mi_sale_book WHERE ok=1 AND d_from<=? AND d_to>=? ORDER BY stamp DESC, stored_at DESC LIMIT 1",
                        (iso, iso)).fetchone()
    except sqlite3.OperationalError:                                # no book has ever come
        return None
    return dict(md5=r["md5"], stamp=r["stamp"] or "", received_at=r["stored_at"] or "") if r else None


def book_in_use(con, iso, ex=None):
    """The book when the day's figures stand on it: no bill-wise report yet -- or one exported the same day, before the book. A bill-wise
    report exported on a later day is the whole day's record and always wins."""
    b = book_of(con, iso)
    if not b:
        return None
    d = ex or _detail_state(con, iso)
    e = con.execute("SELECT 1 FROM day_entry WHERE unit=? AND business_date=?", (_unit, iso)).fetchone()
    if e and not (d["came"] and _day_iso(d["stamp"]) == iso and b["stamp"] > d["stamp"]):
        return None
    return b


def book_lines(con, md5, iso):
    """The day's lines of a book: bill, cn, head ('home' | 'proc' | 'stock' | ''), amount -- the label words are the same lists day_resync
    reads (settings noncash.home_words / noncash.proc_words)."""
    import day_resync as DR                                        # noqa: PLC0415 -- beside this file
    hw, pw = DR.words(con, "noncash.home_words", DR.HOME_DEFAULT), DR.words(con, "noncash.proc_words", DR.PROC_DEFAULT)
    out = []
    for r in con.execute("SELECT bill_no, is_return, label, amount_p FROM mi_sale_book_line WHERE md5=? AND day=? ORDER BY seq", (md5, iso)):
        h = "stock" if r["label"] == "STOCK" else {"home_medicine": "home", "procedure_medicine": "proc"}.get(DR.head_for(r["label"], hw, pw), "")
        out.append(dict(bill=str(r["bill_no"]).upper(), cn=bool(r["is_return"]), head=h, amount_p=int(r["amount_p"])))
    return out


def book_bills(con, md5, iso):
    """day_bills' own shape; the book does not say cash or UPI, so mode is ''."""
    xs = [dict(bill=x["bill"], cn=x["cn"], mode="", amount_p=x["amount_p"]) for x in book_lines(con, md5, iso)]
    return sorted((x for x in xs if not x["cn"]), key=lambda x: (_num(x["bill"]) is None, _num(x["bill"]) or 0, x["bill"])) + \\
        sorted((x for x in xs if x["cn"]), key=lambda x: x["bill"])


def bills_now(con, iso):
    """The day's bills from whatever its figures stand on: the book of the evening, else the books."""
    b = book_in_use(con, iso)
    if b:
        return book_bills(con, b["md5"], iso)
    e = con.execute("SELECT id FROM day_entry WHERE unit=? AND business_date=?", (_unit, iso)).fetchone()
    return day_bills(con, e["id"]) if e else []


def book_calc(con, md5, iso):
    """compute_day's shape from the book, by compute_day's own rules: net of the credit notes; the home / procedure bills off; a credit note on
    such a bill moved no cash, so it goes back (+/-); the STOCK bills their own line."""
    xs = book_lines(con, md5, iso)
    s = lambda cn, *h: sum(x["amount_p"] for x in xs if x["cn"] is cn and (not h or x["head"] in h))          # noqa: E731
    pick = lambda h: [dict(bill=x["bill"], amount_p=x["amount_p"]) for x in xs if not x["cn"] and x["head"] == h]   # noqa: E731
    ret = s(True)
    return dict(applied=True, net_sale_p=s(False) - ret, returns_p=ret, home_bills=pick("home"), proc_bills=pick("proc"), stock_bills=pick("stock"),
                home_p=s(False, "home"), proc_p=s(False, "proc"), stock_net_p=s(False, "stock") - s(True, "stock"), adjust_p=s(True, "home", "proc"),
                marg_online_p=None, statement_in=False, online_p=0, online_source="book", expected_p=None, day_entry_id=None)


def wrong_day(con, iso):
    """Today, nothing for today yet, but a book of ANOTHER day was exported this evening: that day -- the date in Marg was not today's."""
    try:
        r = con.execute("SELECT d_to, stamp FROM mi_sale_book WHERE ok=1 AND substr(stamp,1,8)=? ORDER BY stamp DESC LIMIT 1", (iso.replace("-", ""),)).fetchone()
    except sqlite3.OperationalError:
        return None
    return dict(day=r["d_to"], label=_dmy(r["d_to"]), hhmm=_stamp_hhmm(r["stamp"])) if r and r["d_to"] < iso else None


def export_state(con, iso):
    """The report the day's figures stand on: Darpan's evening book (S1756) while it is the newest, else the bill-wise report."""
    d = _detail_state(con, iso)
    b = book_in_use(con, iso, d)
    if b:
        return dict(came=True, stamp=b["stamp"], hhmm=_stamp_hhmm(b["stamp"]), md5=b["md5"], status="applied", received_at=b["received_at"],
                    rejected=False, book=True)
    if not d["came"]:
        d["wrong_day"] = wrong_day(con, iso)
    return d


def _detail_state(con, iso):
    """The newest sale report pushed for this day: came / not yet, its export time, md5, status."""
'''),
 ('''    if not r:
        return None, None
    nums = [_num(x[0]) for x in con.execute("SELECT source_ref''', '''    try:                                                            # S1756: a later evening whose only report is Darpan's book
        k = con.execute("SELECT MAX(l.day) FROM mi_sale_book_line l JOIN mi_sale_book b ON b.md5=l.md5 WHERE b.ok=1 AND l.is_return=0 AND l.day<?",
                        (iso,)).fetchone()[0]
        if k and (not r or k > r["business_date"]):
            ks = [_num(x["bill"]) for x in bills_now(con, k) if not x["cn"] and _num(x["bill"]) is not None]
            if ks:
                return max(ks), k
    except sqlite3.OperationalError:
        pass
    if not r:
        return None, None
    nums = [_num(x[0]) for x in con.execute("SELECT source_ref'''),
 ('''    calc = _kal.compute_day(con, iso)
    oth, tak, _any = _kal._s879_owner(con, iso)
''', '''    bk = book_in_use(con, iso)                                     # S1756: his evening report
    calc = book_calc(con, bk["md5"], iso) if bk else _kal.compute_day(con, iso)
    oth, tak, _any = _kal._s879_owner(con, iso)
'''),
 ('''    if f["marg_online_p"] is None:                                  # the bank''', '''    if f["marg_online_p"] is None and not bk:                       # the bank'''),
 ('''        bills = day_bills(con, f["day_entry_id"])
''', '''        bills = bills_now(con, iso)
'''),
 ('''    calc = _kal.compute_day(con, iso)
    if not calc["applied"]:
        return jsonify(ok=False, error="no_report"''', '''    if not (book_in_use(con, iso) or _kal.compute_day(con, iso)["applied"]):
        return jsonify(ok=False, error="no_report"'''),
 ('''    e = con.execute("SELECT id FROM day_entry WHERE unit=? AND business_date=?", (_unit, iso)).fetchone()
    bills = day_bills(con, e["id"])
    names = [x["bill"] for x in bills]
''', '''    bills = bills_now(con, iso)
    names = [x["bill"] for x in bills]
'''),
 ('''    have = {b["bill"]: b for b in (day_bills(con, e["id"]) if e else [])}
''', '''    have = {b["bill"]: b for b in (day_bills(con, e["id"]) if e else bills_now(con, iso))}      # S1756: the evening's book until the books have it
'''),
 ('''_esc("—" if (n in home or n in proc) else ("UPI" if mode not in ("", "cash") else "Cash"))''', '''_esc("—" if (n in home or n in proc or not mode) else ("UPI" if mode != "cash" else "Cash"))'''),
 ('''notcame:"रिपोर्ट नहीं आई — Marg से export करें",rej:''', '''notcame:"रिपोर्ट नहीं आई — Marg से export करें",wrong:"%s की report आई — Marg में आज की date लगाएँ",rej:'''),
 ('''notcame:"Report not in — export from Marg",rej:''', '''notcame:"Report not in — export from Marg",wrong:"The report that came is of %s — set today's date in Marg",rej:'''),
 ('''(x.rejected?T.rej:T.notcame)''', '''(x.wrong_day?fmt(T.wrong,esc(x.wrong_day.label))+" · "+esc(x.wrong_day.hhmm):(x.rejected?T.rej:T.notcame))'''),
])
wr("to/darpan_eod.py", e)
# ------------------------------------------------------------------ the medical PC's reader
t = rd("pc/marg_txt_was.py")
t = ed(t, [
 ('VERSION = "S1230"', 'VERSION = "S1756"'),
 ('''    python marg_txt.py report.txt out.XLS      convert one file
''', '''S1756 (D1775, 30-Dec-2026, the owner: Darpan "will export only this report"): MARG'S CONSOLIDATED SALES BOOK, his evening report, saved as
  text: a fifth kind, SALE_BOOK, read by its own reader (sale_book_rows) into a four-column sheet -- the day, the bill number, a LABEL and
  the BILL AMT. (a credit note negative), the TOTAL row last. THE PARTY'S NAME, CLINIC ID AND NUMBER ARE NEVER WRITTEN: the label is
  HOME MEDICINE, STOCK, or the procedure word alone (PROSIJER ...), else blank. Proved by Marg's own Total (count and amount) and by its
  day line where it prints one (a book of today carries none); refused with the line, never guessed. Every text the reader took before converts to the same bytes.

    python marg_txt.py report.txt out.XLS      convert one file
'''),
 ('''            return "VOUCHER"
    sp = spec_of(raw) ''', '''            return "VOUCHER"
        if RE_BOOK_TITLE.search(head) and RE_BOOK_HEAD.search(head):           # S1756 (D1775): Darpan's evening report
            return "SALE_BOOK"
    sp = spec_of(raw) '''),
 ('''# ------------------------------------------------------------------------ closing stock (S397)
''', '''# ------------------------------------------------------------------------ the consolidated sales book (S1756)
RE_BOOK_TITLE = re.compile(r"^[ \\t]*CONSOLIDATED SALES BOOK[ \\t]*\\r?\\n[ \\t]*(\\d{2}-\\d{2}-\\d{4}) - (\\d{2}-\\d{2}-\\d{4})[ \\t]*\\r?$", re.M)
RE_BOOK_HEAD = re.compile(r"^DATE +BILL NO\\. +PARTY NAME +BILL AMT\\. +TAXABLE\\b", re.M)
RE_BOOK_BILL = re.compile(r"^(\\d{2}-\\d{2}-\\d{4}) ((?:A|CN)\\d+)\\s(.*?)\\s(-?\\d+\\.\\d\\d)((?:\\s+-?\\d+\\.\\d\\d)+)\\s*$")
RE_BOOK_DAY = re.compile(r"^(\\d+) +(\\d{2}-\\d{2}-\\d{4}) +(-?\\d+\\.\\d\\d)(?:\\s+-?\\d+\\.\\d\\d)+\\s*$")
RE_BOOK_TOTAL = re.compile(r"^Total : *(\\d+) +(-?\\d+\\.\\d\\d)(?:\\s+-?\\d+\\.\\d\\d)+\\s*$")
BOOK_HEAD = ["DATE", "BILL NO.", "LABEL", "BILL AMT."]
BOOK_COLS = 6                                                # BILL AMT., TAXABLE, TAX, TAX FREE and Marg's two more after them
RE_BOOK_PROC = re.compile(r"\\bPR[OU][SCZ][IEY][A-Z]*")
RE_BOOK_STOCK = re.compile(r"^(?:STOCK|STK|STOK)(?: (?:ADJ|ADJUSTMENT|SWAP))?$|^BATCH SWAP$")


BOOK_NAME_COL = 35                                           # the mobile field stands before it; the name starts here


def book_label(party, name):
    """What of a bill's party may leave this PC: HOME MEDICINE, STOCK (the whole NAME field, no clinic ID) or the procedure word alone; else ''."""
    s, nm = " ".join(str(party or "").upper().split()), " ".join(str(name or "").upper().split())
    w = " ".join(re.sub(r"[^A-Z ]", " ", s).split())
    if re.search(r"\\bHOME ?MEDI", w):
        return "HOME MEDICINE"
    m = RE_BOOK_PROC.search(w)
    if m:
        return m.group(0)[:24]
    return "STOCK" if RE_BOOK_STOCK.match(nm) else ""


def sale_book_rows(raw):
    """The four-column sheet of the CONSOLIDATED SALES BOOK. Refused, with the line and the reason: a line of a kind not known here, a bill
    outside the title's days or printed twice, a day line or the Total that its bills do not come to, no Total, no End of Report."""
    if kind(raw) != "SALE_BOOK":
        raise NotThisReport("not a complete consolidated sales book text export")
    t = raw.decode("latin-1").replace("\\r\\n", "\\n").replace("\\r", "\\n")
    d1, d2 = RE_BOOK_TITLE.search(t[:4000]).groups()
    iso = lambda d: d[6:] + d[3:5] + d[:2]                              # noqa: E731
    lines = t.split("\\n")
    bills, day, total, furniture, seen = [], [], None, True, set()
    p = lambda x: int(round(float(x) * 100))                            # noqa: E731
    for n, l in enumerate(lines, 1):
        s = l.strip()
        if RE_BOOK_HEAD.match(l):
            furniture = False                                          # a page's letterhead ends at its column heads
            continue
        if s == END:
            break
        if furniture or not s or set(s) <= set("-=") or RE_PAGE.match(s):
            continue
        if RE_CONT.match(s):
            furniture = True
            continue
        m = RE_BOOK_BILL.match(l.rstrip())
        if m and len(m.group(5).split()) == BOOK_COLS - 1 and total is None:
            d, b, party, a = m.group(1), m.group(2), m.group(3), p(m.group(4))
            if not iso(d1) <= iso(d) <= iso(d2):
                raise Refused("line %d: bill %s is dated outside the report's days" % (n, b))
            if (d, b) in seen:
                raise Refused("line %d: bill %s is printed twice" % (n, b))
            if (a > 0) if b.startswith("CN") else (a < 0):
                raise Refused("line %d: bill %s has the wrong sign" % (n, b))
            seen.add((d, b))
            bills.append([d, b, book_label(party, l[BOOK_NAME_COL:m.start(4)]), a])
            day.append((d, a))
            continue
        m = RE_BOOK_DAY.match(l.rstrip())
        if m and total is None:
            if int(m.group(1)) != len(day) or any(d != m.group(2) for d, _a in day) or p(m.group(3)) != sum(a for _d, a in day):
                raise Refused("line %d: the day's line is not its bills" % n)
            day = []
            continue
        m = RE_BOOK_TOTAL.match(l.rstrip())
        if m and total is None:
            total = (int(m.group(1)), p(m.group(2)))
            continue
        raise Refused("line %d: not a line of this report the reader knows" % n)
    if total is None:
        raise Refused("no Total line")
    if total != (len(bills), sum(b[3] for b in bills)):
        raise Refused("the Total is not the sum of the bills")
    if not bills:
        raise Refused("no bill in it")
    return [["CONSOLIDATED SALES BOOK FROM %s TO %s" % (d1, d2)], list(BOOK_HEAD)] + [[d, b, lab, a / 100.0] for d, b, lab, a in bills] + \\
        [["TOTAL", float(total[0]), "", total[1] / 100.0]]


# ------------------------------------------------------------------------ closing stock (S397)
'''),
 ('''        rows = voucher_rows(raw)
    elif k in (None, "SALE"):''', '''        rows = voucher_rows(raw)
    elif k == "SALE_BOOK":                                               # S1756 (D1775): name-free
        rows = sale_book_rows(raw)
    elif k in (None, "SALE"):'''),
])
wr("pc/marg_txt.py", t)
for p in ("to/signatures.json", "to/marg_take.py", "to/marg_ingest.py", "to/marg_sale_book.py", "to/darpan_eod.py", "pc/marg_txt.py"):
    print(hashlib.md5(open(p, "rb").read()).hexdigest(), p)
