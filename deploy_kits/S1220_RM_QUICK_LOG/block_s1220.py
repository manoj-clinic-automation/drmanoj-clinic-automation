# ====================================================================================================== S1220_RM_QUICK_LOG
# Part 1 of the R&M quick log -- the owner's 'Looks right' 22:41 IST 11-Dec-2026 on mock-up v3 (FINAL, D1364):
# https://claude.ai/artifact/Tu2kt6KQKyGKAzZFkLEKgR, board 1 'Log a service'. His words 21:13-22:18 11-Dec: printers' refill / drum /
# cartridge and every machine's service, mostly with NO paper -- the technician is paid and noted; no repeat reminder; later, when it
# was done on a machine and by whom (name + mobile). ONE phone screen for him and Shavez, in English:
#   pick the machine (recent 3 . seven groups . the group's list) -> tick what was done (several) -> done by (a saved name, or
#   + New person: name + mobile) -> parts Rs . service Rs -> Cash / UPI -> a slip scanned or uploaded (optional) ->
#   'Today . paid by <the machine's place> . change' -> Save -- Rs <total>.
# The record is an ordinary rm_job (A-D275: no second table for the same fact): title / what = the works, trade from the group, the
# machine, for whom = the payer (Sanjeevni added as 'sanj', D1363's places), final = parts + service, paid cash / bank on the day.
# New columns only (works, parts_rs, service_rs, slip_file, quick). A new person = rm_person + rm_contact (the phone in the database
# only -- F-185). Shavez: installed OFF -- the switch rm.quick_on (absent = OFF), its button on the screen for the owner. Reception never.
# Re-bound at load (F-2038): ensure, _ctx, _hist_text, _place_paper, desk_for_whom, menu_items, init; MAIN_TPL gains '+ Log a service'
# and JOB_TPL the quick log's line, each on one counted anchor (absent -> that page as before). Nothing above this line changes.
K12 = "S1220"
QUICK_SWITCH = "rm.quick_on"
QUICK_OFF = "Log a service opens for you when Dr Manoj switches it on."
S1220_COLS = (("works", "TEXT NOT NULL DEFAULT ''"), ("parts_rs", "REAL"), ("service_rs", "REAL"),
              ("slip_file", "TEXT NOT NULL DEFAULT ''"), ("quick", "INTEGER NOT NULL DEFAULT 0"))
FW_WORD["sanj"] = "Sanjeevni"                                         # a job paid by Sanjeevni (D1363); the desk never offers it
S1220_FWS = tuple(FOR_WHOM) + (("sanj", "Sanjeevni"),)
PAYERS = (("clinic", "Clinic"), ("nk", "NK Pathology"), ("sanj", "Sanjeevni"), ("mk", "Dr MK"))
PAYER_WORD = dict(PAYERS)
QGROUPS = (
    ("printers", "Printer / computer", ("Refill", "Drum", "Cartridge", "Service", "Other")),
    ("vehicles", "Vehicle", ("Service", "Oil", "Tyre", "Battery", "Puncture", "Other")),
    ("power", "Genset / UPS / inverter", ("Service", "Oil", "Filter", "Battery", "Other")),
    ("lab", "Lab machine", ("Repair", "Part replaced", "Service", "Other")),
    ("clinic", "Clinic machine", ("Repair", "Part replaced", "Service", "Other")),
    ("ac", "AC / appliance", ("Gas", "Service", "Cleaning", "Other")),
    ("building", "Building / wiring", ("Electrical", "Plumbing", "Civil", "Other")),
)
QG_WORKS = {k: w for k, _l, w in QGROUPS}
QG_TRADE = {"printers": "machine", "vehicles": "machine", "power": "machine", "lab": "machine", "clinic": "machine", "ac": "ac"}
BUILD_TRADE = {"Electrical": "electrical", "Plumbing": "plumbing", "Civil": "civil"}
BUILDING_PLACES = (("clinic", "Clinic building"), ("nk", "NK Pathology building"), ("sanj", "Sanjeevni shop"), ("mk", "Home"))
ENT_FW = {"Dr Manoj Clinic": "clinic", "NK Pathology": "nk", "Sanjeevni Medicos": "sanj", "Sanjeevni": "sanj", "Personal": "mk"}
FW_PLACE = {"clinic": "Clinic", "nk": "NK Pathology", "sanj": "Sanjeevni", "mk": "Home"}
QSLIP_DIR = "rm_quick"
QDAYS_BACK = 400
_PW_RE = re.compile(r"(?i)(genset|generator|\bdg\b|\bups\b|inverter|batter|stabili)")
_PR_RE = re.compile(r"(?i)(printer|laserjet|laser jet|epson|canon|brother|scanner|computer|laptop|desktop|\bpc\b|monitor|\bcpu\b)")
_ensure_pre1220 = ensure


def ensure(db):
    """Every earlier table, then rm_job's five quick-log columns (additive, idempotent)."""
    _ensure_pre1220(db)
    have = {r[1] for r in db.execute("PRAGMA table_info(rm_job)")}
    for c, t in S1220_COLS:
        if c in have:
            continue
        try:
            db.execute("ALTER TABLE rm_job ADD COLUMN %s %s" % (c, t))
        except sqlite3.OperationalError as ex:
            if "duplicate column" not in str(ex).lower():
                raise
    db.commit()


