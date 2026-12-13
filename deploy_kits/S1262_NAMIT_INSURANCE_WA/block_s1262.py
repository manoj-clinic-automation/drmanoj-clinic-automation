

# ============================================================================================== S1262_NAMIT_INSURANCE_WA
# S1262 (Scan App S684, 13-Dec-2026; his FINAL 19:43 12-Dec on mock-up HgW88RiUnNPrFeGxXU61VB, his word 13:14 13-Dec): the scooty and the
# bike's insurance -- a WhatsApp to Namit on Variety Stationers' number from the reception phone, one month before the expiry and again
# 7 days before, with no tap from anyone. Cars stay on the Renewals list as now. The message goes through the pharmacy chat's door
# /root/finance/reception_phone_queue.py (S1261: kind 'renewal', caller 'renewals_one'; 08:00-20:59 IST only). Each stage is sent once
# per expiry date (table renewal_wa); a renewed paper (a new date) starts again. Switch renewal_wa.on -- OFF until his tap on the
# Switches card. CLI: --wa <assets.db> (the hourly run, 09:23-20:23) | --wa-check <assets.db> (reads only; what is due, no sending).
S1262 = "S1262"
WA_KEY_S1262 = "renewal_wa.on"
WA_VEH_S1262 = ("scooty", "bike")
WA_VENDOR_S1262 = "Variety Stationers"
WA_RPQ_S1262 = os.environ.get("RECEPTION_PHONE_QUEUE", "/root/finance/reception_phone_queue.py")
WA_DDL_S1262 = ("CREATE TABLE IF NOT EXISTS renewal_wa(item_id INTEGER NOT NULL, stage TEXT NOT NULL, expires_on TEXT NOT NULL, at TEXT NOT NULL, "
                "msg_id INTEGER, status TEXT NOT NULL DEFAULT '', PRIMARY KEY(item_id, stage, expires_on))")
WA_WHAT_S1262 = ("Scooty and bike insurance: a WhatsApp to Namit (Variety Stationers) from the reception phone, "
                 "1 month and 7 days before the expiry. Cars stay on the Renewals list.")


def s1262_on(db):
    try:
        r = db.execute("SELECT value FROM settings WHERE key=?", (WA_KEY_S1262,)).fetchone()
    except sqlite3.Error:
        return False
    return bool(r) and str(r[0] or "").strip().lower() in ("on", "1", "yes", "true")


def s1262_number(db):
    """Variety Stationers' phone from the Vendors page (read only); never printed."""
    try:
        for r in db.execute("SELECT name, phone FROM vendors WHERE phone IS NOT NULL AND phone<>'' ORDER BY id"):
            if re.match(r"\s*variety\b", r[0] or "", re.I):
                return r[1] or ""
    except sqlite3.Error:
        pass
    return ""


def s1262_stage(exp_iso, on):
    """('1m' | '7d' | None, days left): '1m' from one month before the expiry; '7d' inside the last 7 days; nothing once expired."""
    exp = datetime.date.fromisoformat(exp_iso)
    d = (exp - on).days
    if d < 0:
        return None, d
    if d <= 7:
        return "7d", d
    if on >= add_months(exp, -1):
        return "1m", d
    return None, d


def s1262_text(v, r, stage, d):
    name = v["name"] + ((" (%s)" % v["model"]) if v["model"] else "")
    l4 = (v["last4"] or r["last4"] or "").strip()
    reg = (", gaadi no. …%s" % l4) if l4 else ""
    left = "lagbhag 1 mahina baaki hai" if stage == "1m" else ("aaj aakhri din hai" if d == 0 else "sirf %d din baaki hain" % d)
    return ("Namaste Namit ji,\nDr Manoj Agarwal Clinic: hamari %s%s ka insurance %s ko khatam ho raha hai — %s.\n"
            "Kripya renewal karwa dein aur nayi policy bhej dein.\nDhanyavaad." % (name, reg, dmy(r["expires_on"]), left))


def s1262_due(db, on=None):
    """[(row, vehicle, stage, days)] still to send: the scooty's and the bike's open insurance rows, each stage once per expiry date."""
    on = on or today()
    out = []
    for vk in WA_VEH_S1262:
        v = _vehicle(db, vk)
        if v is None:
            continue
        for r in vehicle_rows(db, v, "ins"):
            st, d = s1262_stage(r["expires_on"], on)
            if st and not db.execute("SELECT 1 FROM renewal_wa WHERE item_id=? AND stage=? AND expires_on=?", (r["id"], st, r["expires_on"])).fetchone():
                out.append((r, v, st, d))
    return out


