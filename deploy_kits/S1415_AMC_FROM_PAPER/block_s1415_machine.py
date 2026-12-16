# ============================================================================================== S1415_AMC_FROM_PAPER (asset_machine.py)
# S1415 (Scan App S713, 16-Dec-2026). The owner, 14:40 IST: "Scan 448 is the AMC of a pathology equipment ... how to file it properly?";
# his "Fix both" 15:00. An AMC bill had no way from its own page to the machine it covers. Nothing above is edited.
#  1 The paper's page (Bills): under "Machine:", "File as a machine's AMC / warranty" -- a filled button when the paper's words say so, a
#    plain link otherwise; after one is filed, "covers one more machine". Not on a pharmacy paper, a patient's, a copy, a page, a
#    rejected one; a manager only with the machine pages on -- paper_line's own rules.
#  2 GET|POST /bills/<id>/cover: one form -- machine (the one the paper names is picked, never guessed between two), kind, provider, from,
#    till, cost, remind days -- filled from the paper. Save goes through cover_add itself, so its rules, reminder and audit are the same.
#    A line that is not understood comes back with everything typed kept. The same paper is never two live covers on one machine.
K_S1415 = "S1415"
_AMC_SAYS_S1415 = re.compile(r"\b(?:a\.?m\.?c|c\.?m\.?c|annual\s+maint\w*|maintenance\s+(?:contract|charges?|agreement)|service\s+contract|"
                             r"comprehensive\s+maint\w*|extended\s+warranty)\b", re.I)
_STOP_S1415 = {"lab", "nk", "dth", "the", "and", "for", "with", "under", "machine", "analyser", "analyzer", "system", "unit", "clinic", "room", "new", "old",
               "part", "ton", "reception", "chamber", "amc", "charges", "service", "annual", "pc", "licence", "printer", "ups", "ac"}
MON_S1415 = {m: i for i, m in enumerate(("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"), 1)}


def s1415_text(db, b):
    """What was read on the paper: the reader's lines and the paper's own (the desk's reading of it when the desk is there)."""
    bits = [b["vendor"] or "", b["notes"] or ""]
    for r in db.execute("SELECT item_name, make, model, serial_no FROM bill_items WHERE bill_id=? ORDER BY id", (b["id"],)):
        bits += [str(x or "") for x in r]
    try:
        r = db.execute("SELECT data FROM claude_reading WHERE bill_id=? AND ok=1", (b["id"],)).fetchone()
        d = json.loads(r[0] or "{}") if r else {}
        for i in (d.get("items") or []) if isinstance(d, dict) else []:
            if isinstance(i, dict):
                bits += [str(i.get(k) or "") for k in ("name", "make", "model", "serial")]
    except (sqlite3.Error, TypeError, ValueError):
        pass
    return " ; ".join(x for x in bits if x.strip())


def s1415_says(db, b):
    try:
        return bool(_AMC_SAYS_S1415.search(s1415_text(db, b)))
    except Exception:                                                # noqa: BLE001
        return False


def s1415_dates(text):
    out = []
    for m in re.finditer(r"(?<!\d)(\d{1,2})[\s./-]+([A-Za-z]{3,9}|\d{1,2})[\s./,-]+(\d{4}|\d{2})(?!\d)|(?<!\d)(\d{4})-(\d{1,2})-(\d{1,2})(?!\d)", text or ""):
        try:
            if m.group(4):
                d = datetime.date(int(m.group(4)), int(m.group(5)), int(m.group(6)))
            else:
                mo = int(m.group(2)) if m.group(2).isdigit() else MON_S1415.get(m.group(2)[:3].lower(), 0)
                y = int(m.group(3))
                d = datetime.date(y + 2000 if y < 100 else y, mo, int(m.group(1)))
            if 2015 <= d.year <= 2045:
                out.append(d)
        except ValueError:
            continue
    return out


def s1415_period(text):
    """(from, till) only when the paper writes ONE pair that runs 5 months to 6 years; else ('', '')."""
    ds = sorted(set(s1415_dates(text)))
    pairs = [(a, z) for i, a in enumerate(ds) for z in ds[i + 1:] if 150 <= (z - a).days <= 2200]
    return (pairs[0][0].isoformat(), pairs[0][1].isoformat()) if len(pairs) == 1 else ("", "")


def s1415_words(s):
    return {w for w in re.findall(r"[a-z0-9]+", str(s or "").lower()) if (len(w) >= 3 or (w.isdigit() and len(w) > 1)) and w not in _STOP_S1415}


