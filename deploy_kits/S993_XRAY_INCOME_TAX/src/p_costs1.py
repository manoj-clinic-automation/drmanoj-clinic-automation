# ============================================================================================ his X-ray running costs (S992, D1133)
# Two tables of this module's own, made here and nowhere else: xray_cost_setting (key, value_text, set_by, set_at) holds his
# settings; xray_cost_audit (key, old, new, who, when) holds every change, the install seed included (who='seed'). The owner (manoj)
# alone sets them, from 'My X-ray costs' on Income & costs. The Scan App's bills are never summed here: they come to his browser by
# its read-only feed and are added there, line by line, beside these.
COST_SEED = (("staff_month", "35000"), ("power_month", "3000"), ("clean_month", "500"), ("envelope_each", "4"),
             ("other_month", "0"), ("interest_pct", "7"), ("fund_price", "1200000"), ("fund_due", "2033-07"),
             ("fund_from", "2026-11"),
             ("capital", '[["Fuji FDR system", 1200000, "2023-07", 3], ["Room AC", 30000, "2023-07", 3]]'),
             ("tax_deemed_pct", "50"), ("tax_slab_pct", "30"), ("tax_cess_pct", "4"))
# S993 (his words 13:53 + 13:58 29-Nov): income tax as an X-ray cost -- section 44ADA, receipts and total income under Rs 50 lakh:
# tax = income x the taxed share (50 %) x the slab (30 %) x (1 + cess 4 %); no surcharge. A variable cost: it rises with every X-ray.
COST_NUM = ("staff_month", "power_month", "clean_month", "envelope_each", "other_month", "interest_pct", "fund_price",
            "tax_deemed_pct", "tax_slab_pct", "tax_cess_pct")
_YM_RE = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")
MAX_CAPITAL = 8


def ensure_cost(con):
    """The two tables, and his settings seeded ONCE from the design's defaults (both tables empty), each seed row audited
    who='seed'. Idempotent; commits."""
    con.execute("CREATE TABLE IF NOT EXISTS xray_cost_setting (key TEXT PRIMARY KEY, value_text TEXT NOT NULL, "
                "set_by TEXT NOT NULL, set_at TEXT NOT NULL)")
    con.execute("CREATE TABLE IF NOT EXISTS xray_cost_audit (id INTEGER PRIMARY KEY AUTOINCREMENT, key TEXT NOT NULL, "
                "old_text TEXT, new_text TEXT, who TEXT NOT NULL, at TEXT NOT NULL)")
    con.commit()

    def missing():
        have = {r[0] for r in con.execute("SELECT key FROM xray_cost_setting")}
        return [(k, v) for k, v in COST_SEED if k not in have]
    if not missing():
        return
    con.execute("BEGIN IMMEDIATE")                                     # two first opens at once seed once
    try:
        todo = missing()                                               # an empty store gets them all; a store from S992 its new keys
        if todo:
            at = XF._stamp()
            for k, v in todo:
                con.execute("INSERT OR IGNORE INTO xray_cost_setting (key, value_text, set_by, set_at) VALUES (?,?,?,?)", (k, v, "seed", at))
                con.execute("INSERT INTO xray_cost_audit (key, old_text, new_text, who, at) VALUES (?,NULL,?,?,?)", (k, v, "seed", at))
        con.commit()
    except Exception:                                                  # noqa: BLE001
        con.rollback()
        raise


def cost_settings(con):
    """His settings, parsed: a figure is None when not set (blank) or not readable; months 'YYYY-MM'; capital a list of
    {name, price, bought, years}. ok False when the tables cannot be read at all."""
    S = {"raw": {}, "saved": False, "ok": False}
    try:
        ensure_cost(con)
        for r in con.execute("SELECT key, value_text FROM xray_cost_setting"):
            S["raw"][r[0]] = r[1]
        S["saved"] = con.execute("SELECT 1 FROM xray_cost_audit WHERE who<>'seed' LIMIT 1").fetchone() is not None
        S["ok"] = True
    except sqlite3.Error:
        pass
    raw = S["raw"]
    for k in COST_NUM:
        v = str(raw.get(k) or "").strip()
        try:
            f = float(v)
            S[k] = f if (f >= 0 and math.isfinite(f)) else None
        except ValueError:
            S[k] = None
    for k in ("fund_due", "fund_from"):
        v = str(raw.get(k) or "").strip()
        S[k] = v if _YM_RE.match(v) else None
    caps = []
    try:
        lst = json.loads(raw.get("capital") or "[]")
    except ValueError:
        lst = []
    for it in (lst if isinstance(lst, list) else []):
        if not isinstance(it, (list, tuple)):
            continue
        try:
            name, price, bought, years = str(it[0]).strip()[:40], float(it[1]), str(it[2]), int(it[3])
        except (TypeError, ValueError, IndexError, KeyError, OverflowError):
            continue
        if name and price > 0 and math.isfinite(price) and _YM_RE.match(bought) and 1 <= years <= 30:
            caps.append({"name": name, "price": price, "bought": bought, "years": years})
    S["capital"] = caps
    return S