def quick_on(db):
    return (_setting(db, QUICK_SWITCH, "off") or "").strip().lower() == "on"


def may_quick(db, role=None):
    """The owner always; a manager (Shavez) only while rm.quick_on is ON; anyone else never."""
    role = _role() if role is None else role
    return role == "owner" or (role == "manager" and quick_on(db))


def _jcol(j, k, default=None):
    try:
        return j[k] if k in j.keys() else default
    except Exception:                                                # noqa: BLE001
        return default


def qmask(d):
    d = re.sub(r"\D", "", str(d or ""))
    if not d:
        return ""
    if len(d) == 10:
        return d[:2] + "•••• " + d[-4:]
    return "•••• " + d[-4:]


def qgroup(a, vehicle_ids):
    """The machine's group on the screen: the register's category first, a few names (genset, UPS, printer...) to help."""
    cat = (_jcol(a, "category", "") or "").strip()
    nm = _jcol(a, "name", "") or ""
    if a["id"] in vehicle_ids or cat == "Vehicle":
        return "vehicles"
    if _PW_RE.search(nm) or cat.startswith("Electrical"):
        return "power"
    if _PR_RE.search(nm) or cat == "IT / Electronics":
        return "printers"
    if cat == "Lab Equipment":
        return "lab"
    if cat == "Dr MK Clinic Equipment":
        return "clinic"
    if cat == "Appliance":
        return "ac"
    return "building"


def quick_items(db, owner):
    """Everything the screen offers: each machine this person may see (machines(), the app's own rule) with its group and payer, and
    the four building places (Home for the owner only). Key 'a<id>' for a machine, 'p<fw>' for a place."""
    vis = machines(db, owner)
    ids = [i for i, _n in vis]
    rows = {}
    for i in range(0, len(ids), 400):
        part = ids[i:i + 400]
        for a in db.execute("SELECT * FROM assets WHERE id IN (%s)" % ",".join("?" * len(part)), part):
            rows[a["id"]] = a
    vfw = {}
    try:
        for r in db.execute("SELECT asset_id, for_whom FROM rm_vehicle WHERE active=1 AND asset_id IS NOT NULL"):
            vfw[r[0]] = r[1] or ""
    except sqlite3.Error:
        pass
    ents = {}
    try:
        for r in db.execute("SELECT id, name FROM entities"):
            ents[r[0]] = r[1] or ""
    except sqlite3.Error:
        pass
    out = []
    for aid, name in vis:
        a = rows.get(aid)
        if a is None:
            continue
        grp = qgroup(a, set(vfw))
        if vfw.get(aid) in FW_PLACE:
            fw = vfw[aid]
        else:
            fw = ENT_FW.get(ents.get(_jcol(a, "entity_id"), ""), "clinic")
        out.append({"k": "a%d" % aid, "id": aid, "name": name, "g": grp, "fw": fw, "where": PAYER_WORD[fw],
                    "place": "Vehicle" if grp == "vehicles" else FW_PLACE[fw]})
    for fw, nm in BUILDING_PLACES:
        if fw == "mk" and not owner:
            continue
        out.append({"k": "p" + fw, "id": None, "name": nm, "g": "building", "fw": fw, "where": PAYER_WORD[fw], "place": FW_PLACE[fw]})
    return out


def quick_people(db):
    """Saved technicians: those who worked lately first, then the rest by name; each with a masked mobile."""
    ppl = {p["id"]: p for p in people(db)}
    seen = []
    for r in db.execute("SELECT person_id FROM rm_job WHERE voided_at='' AND person_id IS NOT NULL ORDER BY made_at DESC, id DESC LIMIT 300"):
        if r[0] in ppl and r[0] not in seen:
            seen.append(r[0])
    order = seen + [pid for pid in sorted(ppl, key=lambda i: (ppl[i]["name"] or "").lower()) if pid not in seen]
    out = []
    for pid in order:
        ph = next((c["phone"] for c in contacts(db, pid) if c["phone"]), "")
        out.append({"id": pid, "name": ppl[pid]["name"], "mob": qmask(ph)})
    return out


def quick_recent(db, keys):
    rec = []
    for r in db.execute("SELECT asset_id FROM rm_job WHERE voided_at='' AND asset_id IS NOT NULL ORDER BY made_at DESC, id DESC LIMIT 100"):
        k = "a%d" % r[0]
        if k in keys and k not in rec:
            rec.append(k)
            if len(rec) == 3:
                break
    return rec


def _q_read_slip(f):
    """A slip chosen on the form: checked before anything is written; (ext, bytes) or None."""
    import os as _os
    if f is None or not (f.filename or "").strip():
        return None
    ext = _os.path.splitext(f.filename.lower())[1]
    if ext not in SLIP_EXT:
        raise Refused("The slip must be a photo (jpg, png, webp, heic) or a PDF.")
    data = f.read(SLIP_MAX + 1)
    if not data:
        return None
    if len(data) > SLIP_MAX:
        raise Refused("The slip is larger than 12 MB.")
    return ext, data


