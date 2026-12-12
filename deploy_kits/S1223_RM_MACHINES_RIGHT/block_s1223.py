# ====================================================================================================== S1223_RM_MACHINES_RIGHT
# The owner's words 05:00-05:14 IST 12-Dec-2026 on the live quick log (S1220 + S1222):
#   "Ups - many online and other ups not listed here" . "lab machine - the suppliers names are written" . "clinic machine - fdr amc ?" .
#   "Xray - it has FDR (the detector panel with its batteries and charger cable and laptop), along with its own router ..., dpx printer,
#   and xray machine" . "Ift and traction are in clinic, in physiotherapy" . "Mobiles 1 and 2 - need to name them properly too" .
#   "why have you mentioned batteries seperately" . "how to replace batteries in this flow" . "on opening a item, back navigation button
#   is missing" . "Any new ups comes with fitted battery".
# What this block does (read from the live records 05:0x, read only):
#   THE LIST  UPS and inverters come from the Batteries page's own places (battery_place: Online UPS, Small UPS, Generator and inverters),
#             each one line ('Online UPS — Digital X-ray', 'Small UPS — Medical PC', 'Clinic inverter'); a place tied to a machine already
#             listed is not listed twice, and the 'Generator' place is the genset's. The battery records in Machines (Bike battery, FDR
#             battery ...) are NOT listed: a battery is worked on as 'Battery' on its vehicle / UPS / machine. The X-ray family (x-ray, FDR,
#             DPX) and physiotherapy (IFT, traction, physio) go under Clinic machine.
#   BATTERY   'Battery' ticked on an item that has a battery place (its own UPS / inverter place; a vehicle's; the genset's 'Generator'; the
#             FDR panel's) asks 'New battery fitted' (on by default), make / model, warranty months: the Save records it on the Batteries
#             page through batteries.save_fit -- the page's own save, its rules (the old battery to history), in the same transaction.
#   UPS RULE  A UPS comes with its battery fitted: a UPS place tied to a machine, with no battery on record, gets one -- fitted on the
#             machine's purchase date, or on its B.L. statement line's date (stmt_allot 'added'), with that line's warranty. At start, after
#             the Batteries page makes a place, and at the installer's data step. Idempotent; a place with any battery is never touched.
#   BACK      '‹ Back' at the top of the quick log (the form -> the machine list -> the R&M page); the phone's own back gesture does the same.
#   REGISTER  (the installer's data step, once, idempotent; each row's old name kept in its notes): 'FDR AMC' -> 'X-ray — FDR detector panel
#             (Fujifilm FDR SE Lite C35)' (its AMC B-0203 covers the FDR SE Lite C35 and the DPX Smart); 'X RAY LAPTOP' -> 'X-ray — laptop';
#             'Ift' -> 'Physiotherapy — IFT machine'; 'Traction' -> 'Physiotherapy — traction unit'; the two 'Mobile' by their model (their
#             serial field); the two 'Beetel telephone' by their purchase date; added beside the FDR (its place): 'X-ray — machine',
#             'X-ray — DPX Smart printer (Fujifilm)', 'X-ray — router' (details to come). His 05:43: the three supplier-named lab rows are
#             reagent purchases -> kind Consumable (off the list, kept); the lab's machines added at the lab's place (NK: 5-part cell
#             counter, Mini VIDAS, Lamuno Plus, Transasia Chem 7, Labmate ERP (under AMC); DTH: Transasia Chem 5, Transasia 3-part, Labmate ERP).
# Re-bound at load (F-2038): ensure (one column rm_job.bplace_id), qgroup, quick_items, quick_save, QUICK_TPL (counted anchors), init.
K15 = "S1223"
S1223_UPS_GRPS = ("online_ups", "small_ups", "gen_inv")
S1223_BP_FW = {"clinic": "clinic", "nk": "nk", "owner": "mk", "confirm": "clinic"}
_XRAY_RE = re.compile(r"(?i)(x-?\s?ray|\bfdr\b|\bdpx\b|physio|\bift\b|traction)")
_ensure_pre1223 = ensure