def s1415_machines(db, b, text):
    """([rows for the list], the id the paper names or None). Real machines this person may see; the paper's own lane first."""
    where, params = AR.visible_assets_where()
    rows = [dict(r) for r in db.execute(
        "SELECT a.id, a.name, a.serial_no, a.category, l.name loc FROM assets a JOIN locations l ON l.id=a.location_id WHERE " + where +
        " AND COALESCE(a.status,'Active') NOT IN ('Retired','Sold') AND COALESCE(a.category,'')<>'Document / Licence' AND COALESCE(a.kind,'Asset')<>'Consumable' "
        "ORDER BY lower(a.name)", params)]
    tw = s1415_words(text)
    flat = re.sub(r"[^a-z0-9]", "", str(text or "").lower())
    lab = _lane(b) == "lab_purchase"
    for r in rows:
        sn = re.sub(r"[^a-z0-9]", "", str(r["serial_no"] or "").lower())
        r["score"] = len(s1415_words(r["name"]) & tw) + (5 if len(sn) >= 5 and sn in flat else 0)
        r["lab"] = (r["category"] or "") == "Lab Equipment" or (r["name"] or "").lower().startswith("lab ")
    top = sorted((r["score"] for r in rows), reverse=True)[:2]
    pick = next((r["id"] for r in rows if top and top[0] > 0 and r["score"] == top[0]), None) if (top and (len(top) < 2 or top[0] > top[1])) else None
    rows.sort(key=lambda r: (0 if r["lab"] == lab else 1, (r["name"] or "").lower()))
    return rows, pick


def s1415_guess(db, b):
    """The form's first filling."""
    t = s1415_text(db, b)
    frm, till = s1415_period(t)
    tl = t.lower()
    kind = ("cmc" if re.search(r"\bc\.?m\.?c\b|comprehensive", tl) else "warranty" if re.search(r"extended\s+warranty", tl) else
            "insurance" if re.search(r"\binsurance\b", tl) else "amc")
    had = s1415_covers(db, b["id"])
    cost = "" if had or b["total_amount"] is None else ("%.2f" % b["total_amount"]).rstrip("0").rstrip(".")
    return {"kind": kind, "provider": b["vendor"] or "", "from_day": dmy(frm) if frm else "", "till_day": dmy(till) if till else "", "cost": cost,
            "remind_days": str(REMIND_DEFAULT), "machine": ""}


def s1415_covers(db, bid):
    """The live covers this paper stands on: [(asset id, machine, kind word, till)]."""
    return [(r["id"], r["name"], KIND_NAME.get(r["kind"], "Cover"), dmy(r["till_day"])) for r in db.execute(
        "SELECT a.id, a.name, c.kind, c.till_day FROM asset_cover c JOIN assets a ON a.id=c.asset_id AND a.created_at=c.asset_created_at "
        "JOIN bills b ON b.id=c.bill_id AND b.created_at=c.bill_created_at WHERE c.bill_id=? AND c.voided_at='' ORDER BY c.id", (bid,))]


def s1415_why_not(db, b, owner):
    if b is None:
        return "There is no such paper."
    if not owner and not machine_on(db):
        return "The machine pages are not open for you."
    why = refusal(b, owner)
    if why:
        return why
    if b["status"] == "rejected" or _col(b, "dup_of") or _col(b, "page_of"):
        return "%s is set aside, a copy or a page of another paper — open the real paper." % _stamp(b)
    if not (b["stamp_no"] or "").strip():
        return "This paper has no number yet."
    return ""


_paper_line_pre1415 = paper_line


def paper_line(b):                                                   # noqa: F811 -- S1415: the way to the machine's cover
    was = _paper_line_pre1415(b)
    try:
        db, owner = AR.get_db(), _owner()
        if g.user["role"] not in ("owner", "manager") or s1415_why_not(db, b, owner):
            return was
        had = s1415_covers(db, b["id"]) if owner else [c for c in s1415_covers(db, b["id"]) if c[0] in {i for i, _n, _w in linked(db, b["id"], owner)}]
        return was + Markup(render_template_string(
            """<span id=s1415>{% if had %}{% for a, n, k, t in had %}<span class="badge green">{{k}} of {{n}} till {{t}}</span> {% endfor %}<a href="{{u}}">covers one more machine ›</a>
{%- elif says %}<a class="btn small" href="{{u}}" style="background:#0F5F5F;color:#fff">File as a machine's AMC ›</a>{% else %}<a href="{{u}}" class=muted>A machine's AMC or warranty? File it ›</a>{% endif %}</span><br>""",
            had=had, says=s1415_says(db, b), u=url_for("s1415_cover", bid=b["id"])))
    except Exception as ex:                                          # noqa: BLE001 -- the page goes on as before
        print("asset_machine S1415 line: %s" % ex, file=sys.stderr)
        return was