def _q_keep_slip(slip):
    import os as _os
    import uuid as _uuid
    ext, data = slip
    _os.makedirs(_os.path.join(AR.UPLOAD_DIR, QSLIP_DIR), exist_ok=True)
    name = "%s/%s%s" % (QSLIP_DIR, _uuid.uuid4().hex, ext)
    with open(_os.path.join(AR.UPLOAD_DIR, name), "wb") as fh:
        fh.write(data)
    return name


def quick_save(db, owner, form, files):
    """One service from the screen -> one rm_job (no paper). Everything checked before the first write; Refused on any gap."""
    items = {i["k"]: i for i in quick_items(db, owner)}
    it = items.get(str(form.get("item") or ""))
    if it is None:
        raise Refused("Pick the machine.")
    allowed = QG_WORKS[it["g"]]
    works = [w for w in allowed if w in form.getlist("work")]
    if not works:
        raise Refused("Tick what was done.")
    other = _txt(form.get("other"), 120)
    if "Other" in works and not other:
        raise Refused("Other — type in a few words what was done.")
    label = [other if w == "Other" else w for w in works]
    parts, service = _amount(form.get("parts")), _amount(form.get("service"))
    if parts is None and service is None:
        raise Refused("Type the parts or the service amount (0 if nothing was paid).")
    total = round((parts or 0.0) + (service or 0.0), 2)
    mode = str(form.get("mode") or "").strip()
    if mode not in ("cash", "upi"):
        raise Refused("Cash or UPI?")
    fw = str(form.get("fw") or "").strip()
    if fw not in PAYER_WORD:
        raise Refused("Paid by: Clinic, NK Pathology, Sanjeevni or Dr MK.")
    day = iso(form.get("day")) if str(form.get("day") or "").strip() else _today().isoformat()
    t = _today()
    if day > t.isoformat() or day < (t - datetime.timedelta(days=QDAYS_BACK)).isoformat():
        raise Refused("The date can be today or up to a year back.")
    slip = _q_read_slip(files.get("slip") if files is not None else None)
    if it["g"] == "building":
        tr = {BUILD_TRADE[w] for w in works if w in BUILD_TRADE}
        trade = tr.pop() if len(tr) == 1 and all(w in BUILD_TRADE for w in works) else "misc"
    else:
        trade = QG_TRADE[it["g"]]
    who = str(form.get("who") or "").strip()
    new_person = who == "new"
    if new_person:
        name = _txt(form.get("new_name"), 80)
        if not name:
            raise Refused("Type the name of the person who did it.")
        if not str(form.get("new_mobile") or "").strip():
            raise Refused("Type %s's mobile number." % name)
        ph = phone(form.get("new_mobile"))
    else:
        pid = _int(who, 1)
        p = person(db, pid) if pid else None
        if p is None or not p["active"]:
            raise Refused("Pick who did it — or + New person.")
        ph = phone(form.get("mobile")) if str(form.get("mobile") or "").strip() else ""
    # ---- every check passed: the writes
    if new_person:
        pid = person_by_name(db, name) or add_person(db, name, [trade] if trade in TRADE_WORD else [])
    if ph and ph not in {c["phone"] for c in contacts(db, pid)}:
        n = db.execute("SELECT COUNT(*) FROM rm_contact WHERE person_id=?", (pid,)).fetchone()[0]
        db.execute("INSERT INTO rm_contact(person_id, name, role, phone, sort, added_by, added_at) VALUES(?,?,?,?,?,?,?)",
                   (pid, "", "", ph, n, _who() or "system", _now()))
        _audit(db, None, "contact_added", {"person": pid, "from": "quick log"})
    f = {"title": " + ".join(label), "trade": trade, "place": it["place"], "what": ", ".join(label), "work_date": day,
         "person": str(pid), "machine": str(it["id"] or ""), "for_whom": fw, "final": str(total),
         "paid": "cash" if mode == "cash" else "bank", "paid_on": day}
    fields = _clean(db, f, owner)
    fields.update(works=", ".join(works), parts_rs=parts, service_rs=service, quick=1)
    jid = make_job(db, fields, owner)
    if slip is not None:
        db.execute("UPDATE rm_job SET slip_file=? WHERE id=?", (_q_keep_slip(slip), jid))
    _audit(db, jid, "quick_logged", {"works": label, "parts": parts, "service": service, "mode": mode, "slip": slip is not None})
    return jid


def quick_line(db, jid):
    """The green line after a save: 'RM-0012 · Refill + Drum · HP LaserJet — Reception · Rs 600 · paid by Clinic, cash'."""
    j = db.execute("SELECT * FROM rm_job WHERE id=? AND voided_at=''", (jid,)).fetchone()
    if j is None or not (_owner() or (j["made_by"] or "") == (_who() or "?")):
        return None
    a = machine(db, j["asset_id"], j["asset_created_at"])
    return {"no": job_no(jid), "what": j["title"], "where": a["name"] if a is not None else (j["place"] or ""),
            "rs": rs(spend(j, None)), "fw": PAYER_WORD.get(j["for_whom"], j["for_whom"]),
            "mode": "cash" if j["paid_mode"] == "cash" else "UPI", "slip": bool(_jcol(j, "slip_file", "")),
            "scan": url_for("s1220_scan", jid=jid) if not _jcol(j, "slip_file", "") else ""}


