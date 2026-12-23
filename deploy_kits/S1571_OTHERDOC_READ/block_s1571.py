

# ---- S1571 (23-Dec-2026, the Scan App chat's session 763, kit S1571_OTHERDOC_READ; his 'Proceed' 18:50 IST) -----------------------------
#  A bill scanned on the Other document lane by mistake (B-0470, Jugnu, 23-Dec; B-0234, 27-Oct) was never read: that lane is never put to
#  the reader (D747). otherdoc_read.py (cron, every 10 minutes) looks at each such paper ON OUR OWN SERVER first (local text reading,
#  nothing sent out) and writes its verdict into otherdoc_gate: 'bill' | 'not_bill' | 'private' | 'cannot'. Here, guarded:
#   1. _s601_asked widened a third time: a paper whose verdict is 'bill' is read like any bill (a person's section never is).
#   2. 'where it sits': an Other document paper not read says why ('being checked', 'not a bill', 'kept private') -- never the false
#      'Read failed -- scan again'.
#   3. its switch 'odr.on' on the one Switches card (ON when absent).
#  Absent table or any error: the app behaves exactly as before. Undo: the kit's README line.
KIT_S1571 = "S1571_OTHERDOC_READ"
S1571_PRIVATE = ("personal", "resume", "patient_paper")
S1571_WORDS = {None: ("Other document \u2014 being checked", "desk"),
               "bill": ("Other document \u2014 a bill: being read", "desk"),
               "not_bill": ("Other document \u2014 not a bill, not read", "off"),
               "private": ("Other document \u2014 kept private, not read", "off"),
               "cannot": ("Other document \u2014 not read: look at the paper", "desk")}
try:
    def _s1571_ensure():
        _d = sqlite3.connect(DB_PATH)
        try:
            _d.execute("CREATE TABLE IF NOT EXISTS otherdoc_gate (bill_id INTEGER PRIMARY KEY, verdict TEXT NOT NULL DEFAULT '', "
                       "why TEXT NOT NULL DEFAULT '', engine TEXT NOT NULL DEFAULT '', tries INTEGER NOT NULL DEFAULT 0, "
                       "result TEXT NOT NULL DEFAULT '', moved_to TEXT NOT NULL DEFAULT '', at TEXT NOT NULL DEFAULT '')")
            _d.commit()
        finally:
            _d.close()
    _s1571_ensure()

    def _s1571_verdict(bid):
        """The gate's verdict for one paper, '' when none or on any error. Its own short connection (called from threads)."""
        try:
            _d = sqlite3.connect(DB_PATH)
            try:
                _r = _d.execute("SELECT verdict FROM otherdoc_gate WHERE bill_id=?", (bid,)).fetchone()
            finally:
                _d.close()
            return (_r[0] or "") if _r else ""
        except sqlite3.Error:
            return ""

    _s601_asked_before_s1571 = _s601_asked

    def _s601_asked(bid):                                                                 # noqa: F811 -- S1571
        """S731's test, widened by S1571: also a paper on Other document that our own server's text check found to be a bill
        (otherdoc_gate verdict 'bill'), never one in a person's section. _s550_claude, _s601_retry, _s618_lie read this name."""
        if _s601_asked_before_s1571(bid):
            return True
        try:
            if _s1571_verdict(bid) != "bill":
                return False
            _d = sqlite3.connect(DB_PATH); _d.row_factory = sqlite3.Row
            try:
                _r = _d.execute("SELECT lane, kind, subgroup FROM bills WHERE id=?", (bid,)).fetchone()
            finally:
                _d.close()
            if not _r or (_r["subgroup"] or "") in S1571_PRIVATE:
                return False
            return True
        except Exception:                                                                 # noqa: BLE001
            return False

    _s737_where_fn_before_s1571 = _s737_where_fn

    def _s737_where_fn(db, owner):                                                        # noqa: F811 -- S1571: honest words
        inner = _s737_where_fn_before_s1571(db, owner)
        try:
            gate = {r[0]: (r[1] or "") for r in db.execute("SELECT bill_id, verdict FROM otherdoc_gate")}
        except sqlite3.Error:
            return inner

        def where(b):
            w = inner(b)
            try:
                if (isinstance(w, tuple) and str(w[0]).startswith("Read failed")
                        and (b["lane"] or KIND_LANE.get(b["kind"], "clinic")) == "other_doc"
                        and (b["subgroup"] or "") not in S1571_PRIVATE):
                    return S1571_WORDS.get(gate.get(b["id"]) or None, w)
            except Exception:                                                             # noqa: BLE001
                pass
            return w
        return where

    try:
        _s1571_sw = _sys.modules.get("switches")
        if _s1571_sw is not None and hasattr(_s1571_sw, "register"):
            _s1571_sw.register("odr.on", "Read bills filed under Other document", "Scanning & papers",
                               "A paper on Other document that looks like a bill (checked on our own server, nothing sent) is read; "
                               "an unsorted one from a known supplier goes to that supplier's usual lane. Private papers never.", "on")
    except Exception as _ex:                                                              # noqa: BLE001
        print("S1571 switch: %s" % _ex, file=_sys.stderr)
except Exception as _ex_s1571:                                                            # noqa: BLE001
    print("S1571 NOT mounted: %s" % _ex_s1571, file=_sys.stderr)
# ---- S1571 end --------------------------------------------------------------------------------------------------------------------------