def ensure(db):
    _ensure_pre1223(db)
    if "bplace_id" not in {r[1] for r in db.execute("PRAGMA table_info(rm_job)")}:
        try:
            db.execute("ALTER TABLE rm_job ADD COLUMN bplace_id INTEGER")
        except sqlite3.OperationalError as ex:
            if "duplicate column" not in str(ex).lower():
                raise
    db.commit()


def _bmod():
    m = sys.modules.get("batteries")
    return m if (m is not None and getattr(m, "MOUNTED", False) and hasattr(m, "save_fit")) else None


def _is_battery_asset(a):
    return bool(re.search(r"(?i)batter", _jcol(a, "name", "") or "")) and (_jcol(a, "category", "") or "").startswith("Electrical")


_qgroup_pre1223 = qgroup


def qgroup(a, vehicle_ids):
    """S1222's name-first rule; the register's 'Lab Equipment' and the X-ray family / physiotherapy first."""
    if (_jcol(a, "category", "") or "").strip() == "Lab Equipment" and a["id"] not in vehicle_ids:
        return "lab"
    if (a["id"] not in vehicle_ids and _XRAY_RE.search(_jcol(a, "name", "") or "") and not _is_battery_asset(a)
            and not _APP_RE.search(_jcol(a, "name", "") or "")):                  # an AC in the X-ray room is an AC
        return "clinic"
    return _qgroup_pre1223(a, vehicle_ids)


def _bp_rows(db, owner):
    try:
        return [dict(r) for r in db.execute("SELECT * FROM battery_place WHERE active=1" + ("" if owner else " AND owner_only=0") + " ORDER BY sort, id")]
    except sqlite3.Error:
        return []


def _bp_for_asset(db, a, bps, vids):
    """The battery place a listed machine's 'Battery' work records into (None if it has none)."""
    for p in bps:
        if p.get("asset_id") == a["id"]:
            return p
    if a["id"] in vids:
        try:
            r = db.execute("SELECT battery_place_id FROM rm_vehicle WHERE asset_id=? AND active=1", (a["id"],)).fetchone()
        except sqlite3.Error:
            r = None
        if r and r[0]:
            return next((p for p in bps if p["id"] == r[0]), None)
    nm = (a["name"] or "").lower()
    if re.search(r"genset|generator", nm):
        return next((p for p in bps if p.get("seed_key") == "gen_inv.generator"), None)
    if re.search(r"\bfdr\b", nm):
        return next((p for p in bps if p["grp"] == "machine" and re.search(r"(?i)\bfdr\b", p["name"] or "")), None)
    return None


_quick_items_pre1223 = quick_items


def quick_items(db, owner):
    """S1222's items without the battery records, with the Batteries page's UPS / inverter places, each item with its battery place."""
    its = _quick_items_pre1223(db, owner)
    bps = _bp_rows(db, owner)
    try:
        vids = {r[0] for r in db.execute("SELECT asset_id FROM rm_vehicle WHERE active=1 AND asset_id IS NOT NULL")}
    except sqlite3.Error:
        vids = set()
    ids = [i["id"] for i in its if i["id"]]
    rows = {}
    for k in range(0, len(ids), 400):
        part = ids[k:k + 400]
        for a in db.execute("SELECT * FROM assets WHERE id IN (%s)" % ",".join("?" * len(part)), part):
            rows[a["id"]] = a
    out, used = [], set()
    for i in its:
        a = rows.get(i["id"]) if i["id"] else None
        if a is not None and _is_battery_asset(a):
            continue
        if a is not None:
            p = _bp_for_asset(db, a, bps, vids)
            if p is not None:
                used.add(p["id"])
                i = dict(i, bp=p["id"], bpw=p["name"], bpwm=p.get("warranty_months"))
        out.append(i)
    extra = []
    for p in bps:
        if p["grp"] not in S1223_UPS_GRPS or p["id"] in used or p.get("seed_key") == "gen_inv.generator":
            continue
        if p.get("asset_id") and "a%d" % p["asset_id"] in {x["k"] for x in out}:
            continue
        fw = S1223_BP_FW.get(p.get("payer") or "", "clinic")
        if fw == "mk" and not owner:
            continue
        nm = ("Online UPS — " if p["grp"] == "online_ups" else ("Small UPS — " if p["grp"] == "small_ups" else "")) + (p["name"] or "")
        extra.append({"k": "b%d" % p["id"], "id": None, "bplace": p["id"], "name": nm, "g": "power", "fw": fw, "where": PAYER_WORD[fw],
                      "place": nm[:80], "bp": p["id"], "bpw": nm, "bpwm": p.get("warranty_months")})
    mach = [x for x in out if x["id"]] + extra
    gi = {k: n for n, (k, _l, _w) in enumerate(QGROUPS)}
    mach.sort(key=lambda x: (gi.get(x["g"], 9), 0 if (x["g"] == "printers" and _ONLY_PRN_RE.search(x["name"] or "")) else 1, (x["name"] or "").lower()))
    return mach + [x for x in out if not x["id"]]