QUICK_TPL = """<!doctype html><html lang=en><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Log a service</title>
<style>body{font-family:Inter,system-ui,-apple-system,Segoe UI,Roboto,sans-serif;margin:0;background:#F7F7F5;color:#1C1C1C}
.hd{background:#0B5F5F;color:#fff;padding:14px 18px;display:flex;justify-content:space-between;align-items:center;gap:10px}.hd h1{margin:0;font-size:18px}
.hb{background:transparent;border:1px solid #fff;color:#fff;border-radius:8px;padding:6px 10px;font:inherit;font-size:13px;min-height:36px}
.w{max-width:440px;margin:0 auto;padding:16px 18px;display:flex;flex-direction:column;gap:14px}.sub{font-size:13px;color:#5A5A5A}.lbl{font-size:14px;font-weight:600}
.chips{display:flex;flex-wrap:wrap;gap:8px}.chip{border-radius:999px;padding:10px 14px;font:inherit;font-size:14px;min-height:44px;cursor:pointer;background:#fff;color:#1C1C1C;border:1px solid #C9CFCF}
.chip.on{background:#0B5F5F;color:#fff;border-color:#0B5F5F;font-weight:600}.tiles{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}
.tile{border-radius:12px;padding:12px 10px;font:inherit;font-size:14px;font-weight:600;min-height:52px;cursor:pointer;text-align:left;background:#fff;color:#1C1C1C;border:1px solid #C9CFCF}
.tile.on{background:#0B5F5F;color:#fff;border-color:#0B5F5F}.list{display:flex;flex-direction:column;background:#fff;border:1px solid #DDE2E2;border-radius:12px}
.li{display:flex;justify-content:space-between;align-items:center;padding:13px 14px;border:0;border-bottom:1px solid #EEF1F1;background:transparent;color:#1C1C1C;font:inherit;font-size:15px;min-height:46px;text-align:left;cursor:pointer}
.li span:last-child{color:#5A5A5A;font-size:12px;margin-left:8px}.two{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}
input,select{font:inherit;font-size:16px;background:#fff;border:1px solid #C9CFCF;border-radius:10px;padding:11px;min-width:0;box-sizing:border-box;width:100%}
label.f{display:flex;flex-direction:column;gap:6px;font-size:14px;font-weight:600}.dash{display:flex;align-items:center;justify-content:center;background:#fff;border:1px dashed #0B5F5F;color:#0B5F5F;border-radius:10px;min-height:48px;font:inherit;font-size:14px;font-weight:600;cursor:pointer}
.dash.on{background:#E6F2EE;border-style:solid}.big{background:#0B5F5F;color:#fff;border:0;border-radius:12px;padding:15px;font:inherit;font-size:17px;font-weight:700;min-height:52px;cursor:pointer}
.note{border-radius:8px;padding:10px 12px;font-size:15px}.ok{background:#E6F2EE;color:#0E5A45}.bad{background:#FDE8E1;color:#8F2D0E}.off{background:#FFF4E5;color:#8a4b00;font-size:13px}
a{color:#0B5F5F}[hidden]{display:none!important}</style></head>
<body><div class=hd><h1 id=ttl>Log a service — which machine?</h1><button type=button id=chg class=hb hidden>Change</button></div>
<div class=w>
{% if owner %}<div class="note off" style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap"><span>Shavez: <b>{{'ON — he can log services' if on else 'OFF — he cannot open this yet'}}</b></span>
<form method=post action="{{url_for('s1220_switch')}}" style="margin:0"><input type=hidden name=on value="{{'0' if on else '1'}}"><button class=chip style="min-height:36px;padding:6px 12px">{{'Switch off' if on else 'Switch on'}}</button></form></div>{% endif %}
{% if saved %}<div class="note ok"><b>Saved — {{saved.no}}</b> · {{saved.what}} · {{saved.where}} · {{saved.rs}} · paid by {{saved.fw}}, {{saved.mode}}{% if saved.slip %} · slip kept{% elif saved.scan %} · <a href="{{saved.scan}}">scan the slip ›</a>{% endif %}</div>{% endif %}
{% if err %}<div class="note bad">{{err}}</div>{% endif %}
<div id=pick>
<div id=recentbox><div class=lbl style="margin-bottom:8px">Recent</div><div id=recent class=chips></div></div>
<div id=groups class=tiles style="margin-top:14px"></div>
<div id=items class=list style="margin-top:14px"></div>
</div>
<form id=form method=post enctype=multipart/form-data hidden style="display:flex;flex-direction:column;gap:18px">
<input type=hidden name=item id=f_item><input type=hidden name=who id=f_who><input type=hidden name=mode id=f_mode><input type=hidden name=fw id=f_fw><input type=hidden name=go id=f_go value=save>
<div><div class=lbl style="margin-bottom:8px">What was done? <span class=sub style="font-weight:400">(tick all that apply)</span></div><div id=works class=chips></div>
<input name=other id=other placeholder="Other — what was done" maxlength=120 hidden style="margin-top:8px"></div>
<div><div class=lbl style="margin-bottom:8px">Done by</div><div id=people class=chips></div>
<select id=more hidden style="margin-top:8px"></select>
<div id=known class=sub style="margin-top:6px"></div>
<input name=mobile id=addmob placeholder="Mobile (none saved — add it)" inputmode=tel hidden style="margin-top:6px">
<div id=newp class=two hidden style="margin-top:8px"><input name=new_name id=new_name placeholder=Name maxlength=80><input name=new_mobile id=new_mobile placeholder=Mobile inputmode=tel></div></div>
<div class=two><label class=f>Parts Rs<input name=parts id=parts inputmode=decimal autocomplete=off></label><label class=f>Service Rs<input name=service id=service inputmode=decimal autocomplete=off></label></div>
<div id=modes class=chips style="flex-wrap:nowrap"></div>
<div class=two><button type=button id=scanb class=dash>Scan slip</button><label class=dash id=uplb>Upload scan<input type=file name=slip id=upl accept="image/*,application/pdf" hidden></label></div>
<div id=slipline class=sub hidden></div>
<div class=sub><span id=dayw></span> · paid by <b id=payw></b> · <a href="#" id=chgday>change</a></div>
<div id=daybox hidden style="display:flex;flex-direction:column;gap:10px"><label class=f>Date<input type=date name=day id=day max="{{today}}"></label><div id=payers class=chips></div></div>
<button class=big id=save>Save</button>
</form>
<p class=sub style="margin:0">{% if full %}<a href="{{full}}">Full R&amp;M page ›</a> · {% endif %}<a href="{{url_for('dashboard')}}">Scan app ›</a></p>
</div>
<noscript><p style="padding:16px">This screen needs JavaScript.</p></noscript>
<script>
var D = {{ data|tojson }};
(function(){
var $ = function(i){ return document.getElementById(i); };
var S = {g: D.groups[0][0], item: null, works: {}, who: null, mode: "cash", fw: null, day: D.today, scan: false};
var P = D.pre || {};
function el(tag, cls, txt){ var e = document.createElement(tag); if (cls) e.className = cls; if (txt !== undefined) e.textContent = txt; return e; }
function item(k){ for (var i = 0; i < D.items.length; i++) if (D.items[i].k === k) return D.items[i]; return null; }
function grp(k){ for (var i = 0; i < D.groups.length; i++) if (D.groups[i][0] === k) return D.groups[i]; return D.groups[0]; }
function person(id){ var a = D.people; for (var i = 0; i < a.length; i++) if (String(a[i].id) === String(id)) return a[i]; return null; }
function num(v){ v = String(v || "").replace(/[^0-9.]/g, ""); var x = parseFloat(v); return isNaN(x) ? 0 : x; }
function inr(x){ return "Rs " + Math.round(x).toString().replace(/\\B(?=(\\d{3})+(?!\\d))/g, ","); }
function dayword(d){ if (d === D.today) return "Today, " + D.today_word; var p = String(d).split("-"); return p.length === 3 ? p[2] + "-" + p[1] + "-" + p[0] : d; }
function pick(){
  $("ttl").textContent = "Log a service — which machine?"; $("chg").hidden = true; $("pick").hidden = false; $("form").hidden = true;
  var r = $("recent"); r.innerHTML = "";
  D.recent.forEach(function(k){ var it = item(k); if (!it) return; var b = el("button", "chip", it.name); b.type = "button"; b.onclick = function(){ openForm(k); }; r.appendChild(b); });
  $("recentbox").hidden = !D.recent.length;
  var g = $("groups"); g.innerHTML = "";
  D.groups.forEach(function(x){ var b = el("button", "tile" + (S.g === x[0] ? " on" : ""), x[1]); b.type = "button"; b.onclick = function(){ S.g = x[0]; pick(); }; g.appendChild(b); });
  var l = $("items"); l.innerHTML = ""; var n = 0;
  D.items.forEach(function(it){ if (it.g !== S.g) return; n++; var b = el("button", "li"); b.type = "button"; b.appendChild(el("span", "", it.name)); b.appendChild(el("span", "", it.where)); b.onclick = function(){ openForm(it.k); }; l.appendChild(b); });
  if (!n) l.appendChild(el("div", "li", "No machine in this group yet."));
}
function openForm(k){
  var it = item(k); if (!it) return;
  if (S.item !== k) { S.works = {}; S.fw = it.fw; }
  S.item = k; S.g = it.g;
  $("ttl").textContent = it.name; $("chg").hidden = false; $("pick").hidden = true; $("form").hidden = false;
  $("f_item").value = k; drawForm(); window.scrollTo(0, 0);
}
function chip(txt, on, fn){ var b = el("button", "chip" + (on ? " on" : ""), (on ? "✓ " : "") + txt); b.type = "button"; b.onclick = fn; return b; }
function drawForm(){
  var it = item(S.item), w = $("works"); w.innerHTML = "";
  grp(it.g)[2].forEach(function(x){ w.appendChild(chip(x, !!S.works[x], function(){ S.works[x] = !S.works[x]; drawForm(); })); });
  $("other").hidden = !S.works["Other"];
  var pp = $("people"); pp.innerHTML = "";
  var top = D.people.slice(0, 8);
  if (S.who && S.who !== "new" && !top.some(function(p){ return String(p.id) === String(S.who); })) { var sp = person(S.who); if (sp) top = top.concat([sp]); }
  top.forEach(function(p){ var b = chip(p.name, String(S.who) === String(p.id), function(){ S.who = String(p.id); drawForm(); }); b.textContent = p.name; if (String(S.who) === String(p.id)) b.textContent = "✓ " + p.name; pp.appendChild(b); });
  pp.appendChild(chip("+ New person", S.who === "new", function(){ S.who = "new"; drawForm(); }));
  var mo = $("more");
  if (D.people.length > 8) { mo.hidden = false; mo.innerHTML = ""; var o0 = el("option", "", "Another saved name…"); o0.value = ""; mo.appendChild(o0);
    D.people.slice(8).forEach(function(p){ var o = el("option", "", p.name); o.value = p.id; mo.appendChild(o); }); mo.value = "";
    mo.onchange = function(){ if (mo.value) { S.who = mo.value; drawForm(); } }; } else mo.hidden = true;
  var kp = (S.who && S.who !== "new") ? person(S.who) : null;
  $("known").textContent = kp ? (kp.mob ? "Mobile " + kp.mob + " — already saved" : "") : "";
  $("addmob").hidden = !(kp && !kp.mob);
  $("newp").hidden = S.who !== "new";
  $("f_who").value = S.who || "";
  var m = $("modes"); m.innerHTML = "";
  [["cash", "Cash"], ["upi", "UPI"]].forEach(function(x){ var b = chip(x[1], S.mode === x[0], function(){ S.mode = x[0]; drawForm(); }); b.style.flex = "1"; b.textContent = x[1]; m.appendChild(b); });
  $("f_mode").value = S.mode;
  var py = $("payers"); py.innerHTML = "";
  D.payers.forEach(function(x){ var b = chip(x[1], S.fw === x[0], function(){ S.fw = x[0]; drawForm(); }); b.textContent = x[1]; if (S.fw === x[0]) b.textContent = "✓ " + x[1]; py.appendChild(b); });
  $("f_fw").value = S.fw; $("payw").textContent = D.payword[S.fw] || ""; $("dayw").textContent = dayword(S.day);
  $("scanb").className = "dash" + (S.scan ? " on" : ""); $("scanb").textContent = S.scan ? "✓ Scan after Save" : "Scan slip";
  var f = $("upl").files && $("upl").files[0];
  $("uplb").className = "dash" + (f ? " on" : ""); $("slipline").hidden = !f; $("slipline").textContent = f ? "Slip: " + f.name : "";
  $("f_go").value = (S.scan && !f) ? "scan" : "save";
  total();
}
function total(){ var t = num($("parts").value) + num($("service").value); $("save").textContent = "Save — " + inr(t); }
$("chg").onclick = function(){ pick(); };
$("parts").oninput = total; $("service").oninput = total;
$("scanb").onclick = function(){ S.scan = !S.scan; if (S.scan && $("upl").value) $("upl").value = ""; drawForm(); };
$("upl").onchange = function(){ if ($("upl").files.length) S.scan = false; drawForm(); };
$("chgday").onclick = function(e){ e.preventDefault(); $("daybox").hidden = !$("daybox").hidden; };
$("day").value = S.day; $("day").onchange = function(){ S.day = $("day").value || D.today; drawForm(); };
$("form").onsubmit = function(){
  var b = $("save"); if (b.disabled) return false;
  var fm = $("form"), old = fm.querySelectorAll("input.wk"); for (var i = 0; i < old.length; i++) old[i].parentNode.removeChild(old[i]);
  grp(item(S.item).g)[2].forEach(function(x){ if (S.works[x]) { var h = document.createElement("input"); h.type = "hidden"; h.name = "work"; h.value = x; h.className = "wk"; fm.appendChild(h); } });
  $("f_who").value = S.who || ""; $("f_mode").value = S.mode; $("f_fw").value = S.fw;
  b.disabled = true; b.textContent = "Saving…"; return true; };
if (P.item && item(P.item)) {
  S.item = P.item; S.g = item(P.item).g; S.fw = P.fw || item(P.item).fw; S.mode = P.mode || "cash"; S.who = P.who || null; S.day = P.day || D.today; S.scan = P.go === "scan";
  (P.works || []).forEach(function(x){ S.works[x] = true; });
  $("other").value = P.other || ""; $("parts").value = P.parts || ""; $("service").value = P.service || ""; $("new_name").value = P.new_name || ""; $("new_mobile").value = P.new_mobile || "";
  $("addmob").value = P.mobile || ""; $("day").value = S.day; if (S.day !== D.today || S.fw !== item(P.item).fw) $("daybox").hidden = false;
  openForm(P.item);
} else pick();
})();
</script></body></html>"""


