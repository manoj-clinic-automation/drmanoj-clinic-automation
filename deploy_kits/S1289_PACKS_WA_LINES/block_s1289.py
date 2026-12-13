


# ---------------------------------------------------------------------------------------------------- S1289 (the parent, S693)
# THE OWNER, 20:31 IST 13-Dec-2026 (his rulings, memory areas/bank-accounts.md):
#   (1) when he sends the accountants' pack from this page by email, the two accountants the pack mail goes to also get a short
#       WhatsApp: the month's pack (bank statements, card statements, income sheets) was emailed -- check mail;
#   (2) on the 1st of every month (09:05), his Yes Bank contact Vikrant and his ICICI contact Shadab each get a WhatsApp asking them
#       to mail last month's account statements. NOT an email: Vikrant's request mails are already scheduled in his own Gmail.
# The WhatsApp goes ONLY through the reception phone's queue -- Sanjeevni's S1261 door (reception_phone_queue.queue, kind 'pack',
# caller 'packs'; board line planned_S693_pack) -- never supplier_msg directly. The numbers are typed once by him on this page and kept
# in settings: the accountants' as the income tax page keeps them (tax.acct1_wa / tax.acct2_wa; accountant 1 falls back to Hemant's
# number on the GST box), the banks' as packs.wa_yes / packs.wa_icici; a number is answered back as its last 4 only, never printed.
# A message the door refuses for the hour (08:00-20:59 only) or a busy database waits in pack_wa and goes at the next hourly run
# (09:05-20:05, # S1289_PACK_WA); a bank ask missed on the 1st (the box down) is made up to the 5th; nothing is sent twice for one
# month and person. Its own table pack_wa (made on the first call, F-303); nothing else in finance.db is written by it.
S1289_KIND, S1289_CALLER = "pack", "packs"
S1289_BANKS = (("yes", "Yes Bank", "Vikrant (Yes Bank)"), ("icici", "ICICI Bank", "Shadab (ICICI Bank)"))
S1289_ACCTS = (("acct1", "Accountant 1", "Hemant Maurya"), ("acct2", "Accountant 2", ""))
S1289_RETRY = ("hours", "busy")                                       # the door's answers that a later run may clear
S1289_ASK_TO_DAY = 5                                                   # the bank asks are made up to the 5th of the month
S1289_ASKED = ("queued", "waiting", "new", "error")                    # a bank ask in one of these is made for the month (review 9)
_S1289_LABEL = dict([(c, l) for c, l, _d in S1289_ACCTS] + [(c, d) for c, _b, d in S1289_BANKS])


def _s1289_ensure(con):
    con.execute("CREATE TABLE IF NOT EXISTS pack_wa (id INTEGER PRIMARY KEY, month TEXT NOT NULL, who TEXT NOT NULL, what TEXT NOT NULL, "
                "name TEXT, body TEXT NOT NULL, status TEXT NOT NULL, note TEXT, msg_id INTEGER, made_at TEXT, tried_at TEXT, tries INTEGER NOT NULL DEFAULT 0)")


def _s1289_now():
    """IST wall clock, whatever the box's own zone (PACKS_WA_NOW pins it for the walk)."""
    v = os.environ.get("PACKS_WA_NOW", "")
    if v:
        try:
            return dt.datetime.fromisoformat(v)
        except ValueError:
            pass
    return (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=5, minutes=30)).replace(tzinfo=None, microsecond=0)


def _s1289_digits(v):
    d = re.sub(r"\D", "", str(v or ""))
    if len(d) == 10:
        d = "91" + d
    elif len(d) == 11 and d.startswith("0"):
        d = "91" + d[1:]
    return d if 12 <= len(d) <= 15 else ""


def _s1289_contacts(con):
    """[(code, label, name, number, source)] -- the two accountants, then the two banks. number '' when not set."""
    out = []
    for code, label, dname in S1289_ACCTS:
        name = str(_setting(con, "tax.%s_name" % code, "") or "") or dname
        num, src = _s1289_digits(_setting(con, "tax.%s_wa" % code, "")), "page"
        if not num and code == "acct1":
            num, src = _s1289_digits(_setting(con, "gst.hemant_wa", "")), "gst"
        out.append((code, label, name, num, src))
    for code, bank, dname in S1289_BANKS:
        name = str(_setting(con, "packs.wa_%s_name" % code, "") or "") or dname
        out.append((code, bank, name, _s1289_digits(_setting(con, "packs.wa_%s" % code, "")), "page"))
    return out


_S1289_DOOR = {}


def _s1289_door():
    """Sanjeevni's S1261 door, imported by path once per process (PACKS_WA_DOOR for the walk). None when it is not there."""
    p = os.environ.get("PACKS_WA_DOOR", os.path.join(HERE, "reception_phone_queue.py"))
    if p in _S1289_DOOR:
        return _S1289_DOOR[p]
    if not os.path.isfile(p):
        return None
    try:
        import importlib.util                                         # noqa: PLC0415
        s = importlib.util.spec_from_file_location("reception_phone_queue_s1289", p)
        m = importlib.util.module_from_spec(s)
        s.loader.exec_module(m)
        _S1289_DOOR[p] = m
        return m
    except Exception:                                                 # noqa: BLE001
        return None