def _ym_n(ym):
    return int(ym[:4]) * 12 + int(ym[5:7]) - 1


def _ym_of(n):
    return "%04d-%02d" % (n // 12, n % 12 + 1)


def _mw(ym):
    return "%s %s" % (MON[int(ym[5:7]) - 1], ym[:4])


def annuity_month(price, rate_pct, years):
    """The level monthly charge that pays back price WITH interest in `years` (his word 11:53): price x r / (1 - (1 + r)^-n) / 12."""
    r = rate_pct / 100.0
    return price * r / (1 - (1 + r) ** (-years)) / 12.0 if r > 0 else price / (years * 12.0)


def fund_month(price, rate_pct, months):
    """The level monthly set-aside that grows to price in `months`, earning the year's rate (his word 11:57): P x i / ((1+i)^n - 1),
    i = (1 + r)^(1/12) - 1."""
    i = (1 + rate_pct / 100.0) ** (1 / 12.0) - 1
    return price * i / ((1 + i) ** months - 1) if i > 0 else price / float(months)


def _revenue(con):
    """{ym: (X-ray paise, clinic paise)} from the Docterz day reports (clinic_day_revenue: cons + xray + proc)."""
    out = {}
    try:
        for r in con.execute("SELECT substr(business_date,1,7), SUM(xray_amount_p), SUM(cons_amount_p + xray_amount_p + proc_amount_p) "
                             "FROM clinic_day_revenue GROUP BY 1"):
            if r[0] and r[2]:
                out[r[0]] = (int(r[1] or 0), int(r[2]))
    except sqlite3.Error:
        pass
    return out


def staff_share(rev, ym):
    """(share, how): X-ray revenue / clinic revenue of the month ('month'); no report that month -> the three months before it
    that have one, added up ('last3'); none -> (None, None)."""
    if ym in rev and rev[ym][1] > 0:
        return rev[ym][0] * 1.0 / rev[ym][1], "month"
    n = _ym_n(ym)
    x = t = 0
    for k in range(1, 4):
        p = rev.get(_ym_of(n - k))
        if p:
            x, t = x + p[0], t + p[1]
    if t > 0:
        return x * 1.0 / t, "last3"
    return None, None


def _r2(v):
    return round(float(v), 2)


def month_costs(S, rev, ym, n, inc=None, inc_bad=False):
    """One month's lines, in his order (D1133). Each line [label, tag, rupees, muted]; a 'bill:<key>' tag is a Scan App figure the
    browser fills from the feed (films, papers, machines, batteries) -- never summed here. Returns (variable, fixed, notes)."""
    v, f, notes, unset = [], [], [], 0
    v.append(["X-ray films", "bill:films", None, 0])
    env = S.get("envelope_each")
    if env is None:
        v.append(["Envelopes · not set", "yours", 0, 1])
        unset += 1
    elif n is None:
        v.append(["Envelopes · no X-ray count for this month", "yours", 0, 1])
    else:
        v.append(["Envelopes · %d × Rs %s" % (n, _fig(env)), "yours", _r2(n * env), 0])
    v.append(["Papers marked for X-ray", "bill:papers", None, 0])
    td, ts, tc = S.get("tax_deemed_pct"), S.get("tax_slab_pct"), S.get("tax_cess_pct")
    if td is None or ts is None or tc is None:
        v.append(["Income tax \u00b7 not set", "yours", 0, 1])
        unset += 1
    elif inc_bad:
        v.append(["Income tax \u00b7 income not read", "yours", 0, 1])
        notes.append("This month's income could not be read just now: the costs are without the income tax.")
    elif inc is not None:
        v.append(["Income tax \u00b7 %s%% of income at %s%% + %s%% cess (44ADA)" % (_fig(td), _fig(ts), _fig(tc)), "yours",
                  _r2(inc * td / 100.0 * ts / 100.0 * (1 + tc / 100.0)), 0])
    r = S.get("interest_pct")
    fp, fd, ff = S.get("fund_price"), S.get("fund_due"), S.get("fund_from")
    if fp is None or fd is None or ff is None or r is None:
        f.append(["Replacement fund · not set", "yours", 0, 1])
        unset += 1
    elif _ym_n(ff) <= _ym_n(ym) < _ym_n(fd):
        f.append(["Replacement fund · next machine %s" % _mw(fd), "yours", _r2(fund_month(fp, r, _ym_n(fd) - _ym_n(ff))), 0])
    st = S.get("staff_month")
    if st is None:
        f.append(["Staff · not set", "yours", 0, 1])
        unset += 1
    else:
        sh, how = staff_share(rev, ym)
        if sh is None:
            f.append(["Staff · X-ray share not known (no Docterz day report)", "yours", 0, 1])
            notes.append("No Docterz day report for this month or the three before it: the staff share is left out.")
        elif how == "last3":
            f.append(["Staff · %d%% of %s (the last three months' share)" % (int(round(sh * 100)), _rs(st * 100)), "yours", _r2(st * sh), 0])
            notes.append("No Docterz day report for this month yet: the staff share uses the last three months.")
        else:
            f.append(["Staff · %d%% of %s" % (int(round(sh * 100)), _rs(st * 100)), "yours", _r2(st * sh), 0])
    f.append(["AMC and service", "bill:machines", None, 0])
    for key, label in (("power_month", "Electricity and generator"),):
        x = S.get(key)
        f.append([label + (" · not set" if x is None else ""), "yours", 0 if x is None else _r2(x), 1 if x is None else 0])
        unset += x is None
    f.append(["Batteries", "bill:batteries", None, 0])
    x = S.get("clean_month")
    f.append(["Cleaning and maintenance" + (" · not set" if x is None else ""), "yours", 0 if x is None else _r2(x), 1 if x is None else 0])
    unset += x is None
    caps = S.get("capital") or []
    if caps:
        if r is None:
            f.append(["Bought once · interest not set", "yours", 0, 1])
        else:
            s0 = min(_ym_n(c["bought"]) for c in caps)
            s1 = max(_ym_n(c["bought"]) + c["years"] * 12 for c in caps) - 1
            tot = sum(annuity_month(c["price"], r, c["years"]) for c in caps
                      if _ym_n(c["bought"]) <= _ym_n(ym) < _ym_n(c["bought"]) + c["years"] * 12)
            names = " and ".join(c["name"] for c in caps)
            f.append(["%s · paid back with interest, %s – %s" % (names, _mw(_ym_of(s0)), _mw(_ym_of(s1))), "",
                      _r2(tot), 0 if tot else 1])
    x = S.get("other_month")
    f.append(["Other (your estimate)" + (" · not set" if x is None else ""), "yours", 0 if x is None else _r2(x), 1 if x is None else 0])
    unset += x is None
    if not S.get("ok"):
        notes.append("Your running costs could not be read just now: these costs are without them.")
    elif unset:
        notes.append("Some of your running costs are not set (My X-ray costs): the totals are without them.")
    return v, f, notes


def cost_model(con, CL, months, today, inc=None, err=None):
    """{'m': {ym: {name, mname, n, inc, v, f, notes}}, 'set', 'saved'} for the months asked. inc / err as page_costs reads them;
    read here when not given."""
    S = cost_settings(con)
    rev = _revenue(con)
    out = {"m": {}, "set": bool(S.get("ok")), "saved": bool(S.get("saved"))}
    for ym in months:
        e, bad = None, False
        if inc is not None:
            e, bad = inc.get(ym), (ym in (err or set()))
        elif CL is not None:
            try:
                e = income_month(con, CL, ym, today)
            except Exception:                                          # noqa: BLE001
                e, bad = None, True
        n = e["n"] if e else None
        try:
            v, f, notes = month_costs(S, rev, ym, n, (e["income_p"] / 100.0) if (e and not bad) else None, bad)
        except Exception:                                              # noqa: BLE001
            v = [["X-ray films", "bill:films", None, 0], ["Papers marked for X-ray", "bill:papers", None, 0]]
            f = [["AMC and service", "bill:machines", None, 0], ["Batteries", "bill:batteries", None, 0]]
            notes = ["Your running costs could not be worked out just now: these costs are without them."]
        frac, fx_full = 1.0, None
        if ym == today.isoformat()[:7]:
            dim = _month_end(ym).day
            frac = today.day / float(dim)
            fx_full = _r2(sum(x[2] for x in f if x[1] in ("yours", "")))
            if frac < 1:
                part = "%d of %d days" % (today.day, dim)
                f = [([x[0] + " · " + part, x[1], _r2(x[2] * frac), x[3]] if (x[1] in ("yours", "") and x[2]) else x) for x in f]
                notes = notes + ["This month so far: your fixed running costs are counted for %s; the break-even is the whole "
                                 "month's, against the X-rays the month is on course for." % part]
        out["m"][ym] = {"name": _month_name(ym, today), "mname": MONTHS[int(ym[5:7]) - 1], "n": n,
                        "inc": "err" if bad else (e["income_p"] if e else None), "v": v, "f": f, "notes": notes,
                        "frac": round(frac, 6), "fxfull": fx_full}
    return out


def _cm_json(model):
    return ("<script type='application/json' id='xp-cm'>%s</script>"
            % json.dumps(model, ensure_ascii=True, separators=(",", ":")).replace("</", "<\\/"))