def _quick_page(db, owner, saved=None, err="", pre=None):
    its = quick_items(db, owner)
    keys = {i["k"] for i in its}
    t = _today()
    data = {"groups": [[k, l, list(w)] for k, l, w in QGROUPS], "items": its, "recent": quick_recent(db, keys),
            "people": quick_people(db), "payers": [list(p) for p in PAYERS], "payword": PAYER_WORD,
            "today": t.isoformat(), "today_word": t.strftime("%d-%b"), "pre": pre or {}}
    full = url_for("s1059_rm") if may_see(db) else ""
    return render_template_string(QUICK_TPL, data=data, owner=owner, on=quick_on(db), saved=saved, err=err, today=t.isoformat(), full=full)


def page_quick():
    """GET: the screen (?saved=<job> shows the green line). POST: save one service."""
    db = AR.get_db()
    owner = _owner()
    if request.method == "POST":
        try:
            jid = quick_save(db, owner, request.form, request.files)
            sync_safe(db)
            db.commit()
            _state(db)
        except Refused as e:
            db.rollback()
            fm = request.form
            pre = {k: fm.get(k) or "" for k in ("item", "other", "who", "new_name", "new_mobile", "mobile", "parts", "service", "mode", "fw", "day", "go")}
            pre["works"] = fm.getlist("work")
            try:
                pre["day"] = (iso(pre["day"]) or "") if pre["day"] else ""
            except Refused:
                pre["day"] = ""
            return _quick_page(db, owner, err=str(e), pre=pre), 200
        if (request.form.get("go") or "") == "scan":
            return redirect(url_for("s1220_scan", jid=jid))
        return redirect(url_for("s1220_log") + "?saved=%d" % jid)
    sv = _int(request.args.get("saved") or "", 1)
    return _quick_page(db, owner, saved=quick_line(db, sv) if sv else None)