def _s1289_mask(text):
    """Any run of five or more digits kept as its last 4 (review 7: a door's message may echo a number)."""
    return re.sub(r"\d{5,}", lambda m: "..." + m.group(0)[-4:], str(text or ""))


def s1289_pack_body(month):
    return ("Dr Manoj Agarwal: the accounts pack for %s (bank statements, card statements, income sheets) has been emailed to you -- "
            "please check your mail. Thank you." % _month_name(month))


def s1289_bank_body(bank, month):
    return ("Dr Manoj Agarwal: please mail me the %s statements of all my %s accounts. Thank you." % (_month_name(month), bank))


def _s1289_try(con, rid, door=None):
    """One attempt at row rid through the door. Returns the row's new status. Never raises; commits before the door (it writes on its own)."""
    r = con.execute("SELECT id, month, who, name, body, status, tries FROM pack_wa WHERE id=?", (rid,)).fetchone()
    if not r or r[5] not in ("waiting", "new"):
        return r[5] if r else "gone"
    num = {c[0]: c[3] for c in _s1289_contacts(con)}.get(r[2], "")
    now = _s1289_now()
    if not num:
        st, note, mid = "skipped", "number not set", None
    else:
        door = door if door is not None else _s1289_door()
        if door is None:
            st, note, mid = "waiting", "the reception phone door is not on this server", None
        else:
            con.commit()
            try:
                res = door.queue(kind=S1289_KIND, vendor=r[3] or _S1289_LABEL.get(r[2], r[2]), to=num, text=r[4], caller=S1289_CALLER,
                                 db_path=_db_path(con) or None, now=now)
            except Exception as ex:                                   # noqa: BLE001  (review 2: never retried -- it may have queued)
                res = dict(ok=False, error="error", message="the door failed (%s) -- not retried, look at the reception phone" % type(ex).__name__)
            if res.get("ok"):
                st, note, mid = "queued", "on the reception phone (#%s)%s" % (res.get("id"), " -- already" if res.get("already") else ""), res.get("id")
            elif res.get("error") in S1289_RETRY:
                st, note, mid = "waiting", "%s -- tried again at the next hourly run" % (res.get("message") or res.get("error")), None
            elif res.get("error") == "error":
                st, note, mid = "error", res.get("message"), None
            else:
                st, note, mid = "refused", "%s: %s" % (res.get("error"), str(res.get("message") or "")[:100]), None
    con.execute("UPDATE pack_wa SET status=?, note=?, msg_id=COALESCE(?, msg_id), tried_at=?, tries=tries+1 WHERE id=?",
                (st, _s1289_mask(note), mid, now.isoformat(sep=" "), rid))
    con.commit()
    return st


def _s1289_make(con, month, who, what, name, body):
    now = _s1289_now().isoformat(sep=" ")
    cur = con.execute("INSERT INTO pack_wa (month, who, what, name, body, status, made_at) VALUES (?,?,?,?,?,?,?)",
                      (month, who, what, name, body, "new", now))
    con.commit()
    return cur.lastrowid


def s1289_after_send(con, month, door=None):
    """After a pack mail went: one WhatsApp to each accountant for this send. Returns [(who, status)]. Never raises.
    Review 1: its OWN short connection (5 s patience) -- the request's connection is never committed or waited on here; a database
    too busy to take the rows now means no WhatsApp for this send (said in the answer), never a fault in the send."""
    out = []
    own = None
    try:
        own = sqlite3.connect(_db_path(con) or os.environ.get("FINANCE_DB") or os.path.join(HERE, "finance.db"), timeout=5)
        _s1289_ensure(own)
        own.commit()
        for code, _label, name, _num, _src in [c for c in _s1289_contacts(own) if c[0].startswith("acct")]:
            rid = _s1289_make(own, month, code, "pack_sent", name, s1289_pack_body(month))
            out.append((code, _s1289_try(own, rid, door)))
    except Exception as ex:                                           # noqa: BLE001
        out.append(("error", type(ex).__name__))
    finally:
        if own is not None:
            own.close()
    return out


_s1289_send_pack = send_pack


def send_pack(con, u, month):                        # noqa: F811 -- api_send reads this name; S1289 adds the accountants' WhatsApp
    body, code = _s1289_send_pack(con, u, month)
    if code == 200 and body.get("ok"):
        wa = s1289_after_send(con, month)
        body = dict(body, whatsapp=[dict(who=w, status=s) for w, s in wa])
    return body, code