def _s1262_queue_mod():
    import importlib.util as _u
    s = _u.spec_from_file_location("reception_phone_queue", WA_RPQ_S1262)
    q = _u.module_from_spec(s)
    s.loader.exec_module(q)
    return q


def s1262_run(db_path, on=None, now_dt=None, out=print):
    """The hourly run. Switch off -> nothing. A refusal (hours, busy, off, no number) records nothing: the next run tries again."""
    db = sqlite3.connect(db_path, timeout=30)
    db.row_factory = sqlite3.Row
    try:
        db.execute(WA_DDL_S1262)
        db.commit()
        if not s1262_on(db):
            out("renewal_wa %s: switched OFF -- nothing sent" % S1262)
            return 0
        due = s1262_due(db, on)
        if not due:
            out("renewal_wa %s: nothing due" % S1262)
            return 0
        num, q = s1262_number(db), _s1262_queue_mod()
        for r, v, st, d in due:
            kw = {"now": now_dt} if now_dt is not None else {}
            res = q.queue(kind="renewal", vendor=WA_VENDOR_S1262, to=num, text=s1262_text(v, r, st, d), caller="renewals_one", **kw)
            if res.get("ok"):
                db.execute("INSERT OR IGNORE INTO renewal_wa(item_id, stage, expires_on, at, msg_id, status) VALUES(?,?,?,?,?,?)",
                           (r["id"], st, r["expires_on"], now_s(), res.get("id"), res.get("status") or ""))
                db.commit()
                out("renewal_wa %s: %s insurance (%s, %s) queued as message %s%s" % (S1262, v["name"], dmy(r["expires_on"]), st, res.get("id"),
                                                                                    " (already)" if res.get("already") else ""))
            else:
                out("renewal_wa %s: %s insurance (%s, %s) NOT queued: %s" % (S1262, v["name"], dmy(r["expires_on"]), st, res.get("error")))
        return 0
    finally:
        db.close()


def s1262_check(db_path, on=None):
    """Reads only: the switch, whether a number is there (not shown), each two-wheeler's insurance row and its next WhatsApp."""
    db = sqlite3.connect("file:%s?mode=ro" % db_path, uri=True, timeout=10)
    db.row_factory = sqlite3.Row
    try:
        on = on or today()
        lines = ["switch %s · Variety's number %s" % ("ON" if s1262_on(db) else "OFF", "there" if re.sub(r"\D", "", s1262_number(db)) else "MISSING")]
        for vk in WA_VEH_S1262:
            v = _vehicle(db, vk)
            if v is None:
                lines.append("%s: no such vehicle" % vk)
                continue
            rs = vehicle_rows(db, v, "ins")
            if not rs:
                lines.append("%s: no insurance row on the Renewals list" % v["name"])
            for r in rs:
                exp = datetime.date.fromisoformat(r["expires_on"])
                st, d = s1262_stage(r["expires_on"], on)
                nxt = ("due now (%s)" % st) if st else ("next on %s" % dmy(add_months(exp, -1).isoformat()) if d > 7 else "expired")
                lines.append("%s insurance till %s -- %s" % (v["name"], dmy(r["expires_on"]), nxt))
        return lines
    finally:
        db.close()


_s1262_init_old = init


def init(ar):                                                         # noqa: F811  (S1262: re-bound -- the old mount, then the switch's words)
    v = _s1262_init_old(ar)
    try:
        import switches as _sw1262
        _sw1262.register(WA_KEY_S1262, "Insurance WhatsApp to Namit", "Machines, vehicles & repairs", WA_WHAT_S1262, "off")
    except Exception as ex:                                          # noqa: BLE001
        print("renewals_one S1262: the switch was not described on the card (%r)" % ex, file=sys.stderr)
    return v


if __name__ == "__main__" and sys.argv[1:2] in (["--wa"], ["--wa-check"]):
    if len(sys.argv) < 3:
        print("usage: renewals_one.py --wa | --wa-check <assets.db>")
        sys.exit(2)
    if sys.argv[1] == "--wa":
        sys.exit(s1262_run(sys.argv[2]))
    print("\n".join(s1262_check(sys.argv[2])))
    sys.exit(0)