def _q_job_for_slip(jid):
    db = AR.get_db()
    j = db.execute("SELECT * FROM rm_job WHERE id=? AND voided_at=''", (jid,)).fetchone()
    if j is None or not _jcol(j, "quick", 0):
        abort(404)
    if not (_owner() or (j["made_by"] or "") == (_who() or "?")):
        abort(404)
    return db, j


def quick_scan(jid):
    """The slip of a service just saved, through the scan app's own scanner (scanner_widget.js, used as the fuel page uses it -- unchanged)."""
    db, j = _q_job_for_slip(jid)
    back = url_for("s1220_log") + "?saved=%d" % jid
    if _jcol(j, "slip_file", ""):
        return redirect(back)
    cfg = {"title": "Slip — " + (j["title"] or job_no(jid)), "uploadUrl": url_for("s1220_slipadd", jid=jid), "fileField": "file",
           "uploadFields": {}, "nameBase": "RM_slip_" + job_no(jid), "backUrl": back, "allowIdCard": False, "allowBatch": False}
    widget_url = url_for("scanner_widget_js") + "?v=" + str(AR._widget_version())
    return AR.page(AR.SCAN_TPL, config=cfg, widget_url=widget_url)


def quick_slip_add(jid):
    """The scanner's upload (or any later slip) for a quick-log service with none: kept as the job's slip."""
    db, j = _q_job_for_slip(jid)
    back = url_for("s1220_log") + "?saved=%d" % jid
    try:
        slip = _q_read_slip(request.files.get("file"))
    except Refused:
        return redirect(back)
    if slip is not None and not _jcol(j, "slip_file", ""):
        n = db.execute("UPDATE rm_job SET slip_file=? WHERE id=? AND slip_file='' AND voided_at=''", (_q_keep_slip(slip), jid)).rowcount
        if n:
            _audit(db, jid, "slip_added", {"from": "scanner"})
        db.commit()
    return redirect(back)