def s1289_run(con=None, today=None, door=None):
    """The hourly run (09:05-20:05, # S1289_PACK_WA): the bank asks from the 1st to the 5th (once per month and bank), then every row
    still waiting from the last three days. Prints one line; never raises. Returns a dict."""
    own = con is None
    out = dict(asked=[], retried=[], error=None)
    try:
        if own:
            con = sqlite3.connect(os.environ.get("FINANCE_DB", os.path.join(HERE, "finance.db")), timeout=30)
        _s1289_ensure(con)
        now = _s1289_now()
        today = today or now.date()
        month = _prev_month(today.strftime("%Y-%m"))
        made = set()
        if 1 <= today.day <= S1289_ASK_TO_DAY:
            contacts = {c[0]: c for c in _s1289_contacts(con)}
            for code, bank, _dname in S1289_BANKS:
                q = "SELECT 1 FROM pack_wa WHERE month=? AND who=? AND what='bank_ask' AND (status IN (%s) OR substr(made_at,1,10)=?)" % ",".join("?" * len(S1289_ASKED))
                if con.execute(q, (month, code) + S1289_ASKED + (today.isoformat(),)).fetchone():   # asked, or tried today already
                    continue
                rid = _s1289_make(con, month, code, "bank_ask", contacts[code][2], s1289_bank_body(bank, month))
                made.add(rid)
                out["asked"].append((code, _s1289_try(con, rid, door)))
        since = (today - dt.timedelta(days=3)).isoformat()
        for (rid,) in con.execute("SELECT id FROM pack_wa WHERE (status='waiting' AND substr(made_at,1,10)>=?) OR (status='new' AND substr(made_at,1,10)=?) "
                                  "ORDER BY id", (since, today.isoformat())).fetchall():
            if rid in made:
                continue
            out["retried"].append((rid, _s1289_try(con, rid, door)))
        print("PACK_WA S1289 %s: bank asks %s . retried %s" % (
            now.strftime("%Y-%m-%d %H:%M"), ",".join("%s=%s" % a for a in out["asked"]) or "none",
            ",".join("#%s=%s" % a for a in out["retried"]) or "none"))
    except Exception as ex:                                           # noqa: BLE001
        out["error"] = type(ex).__name__
        print("PACK_WA S1289 ERROR %s" % type(ex).__name__)
    finally:
        if own and con is not None:
            con.close()
    return out


@bp.route("/finance/packs/api/wa")
def api_s1289_wa():
    """S1289: the WhatsApp card -- who is set (last 4 only) and the last messages."""
    u, err = _owner()
    if err:
        return err
    con = _db()
    _s1289_ensure(con)
    cs = [dict(code=c[0], label=c[1], name=c[2], set=bool(c[3]), ends=c[3][-4:] if c[3] else "", source=c[4]) for c in _s1289_contacts(con)]
    rows = [dict(month=r[0], who=r[1], what=r[2], name=r[3], status=r[4], note=r[5], at=str(r[6] or r[7] or "")[:16])
            for r in con.execute("SELECT month, who, what, name, status, note, tried_at, made_at FROM pack_wa ORDER BY id DESC LIMIT 12")]
    return jsonify(ok=True, contacts=cs, rows=rows)


@bp.route("/finance/packs/api/wa/number", methods=["POST"])
def api_s1289_number():
    """S1289: a name and a WhatsApp number for accountant 1 or 2 (shared with the income tax page) or Vikrant / Shadab. Last 4 back."""
    u, err = _owner()
    if err:
        return err
    b = request.get_json(silent=True) or {}
    code = str(b.get("code") or "")
    if code not in ("acct1", "acct2", "yes", "icici"):
        return jsonify(ok=False, error="bad_request"), 400
    raw = str(b.get("number") or "").strip()
    clear = b.get("clear") is True
    num = None                                                         # None: the number is left as it is (a name alone was saved)
    if clear:
        num = ""
    elif raw:
        num = _s1289_digits(raw)
        if not re.fullmatch(r"91[6-9]\d{9}", num):
            return jsonify(ok=False, error="bad_number", message="A 10-digit Indian mobile number, please."), 400
    name = " ".join(str(b.get("name") or "").split())[:60]
    con = _db()
    _s1289_ensure(con)
    kn, kv = (("tax.%s_name" % code, "tax.%s_wa" % code) if code.startswith("acct") else ("packs.wa_%s_name" % code, "packs.wa_%s" % code))
    shown = {c[0]: c[2] for c in _s1289_contacts(con)}.get(code, "")      # review 13: the prefilled name, saved as it is, is not written
    pairs = ([(kn, name)] if (name and name != shown) else []) + ([(kv, num)] if num is not None else [])
    for k, v in pairs:
        if con.execute("UPDATE setting SET value=? WHERE key=?", (v, k)).rowcount == 0:
            con.execute("INSERT INTO setting (key, value) VALUES (?,?)", (k, v))
    con.commit()
    now = {c[0]: (c[3], c[4]) for c in _s1289_contacts(con)}.get(code, ("", ""))
    return jsonify(ok=True, code=code, name=name, ends=now[0][-4:] if now[0] else "", source=now[1])