_quick_save_pre1223 = quick_save


def quick_save(db, owner, form, files):
    """S1220's save; a Batteries-page place's own job keeps its place id; 'Battery' + 'New battery fitted' -> the Batteries page's own save."""
    it = {i["k"]: i for i in quick_items(db, owner)}.get(str(form.get("item") or ""))
    newbat = it is not None and it.get("bp") and "Battery" in form.getlist("work") and (form.get("newbat") or "") == "1"
    B = _bmod() if newbat else None
    if newbat and B is None:
        raise Refused("The Batteries page is not running — untick 'New battery fitted', or try again in a minute.")
    jid = _quick_save_pre1223(db, owner, form, files)
    if it is not None and it.get("bplace"):
        db.execute("UPDATE rm_job SET bplace_id=? WHERE id=?", (it["bplace"], jid))
    if newbat:
        p = B.place(db, it["bp"])
        j = db.execute("SELECT * FROM rm_job WHERE id=?", (jid,)).fetchone()
        who_p = person(db, j["person_id"])
        f = {"fitted_on": j["work_date"] or _today().isoformat(), "brand": _txt(form.get("bat_brand"), 80),
             "warranty_months": str(form.get("bat_wm") or "").strip(), "price": "" if j["parts_rs"] is None else str(j["parts_rs"]),
             "supplier": who_p["name"] if who_p is not None else ""}
        try:
            fid = B.save_fit(db, p, f, owner, who=_who() or "system")
        except ValueError as e:
            raise Refused("Battery: %s" % e)
        _audit(db, jid, "battery_fitted_here", {"place": p["id"], "fit": fid})
    return jid


# ---- the UPS rule: a UPS comes with its battery fitted
def s1223_ups_fits(db, who="with the UPS (S1223)"):
    """A UPS place tied to a machine, with no battery on record: one fitted on the machine's purchase date, else its statement line's date.
    Returns a list of plain lines (what was recorded). No commit. Never touches a place that has any battery."""
    B = _bmod()
    if B is None:
        return []
    out = []
    for p in _bp_rows(db, True):
        if p["grp"] not in ("online_ups", "small_ups") or not p.get("asset_id"):
            continue
        if db.execute("SELECT 1 FROM battery_fit WHERE place_id=? AND voided_at=''", (p["id"],)).fetchone():
            continue
        a = db.execute("SELECT * FROM assets WHERE id=?", (p["asset_id"],)).fetchone()
        if a is None or (p.get("asset_created_at") and (a["created_at"] or "") != p["asset_created_at"]):
            continue
        day, wm, src = (str(a["purchase_date"] or "")[:10], None, "its purchase date")
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", day):
            day = ""
            try:
                r = db.execute("SELECT l.day, l.warranty_months FROM stmt_allot x JOIN stmt_line l ON l.id=x.line_id WHERE x.target='asset' "
                               "AND x.target_id=? AND x.mode='added' AND x.undone_at='' ORDER BY x.id LIMIT 1", (a["id"],)).fetchone()
            except sqlite3.Error:
                r = None
            if r is not None and re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(r[0] or "")[:10]):
                day, wm, src = str(r[0])[:10], r[1], "its B.L. statement line"
        if not day:
            continue
        try:
            B.save_fit(db, p, {"fitted_on": day, "supplier": p.get("supplier") or "", "brand": "came with the UPS",
                               "warranty_months": str(wm or p.get("warranty_months") or "")}, True, who=who)
        except ValueError as e:
            out.append("%s: not recorded — %s" % (p["name"], e))
            continue
        out.append("%s: battery fitted %s (%s)" % (p["name"], dmy(day), src))
    return out