def quick_slip(jid):
    """The slip itself: the owner; whoever may see the job (R&M's own rule); or the person who logged it."""
    import os as _os
    from flask import send_file
    db = AR.get_db()
    j = db.execute("SELECT * FROM rm_job WHERE id=?", (jid,)).fetchone()
    sf = _jcol(j, "slip_file", "") if j is not None else ""
    if not sf or ".." in sf:
        abort(404)
    if not (_owner() or (may_see(db) and visible(j, False)) or (j["made_by"] or "") == (_who() or "?")):
        abort(404)
    p = _os.path.join(AR.UPLOAD_DIR, sf)
    if not _os.path.isfile(p):
        abort(404)
    return send_file(p)


def post_quick_switch():
    db = AR.get_db()
    on = (request.form.get("on") or "") == "1"
    db.execute("INSERT OR REPLACE INTO settings(key, value) VALUES(?,?)", (QUICK_SWITCH, "on" if on else "off"))
    _audit(db, None, "quick_switch", {"on": on})
    db.commit()
    return redirect(url_for("s1220_log"))


def _quick_door(fn):
    """checker_required's own steps (owner / manager), then the screen's gate: the owner, or Shavez while rm.quick_on is ON."""
    import functools

    @functools.wraps(fn)
    def w(*a, **k):
        u = AR.current_user()
        if not u:
            return redirect(url_for("login", next=request.path))
        if u["role"] not in ("owner", "manager"):
            abort(403)
        g.user = u
        if not may_quick(AR.get_db(), u["role"]):
            return QUICK_OFF, 403
        return fn(*a, **k)
    return w