S1415_TPL = """<style>#s1415f{max-width:680px}#s1415f label{display:block;font-weight:600;margin-top:12px}#s1415f input,#s1415f select{width:100%;min-height:42px;box-sizing:border-box}
#s1415f .two{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:0 12px}#s1415f .yr{min-height:42px;margin-top:6px}</style>
<p><a class="btn small" href="{{url_for('bill_view',bid=b['id'])}}">← {{stamp}}</a> <a class="btn small" href="{{url_for('bill_file',bid=b['id'])}}" target=_blank>See the paper ›</a></p>
<h2>File {{stamp}} as a machine's AMC</h2>
<div class=card id=s1415f><p class=muted style="margin-top:0">The bill stays where it is ({{lane}}) and is counted once. This tells the machine it is covered, and till when.</p>
{% if err %}<p class="badge red" id=s1415err style="white-space:normal">{{err}}</p>{% endif %}
{% if had %}<p class=muted>Already on {% for a, n, k, t in had %}<b>{{n}}</b> ({{k}} till {{t}}){{', ' if not loop.last}}{% endfor %}. Leave the cost blank here if it is the same amount.</p>{% endif %}
<form method=post><input type=hidden name=paper value="{{b['stamp_no']}}"><label>Which machine?</label><select name=machine required><option value="">— choose the machine —</option>
{% for r in machines %}<option value="{{r.id}}"{{' selected' if v.machine == r.id|string}}>{{r.name}}{% if r.serial_no %} · s/n {{r.serial_no}}{% endif %}</option>{% endfor %}</select>
{% if named %}<div class=muted id=s1415named>Picked from the words on the paper — check it.</div>{% endif %}
<div class=two><div><label>Kind</label><select name=kind>{% for k, n in kinds %}<option value="{{k}}"{{' selected' if v.kind == k}}>{{n}}{{' (service only)' if k == 'amc'}}{{' (parts included)' if k == 'cmc'}}</option>{% endfor %}</select></div>
<div><label>Company</label><input name=provider value="{{v.provider}}"></div>
<div><label>From</label><input name=from_day id=s1415a value="{{v.from_day}}" placeholder="dd-mm-yyyy"></div>
<div><label>Till *</label><input name=till_day id=s1415z value="{{v.till_day}}" placeholder="dd-mm-yyyy" required><button type=button class="btn small yr" id=s1415y>One year from “From”</button></div>
<div><label>Cost ₹</label><input name=cost value="{{v.cost}}" inputmode=decimal></div>
<div><label>Remind how many days before</label><input name=remind_days value="{{v.remind_days}}" inputmode=numeric></div></div>
<br><button>Save</button></form></div>
<script>(function(){var a=document.getElementById('s1415a'),z=document.getElementById('s1415z'),y=document.getElementById('s1415y');if(!y)return;
y.addEventListener('click',function(){var m=/^\\s*(\\d{1,2})[-\\/.](\\d{1,2})[-\\/.](\\d{4})\\s*$/.exec(a.value);if(!m){a.focus();return;}
var d=new Date(+m[3]+1,+m[2]-1,+m[1]);d.setDate(d.getDate()-1);function p(n){return(n<10?'0':'')+n;}z.value=p(d.getDate())+'-'+p(d.getMonth()+1)+'-'+d.getFullYear();});})();</script>"""


def s1415_cover(bid):
    if g.user["role"] not in ("owner", "manager"):
        abort(403)
    db, owner = AR.get_db(), _owner()
    b = db.execute("SELECT * FROM bills WHERE id=?", (bid,)).fetchone()
    if b is None:
        abort(404)
    if hasattr(AR, "_private_s544") and AR._private_s544(b):
        abort(403)
    why = s1415_why_not(db, b, owner)
    if why:
        flash(why)
        return redirect(url_for("bill_view", bid=bid))
    text = s1415_text(db, b)
    rows, pick = s1415_machines(db, b, text)
    v, err, named = s1415_guess(db, b), "", False
    if request.method == "POST":
        f = request.form
        v = {k: (f.get(k) or "").strip() for k in v}
        try:
            aid = int(v["machine"]) if v["machine"].isdigit() else 0
            if aid not in {r["id"] for r in rows}:
                raise Refused("Choose the machine. Nothing was saved.")
            if v["kind"] not in KIND_NAME:
                raise Refused("Choose the kind of cover. Nothing was saved.")
            till, frm = _date(v["till_day"], "till date", required=True), _date(v["from_day"], "from date")
            if frm and frm > till:
                raise Refused("The cover ends before it starts. Nothing was saved.")
            _money(v["cost"])
            if not re.fullmatch(r"\d{1,4}", v["remind_days"] or str(REMIND_DEFAULT)):
                raise Refused("Remind days must be a number. Nothing was saved.")
            ppr = find_paper(db, f.get("paper"))
            if ppr is None or ppr["id"] != bid:
                raise Refused("Open the paper again. Nothing was saved.")
            if any(c[0] == aid for c in s1415_covers(db, bid)):
                raise Refused("%s is already on this machine's cover history. Nothing was saved." % _stamp(b))
            return cover_add(AR.asset_or_403(aid))                   # its own rules, reminder, audit and words; the paper by its number
        except Refused as e:
            err = str(e)
    elif pick:
        v["machine"], named = str(pick), True
    return AR.page(S1415_TPL, b=b, stamp=_stamp(b), lane=AR.LANES.get(_lane(b), (_lane(b),))[0], v=v, err=err, named=named, machines=rows, kinds=KINDS,
                   had=s1415_covers(db, bid) if owner else [], flow=AR._flow("A machine's AMC", url_for("bill_view", bid=bid)))


_init_pre1415 = init


def init(ar):                                                        # noqa: F811 -- S1415: the paper's own door
    v = _init_pre1415(ar)
    ar.app.add_url_rule("/bills/<int:bid>/cover", "s1415_cover", ar.login_required(s1415_cover), methods=["GET", "POST"])
    return v