def _s1223_ups_safe(db):
    try:
        db.execute("SAVEPOINT rm_s1223")
    except sqlite3.Error:
        return []
    try:
        out = s1223_ups_fits(db)
        db.execute("RELEASE SAVEPOINT rm_s1223")
        return out
    except Exception as ex:                                          # noqa: BLE001
        try:
            db.execute("ROLLBACK TO SAVEPOINT rm_s1223")
            db.execute("RELEASE SAVEPOINT rm_s1223")
        except sqlite3.Error:
            pass
        print("S1223 UPS fits: %s" % ex, file=sys.stderr)
        return []


# ---- the register's names (the installer's data step)
S1223_RENAMES = (("FDR AMC", "X-ray — FDR detector panel (Fujifilm FDR SE Lite C35)"), ("X RAY LAPTOP", "X-ray — laptop"),
                 ("Ift", "Physiotherapy — IFT machine"), ("Traction", "Physiotherapy — traction unit"))
S1223_ADDS = ("X-ray — machine", "X-ray — DPX Smart printer (Fujifilm)", "X-ray — router")
S1223_REAGENT = "S1223: a reagent / consumables purchase, not a machine -- off the machine list (his word 05:45 12-Dec); nothing deleted"
S1223_LABNOTE = "S1223: added on his word 05:45 12-Dec (the lab's machines) -- details to come"
S1223_LAB = (("Lab PC (NK Pathology)", ("Lab (NK) — 5-part cell counter", "Lab (NK) — Mini VIDAS", "Lab (NK) — Lamuno Plus",
                                        "Lab (NK) — Transasia Chem 7 analyser", "Lab (NK) — Centrifuge 1", "Lab (NK) — Centrifuge 2",
                                        "Lab (NK) — Microscope", "Lab (NK) — Incubator", "Lab (NK) — Fridge",
                                        "Lab (NK) — Labmate ERP licence (lab PC, under AMC)")),
             ("DTH lab laptop", ("DTH lab — Transasia Chem 5 analyser", "DTH lab — Transasia 3-part cell counter", "DTH lab — Centrifuge",
                                 "DTH lab — Microscope", "DTH lab — Incubator", "DTH lab — Fridge", "DTH lab — Labmate ERP licence (lab laptop)",
                                 "DTH lab — Electrolyte analyser ST-200 (PSR)")))
S1223_LABBILL = {"DTH lab — Electrolyte analyser ST-200 (PSR)": " Billed by Gaurav Scientific Traders: B-0191, 16-10-2026 (with its electrolyte pack, cleaner and controls)."}
S1223_MORE = (("Lab PC (NK Pathology)", "Appliance", ("AC — Mitsubishi split 1 ton (NK lab)",)),
              ("X-ray — FDR detector panel (Fujifilm FDR SE Lite C35)", "Appliance", ("AC — Voltas split 1 ton (X-ray room)",)))   # his 05:48
S1223_AC_CHAMBER = "AC — Panasonic split 1 ton (Dr Manoj's chamber)"
S1223_AC_RECEPTION = "AC — Panasonic split 2 ton (reception)"
S1223_MOBILES = ((r"(?i)m\s*0?6", "Mobile — Samsung M06 5G"), (r"(?i)f\s*[o0]5", "Mobile — Samsung Galaxy F05"))