def s1220_extra(j):
    """The job card's line for a quick-log service: the works, parts / service, the slip."""
    try:
        if j is None or not _jcol(j, "quick", 0):
            return Markup("")
        bits = []
        if _jcol(j, "works", ""):
            bits.append("ticked: " + j["works"])
        if _jcol(j, "parts_rs") is not None:
            bits.append("parts " + rs(j["parts_rs"]))
        if _jcol(j, "service_rs") is not None:
            bits.append("service " + rs(j["service_rs"]))
        if _jcol(j, "slip_file", ""):
            bits.append('<a href="%s" target=_blank>slip ›</a>' % url_for("s1220_slip", jid=j["id"]))
        elif _owner() or (j["made_by"] or "") == (_who() or "?"):
            bits.append('no slip — <a href="%s">scan it ›</a>' % url_for("s1220_scan", jid=j["id"]))
        return Markup('<div class=full style="font-size:13px;background:#E6F2EE;border-radius:8px;padding:8px 10px">From the quick log · '
                      + " · ".join(str(Markup.escape(b)) if not b.startswith(("<a", "no slip")) else b for b in bits) + "</div>")
    except Exception as ex:                                          # noqa: BLE001
        print("S1220 job line: %s" % ex, file=sys.stderr)
        return Markup("")


# the R&M page: '+ Log a service' before '+ New job'; the job card: the quick log's line above the Note (one counted anchor each)
S1220_M_AT = "<a class=btn href=\"{{url_for('s1059_job_new')}}\">+ New job</a>"
S1220_M_PLACED = MAIN_TPL.count(S1220_M_AT) == 1
if S1220_M_PLACED:
    MAIN_TPL = MAIN_TPL.replace(S1220_M_AT, "{% if s1220_quick %}<a class=btn href=\"{{url_for('s1220_log')}}\" style=\"background:#0B5F5F;color:#fff\">"
                                "+ Log a service</a> {% endif %}" + S1220_M_AT)
S1220_J_AT = "<label class=full>Note<textarea name=note rows=2>{{d.note}}</textarea></label>"
S1220_J_PLACED = JOB_TPL.count(S1220_J_AT) == 1
if S1220_J_PLACED:
    JOB_TPL = JOB_TPL.replace(S1220_J_AT, "{% if v and s1220_extra is defined %}{{ s1220_extra(v.j) }}{% endif %}" + S1220_J_AT)
_ctx_pre1220 = _ctx


def _ctx():
    c = _ctx_pre1220()
    c["fws"] = S1220_FWS
    c["s1220_extra"] = s1220_extra
    try:
        c["s1220_quick"] = may_quick(AR.get_db())
    except Exception:                                                # noqa: BLE001
        c["s1220_quick"] = False
    return c


_hist_text_pre1220 = _hist_text


def _hist_text(a):
    if a["action"] == "quick_logged":
        try:
            d = json.loads(a["detail"] or "{}")
        except ValueError:
            d = {}
        return "logged from the quick log" + ((": " + ", ".join(d.get("works") or [])) if d.get("works") else "")
    if a["action"] == "slip_added":
        return "slip added"
    return _hist_text_pre1220(a)


_place_paper_pre1220 = _place_paper


def _place_paper(db, b, fw):
    """A Sanjeevni job takes no paper through the scan app's lanes (the pharmacy side owns its papers)."""
    if fw == "sanj":
        raise Refused("A job with a paper stays Clinic, Dr MK personal or NK Pathology — Sanjeevni papers go on the pharmacy side.")
    return _place_paper_pre1220(db, b, fw)


_desk_for_whom_pre1220 = desk_for_whom


def desk_for_whom(db, b, prm, owner):
    fw = _desk_for_whom_pre1220(db, b, prm, owner)
    if fw == "sanj":
        raise Refused("That job is paid by Sanjeevni — its papers go on the pharmacy side, not on this desk.")
    return fw


_menu_pre1220 = menu_items


def menu_items(role):
    """The bar: everything before, and for Shavez while rm.quick_on is ON 'Log a service' (the owner opens it from the R&M page)."""
    out = list(_menu_pre1220(role))
    try:
        if role == "manager" and quick_on(AR.get_db()):
            out.append(("s1220_log", "Log a service", url_for("s1220_log")))
    except Exception:                                                # noqa: BLE001
        pass
    return out


_init_pre1220 = init


def init(ar):
    """Every earlier mount, then the quick log's five addresses (only when R&M mounted)."""
    v = _init_pre1220(ar)
    if not MOUNTED:
        return v
    app = ar.app
    try:
        app.add_url_rule("/rm/log", "s1220_log", _quick_door(page_quick), methods=["GET", "POST"])
        app.add_url_rule("/rm/log/switch", "s1220_switch", ar.checker_required(_owner_only(post_quick_switch)), methods=["POST"])
        app.add_url_rule("/rm/log/<int:jid>/scan", "s1220_scan", _quick_door(quick_scan))
        app.add_url_rule("/rm/log/<int:jid>/slip", "s1220_slipadd", _quick_door(quick_slip_add), methods=["POST"])
        app.add_url_rule("/rm/log/<int:jid>/slip/view", "s1220_slip", ar.checker_required(quick_slip))
    except Exception as ex:                                          # noqa: BLE001
        print("S1220 quick log NOT mounted: %s" % ex, file=sys.stderr)
    return v
# ==================================================================================================== S1220 end