def _s1223_note(db, aid, old):
    db.execute("UPDATE assets SET notes = CASE WHEN COALESCE(notes,'')='' THEN ? ELSE notes || ' · ' || ? END WHERE id=?",
               ("S1223: was '%s' (his word 12-Dec)" % old, "S1223: was '%s' (his word 12-Dec)" % old, aid))


def s1223_register(db):
    """The register's names, once (a row already renamed or added is left). Returns plain lines. No commit."""
    out = []
    for old, new in S1223_RENAMES:
        for a in db.execute("SELECT id FROM assets WHERE name=?", (old,)).fetchall():
            db.execute("UPDATE assets SET name=? WHERE id=? AND name=?", (new, a[0], old))
            _s1223_note(db, a[0], old)
            out.append("renamed: %s -> %s" % (old, new))
    for a in db.execute("SELECT id, serial_no FROM assets WHERE name='Mobile'").fetchall():
        new = next((n for rx, n in S1223_MOBILES if re.search(rx, a[1] or "")), None)
        if new and not db.execute("SELECT 1 FROM assets WHERE name=?", (new,)).fetchone():
            db.execute("UPDATE assets SET name=? WHERE id=? AND name='Mobile'", (new, a[0]))
            _s1223_note(db, a[0], "Mobile")
            out.append("renamed: Mobile -> %s" % new)
    for a in db.execute("SELECT id, purchase_date FROM assets WHERE name='Beetel telephone' ORDER BY id").fetchall():
        d = str(a[1] or "")[:10]
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", d):
            new = "Beetel telephone (bought %s)" % dmy(d)
            db.execute("UPDATE assets SET name=? WHERE id=? AND name='Beetel telephone'", (new, a[0]))
            _s1223_note(db, a[0], "Beetel telephone")
            out.append("renamed: Beetel telephone -> %s" % new)
    for a in db.execute("SELECT id, name FROM assets WHERE name IN ('Aastha medical', 'Gaurav scientific') AND category='Lab Equipment' "
                        "AND COALESCE(kind,'Asset')<>'Consumable'").fetchall():
        db.execute("UPDATE assets SET kind='Consumable' WHERE id=?", (a[0],))
        db.execute("UPDATE assets SET notes = CASE WHEN COALESCE(notes,'')='' THEN ? ELSE notes || ' · ' || ? END WHERE id=?",
                   (S1223_REAGENT, S1223_REAGENT, a[0]))
        out.append("off the machine list (a reagent purchase): %s" % a[1])
    for sib, names in S1223_LAB:
        s0 = db.execute("SELECT * FROM assets WHERE name=?", (sib,)).fetchone()
        if s0 is None:
            out.append("lab items NOT added (no '%s' to place them beside)" % sib)
            continue
        cols = {r[1] for r in db.execute("PRAGMA table_info(assets)")}
        for nm in names:
            if db.execute("SELECT 1 FROM assets WHERE name=?", (nm,)).fetchone():
                continue
            row = {"name": nm, "location_id": s0["location_id"], "category": "Lab Equipment", "notes": S1223_LABNOTE + S1223_LABBILL.get(nm, "")}
            for c in ("entity_id", "zone_id", "hidden"):
                if c in cols:
                    row[c] = s0[c]
            ks = list(row)
            db.execute("INSERT INTO assets(%s) VALUES(%s)" % (",".join(ks), ",".join("?" * len(ks))), [row[k] for k in ks])
            out.append("added: %s" % nm)
    fdr = db.execute("SELECT * FROM assets WHERE name=?", (S1223_RENAMES[0][1],)).fetchone()
    if fdr is not None:
        cols = {r[1] for r in db.execute("PRAGMA table_info(assets)")}
        for nm in S1223_ADDS:
            if db.execute("SELECT 1 FROM assets WHERE name=?", (nm,)).fetchone():
                continue
            row = {"name": nm, "location_id": fdr["location_id"], "category": fdr["category"],
                   "notes": "S1223: added on his word 05:12 12-Dec (the X-ray family) -- details to come. The AMC B-0203 covers the FDR SE Lite C35 and the DPX Smart."}
            for c in ("entity_id", "zone_id", "hidden"):
                if c in cols:
                    row[c] = fdr[c]
            ks = list(row)
            db.execute("INSERT INTO assets(%s) VALUES(%s)" % (",".join(ks), ",".join("?" * len(ks))), [row[k] for k in ks])
            out.append("added: %s" % nm)
    for a in db.execute("SELECT id FROM assets WHERE name='Air conditioner' AND price=30000 AND purchase_date LIKE '2026-06-01%'").fetchall():
        db.execute("UPDATE assets SET name=? WHERE id=?", (S1223_AC_CHAMBER, a[0]))           # his 06:00: the 30k one, 1 ton, his chamber
        _s1223_note(db, a[0], "Air conditioner")
        out.append("renamed: Air conditioner -> %s" % S1223_AC_CHAMBER)
    pan = db.execute("SELECT id, serial_no FROM assets WHERE name='Panasonic AC' AND COALESCE(status,'Active') NOT IN ('Retired','Sold') ORDER BY id").fetchall()
    if pan:                                                           # his 06:00: one Panasonic 2 ton at reception (45k) -- entered twice
        db.execute("UPDATE assets SET name=? WHERE id=?", (S1223_AC_RECEPTION, pan[0][0]))
        _s1223_note(db, pan[0][0], "Panasonic AC")
        out.append("renamed: Panasonic AC -> %s" % S1223_AC_RECEPTION)
        for x in pan[1:]:
            if (x[1] or "") != (pan[0][1] or ""):
                continue                                              # a different serial is a different AC: left for him
            db.execute("UPDATE assets SET status='Retired' WHERE id=?", (x[0],))
            n = "S1223: a second entry of the reception AC (same model, price and date) -- off the lists, kept with its scan (his word 06:00 12-Dec)"
            db.execute("UPDATE assets SET notes = CASE WHEN COALESCE(notes,'')='' THEN ? ELSE notes || ' · ' || ? END WHERE id=?", (n, n, x[0]))
            out.append("off the lists (entered twice): Panasonic AC #%d" % x[0])
    for sib, cat, names in S1223_MORE:                                # his 05:48: the two split ACs, at their rooms' places
        s0 = db.execute("SELECT * FROM assets WHERE name=?", (sib,)).fetchone()
        if s0 is None:
            out.append("NOT added (no '%s' to place it beside): %s" % (sib, ", ".join(names)))
            continue
        cols = {r[1] for r in db.execute("PRAGMA table_info(assets)")}
        for nm in names:
            if db.execute("SELECT 1 FROM assets WHERE name=?", (nm,)).fetchone():
                continue
            row = {"name": nm, "location_id": s0["location_id"], "category": cat, "notes": "S1223: added on his word 05:48 12-Dec -- details to come"}
            for c in ("entity_id", "zone_id", "hidden"):
                if c in cols:
                    row[c] = s0[c]
            ks = list(row)
            db.execute("INSERT INTO assets(%s) VALUES(%s)" % (",".join(ks), ",".join("?" * len(ks))), [row[k] for k in ks])
            out.append("added: %s" % nm)
    return out


# ---- the quick log's screen: Back, the phone's back gesture, the battery box (counted anchors on QUICK_TPL; absent -> as before)
S1223_T = (
    ('<div class=hd><h1 id=ttl>', '<div class=hd><button type=button id=bk class=hb>‹ Back</button><h1 id=ttl style="flex:1">'),
    ('<input name=other id=other placeholder="Other — what was done" maxlength=120 hidden style="margin-top:8px"></div>',
     '<input name=other id=other placeholder="Other — what was done" maxlength=120 hidden style="margin-top:8px">'
     '<div id=batbox hidden style="margin-top:10px;background:#E6F2EE;border-radius:10px;padding:10px;display:flex;flex-direction:column;gap:8px">'
     '<label style="display:flex;gap:8px;align-items:center;font-size:14px;font-weight:600"><input type=checkbox name=newbat value=1 id=newbat checked style="width:auto">'
     'New battery fitted — record it on the Batteries page</label><div class=sub id=batw></div>'
     '<div class=two><input name=bat_brand id=bat_brand placeholder="Battery make / model" maxlength=80><input name=bat_wm id=bat_wm placeholder="Warranty (months)" inputmode=numeric></div>'
     '<div class=sub>Its price is the Parts Rs below; the old battery goes to its history.</div></div></div>'),
    ('  $("other").hidden = !S.works["Other"];\n',
     '  $("other").hidden = !S.works["Other"];\n  var bi = item(S.item); $("batbox").hidden = !(S.works["Battery"] && bi && bi.bp);'
     ' if (bi && bi.bp) { $("batw").textContent = "On the Batteries page: " + bi.bpw; if (!$("bat_wm").value && bi.bpwm) $("bat_wm").value = bi.bpwm; }\n'),
    ('function openForm(k){\n', 'function openForm(k){\n  if ($("form").hidden && history.pushState) { try { history.pushState({f: 1}, ""); } catch (e) {} }\n'),
    ('$("chg").onclick = function(){ pick(); };',
     '$("chg").onclick = function(){ pick(); };\n$("chg").style.display = "none";\n'
     '$("bk").onclick = function(){ if (!$("form").hidden) { if (history.state && history.state.f) history.back(); else pick(); } else location.href = D.home; };\n'
     'window.addEventListener("popstate", function(){ if (!$("form").hidden) pick(); });'),
)
S1223_T_PLACED = all(QUICK_TPL.count(a) == 1 for a, _b in S1223_T)
if S1223_T_PLACED:
    for _a, _b in S1223_T:
        QUICK_TPL = QUICK_TPL.replace(_a, _b)
_quick_page_pre1223 = _quick_page


def _quick_page(db, owner, saved=None, err="", pre=None):
    """S1220's screen with D.home (where Back goes from the machine list): the R&M page, or the scan app for whoever cannot see it."""
    out = _quick_page_pre1223(db, owner, saved=saved, err=err, pre=pre)
    try:
        home = url_for("s1059_rm") if may_see(db) else url_for("dashboard")
        return out.replace("var D = {", "var D = {\"home\": %s, " % json.dumps(home), 1)
    except Exception as ex:                                          # noqa: BLE001
        print("S1223 home: %s" % ex, file=sys.stderr)
        return out


_init_pre1223 = init


def init(ar):
    """Every earlier mount; then the UPS rule at start and after the Batteries page makes a place (only when R&M mounted)."""
    v = _init_pre1223(ar)
    if not MOUNTED:
        return v
    try:
        _c = sqlite3.connect(ar.DB_PATH, timeout=3)
        _c.row_factory = sqlite3.Row
        try:
            ensure(_c)
            if _s1223_ups_safe(_c):
                _c.commit()
        finally:
            _c.close()
    except Exception as ex:                                          # noqa: BLE001 -- 'locked' at a busy start: the next place made levels it
        print("S1223 start: %s" % ex, file=sys.stderr)
    try:
        B = _bmod()
        if B is not None and hasattr(B, "auto_places") and not getattr(B.auto_places, "s1223", False):
            _ap = B.auto_places

            def auto_places(db):
                n = _ap(db)
                try:
                    if _s1223_ups_safe(db):
                        db.commit()
                except Exception as ex:                              # noqa: BLE001
                    print("S1223 after places: %s" % ex, file=sys.stderr)
                return n
            auto_places.s1223 = True
            B.auto_places = auto_places
    except Exception as ex:                                          # noqa: BLE001
        print("S1223 batteries hook: %s" % ex, file=sys.stderr)
    return v
# ==================================================================================================== S1223 end


