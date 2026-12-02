#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_s1059.py -- S1059_RM_CORE: exact, counted edits on the FROM bytes (md5-pinned) -> the TO files.

    python3 -B make_s1059.py <from dir> <to dir>

FROM pins (the 02-Dec bundle): asset_register.py 1c0883b0 . sorting_desk.py 2eeb8b39 . clinic_papers.py 91305fe0.
Every edit names its old text and how many times it must occur (1); a miss stops the build, nothing written.
"""
import hashlib
import os
import sys

FROM, TO = sys.argv[1], sys.argv[2]
PINS = {"asset_register.py": "1c0883b0", "sorting_desk.py": "2eeb8b39", "clinic_papers.py": "91305fe0"}


def md5(b):
    return hashlib.md5(b).hexdigest()


def load(n):
    raw = open(os.path.join(FROM, n), "rb").read()
    if md5(raw)[:8] != PINS[n]:
        sys.exit("STOP: %s is %s, not its FROM pin %s" % (n, md5(raw)[:8], PINS[n]))
    return raw.decode("utf-8")


def edit(s, old, new, n=1, name=""):
    c = s.count(old)
    if c != n:
        sys.exit("STOP: %s: %r found %d times, expected %d" % (name, old[:70], c, n))
    return s.replace(old, new)


# ============================================================================================ clinic_papers.py
cp = load("clinic_papers.py")
cp = edit(cp, '    "patient_paper":    "A patient\'s paper",\n}',
          '    "patient_paper":    "A patient\'s paper",\n'
          '    "rm":               "Repair & maintenance",                # S1059 (D1217): the sorting desk only, the clinic lane only -- kept apart\n}',
          name="cp SUB")
cp = edit(cp, 'APART_KEYS = SECTION_KEYS + ("implant_stock", "clinic_equipment", "patient_paper")     # S551: never a consumable\n',
          'APART_KEYS = SECTION_KEYS + ("implant_stock", "clinic_equipment", "patient_paper", "rm")     # S551: never a consumable; S1059: R&M\n',
          name="cp APART_KEYS")
cp = edit(cp, '    if to in CONSUMABLE and lane != "clinic":\n',
          '    if (to in CONSUMABLE or to == "rm") and lane != "clinic":      # S1059: R&M is a clinic-lane group too\n', name="cp set_group")
cp = edit(cp, '        if lane == "clinic" and g in CONSUMABLE and not (',
          '        if lane == "clinic" and (g in CONSUMABLE or g == "rm") and not (', name="cp supplier_history")
# the line above: S1059 -- an R&M supplier counts as its own group, so auto_home's Rule 2 never puts its next paper in a consumable

# ============================================================================================ sorting_desk.py
sd = load("sorting_desk.py")
sd = edit(sd, 'CREDIT_NOTES = "S835"         #',
          'RM_S1059 = "S1059"            # S1059_RM_CORE: the desk\'s "Repair & maintenance" choice -- its short form makes the job (rm.py)\n'
          'CREDIT_NOTES = "S835"         #', name="sd const")
sd = edit(sd, '                ("construction", "Construction work"))),\n',
          '                ("construction", "Construction work"), ("rm", "Repair & maintenance"))),      # S1059 (offered while rm.py is mounted: the owner; Shavez while rm.on is ON)\n',
          name="sd DESTINATIONS")
sd = edit(sd, '    "construction": "Counted on its own; never called clinic or MK by the system.",\n',
          '    "construction": "Counted on its own; never called clinic or MK by the system.",\n'
          '    "rm": "Repair & maintenance — counted in the R&M section; the accountants’ pack gets it as a clinic repair, never as construction "\n'
          '          "and never as an asset. Fill the short form; the rest on the job card later.",                             # S1059\n',
          name="sd NOTES")
sd = edit(sd, '            ("batteries.on", "Batteries for Shavez"),                                   # S571 item 6 (absent = OFF)\n',
          '            ("batteries.on", "Batteries for Shavez"),                                   # S571 item 6 (absent = OFF)\n'
          '            ("rm.on", "Repair & maintenance for Shavez"),                               # S1059 (absent = OFF)\n',
          name="sd SWITCHES")
sd = edit(sd, '                  ("clinic_equipment", "Clinic equipment", ("clinic_equipment",)))\n',
          '                  ("clinic_equipment", "Clinic equipment", ("clinic_equipment",)),\n'
          '                  ("rm", "Repair & maintenance", ("rm",)))                                     # S1059: the clinic lane\'s R&M papers\n',
          name="sd MONTH_SECTIONS")
sd = edit(sd, '    if sg in CLINIC_DEST + LEFT_ON_LANE + (PATIENT,):\n',
          '    if sg in CLINIC_DEST + LEFT_ON_LANE + (PATIENT, "rm"):                       # S1059\n', name="sd current_dest")
sd = edit(sd, '            **_s571_paper(db, b, owner),                                                     # S571: the battery offer (nothing without batteries.py)\n',
          '            **_s571_paper(db, b, owner),                                                     # S571: the battery offer (nothing without batteries.py)\n'
          '            **_s1059_paper(db, b, owner),                                                    # S1059: the R&M panel (nothing without rm.py)\n',
          name="sd paper_json")
sd = edit(sd, '    accept = False\n    if dest in CLINIC_DEST:\n',
          '    accept = False\n    if dest == "rm":                                                # S1059: the lane follows For whom\n'
          '        accept = _s1059_place(db, b, p, status0)\n    elif dest in CLINIC_DEST:\n', name="sd save branch")
sd = edit(sd, '    msgs += _s732_post(db, bid, p, dest)                            # S732: the Other lines (the paper\'s item lines)\n',
          '    msgs += _s732_post(db, bid, p, dest)                            # S732: the Other lines (the paper\'s item lines)\n'
          '    msgs += _s1059_post(db, bid, p, dest)                           # S1059: the R&M job made, or the paper joined to one\n',
          name="sd save post")
sd = edit(sd, '    return {"message": "%s → %s.%s" % (st, DEST_NAME[dest], (" " + " ".join(msgs)) if msgs else ""),\n            "status": b["status"]}\n',
          '    return {"message": "%s → %s.%s" % (st, DEST_NAME[dest], (" " + " ".join(msgs)) if msgs else ""),\n            "status": b["status"], **_s1059_res(p)}      # S1059: the job card to open\n',
          name="sd save return")
sd = edit(sd, '    groups = [[t, [list(d) for d in items if (d[0] != "personal" or owner)]] for t, items in DESTINATIONS]\n',
          '    groups = [[t, [list(d) for d in items if (d[0] != "personal" or owner) and (d[0] != "rm" or _s1059_rm(db, owner) is not None)]]      # S1059\n'
          '              for t, items in DESTINATIONS]\n', name="sd desk_page groups")
sd = edit(sd, '<div class=box id=bt571 style="display:none"></div></div>\n',
          '<div class=box id=bt571 style="display:none"></div><div class=box id=rm1059 style="display:none"></div></div>\n', name="sd html box")
sd = edit(sd, 's571init(j);s715init(j);s835init(j);draw();drawList();});}',
          's571init(j);s1059init(j);s715init(j);s835init(j);draw();drawList();});}', name="sd js init")
sd = edit(sd, ' s560paint(j);s568paint(j);s634paint(j);s732paint(j);s571paint(j);s835paint(j);paint2();}',
          ' s560paint(j);s568paint(j);s634paint(j);s732paint(j);s571paint(j);s835paint(j);s1059paint(j);paint2();}', name="sd js paint")
sd = edit(sd, 'CN_PLACES = CLINIC_DEST + ("construction", "pharmacy")      #',
          'CN_PLACES = CLINIC_DEST + ("construction", "pharmacy", "rm")      # S1059: an R&M bill\'s credit note too.', name="sd CN_PLACES")
sd = edit(sd, 's715gate(ok);s739gate();s835gate();}', 's715gate(ok);s739gate();s835gate();s1059gate();}', name="sd js gate")
sd = edit(sd, 's739body(b,j);s835body(b,j);if($(\'pg_on\')', 's739body(b,j);s835body(b,j);s1059body(b,j);if($(\'pg_on\')', name="sd js body")
sd = edit(sd, ".then(function(j){if(!j.ok){$('err').textContent=j.error||'Not saved.';paint();return;}S.saved++;",
          ".then(function(j){if(!j.ok){$('err').textContent=j.error||'Not saved.';paint();return;}if(j.open1059){location.href=j.open1059;return;}S.saved++;",
          name="sd js post")
JS = r"""// S1059_RM_CORE: the Repair & maintenance panel -- the short form; Save makes the job RM-#### and opens its card (rm.py)
function s1059init(j){S.rm=null;var bx=$('rm1059');if(bx){bx.innerHTML='';bx.removeAttribute('data-for');}var r=j.rm;if(!r&&S.dest=='rm'){S.dest='';}
 if(r){S.rm={trade:'',place:'',person:'',addv:false,machine:'',final:'',fw:r.fw||'',paid:'',join:r.on_job?String(r.on_job):''};}}
function s1059opt(list,cur,blank){var h=(blank===null)?'':'<option value="">'+esc(blank)+'</option>';(list||[]).forEach(function(o){h+='<option value="'+esc(o[0])+'"'+(String(o[0])===String(cur)?' selected':'')+'>'+esc(o[1])+'</option>';});return h;}
function s1059line(){var bx=$('rm1059');if(!bx||!S.rm){return;}var e=bx.querySelector('[data-rmline]');if(e){e.textContent=S.rm.join?'Save joins this paper to that job — its card holds the rest.':'Save makes the job RM-#### and opens its card · nothing is guessed: an empty field stays empty and shows on the job as “to fill”.';}
 var nw=bx.querySelector('[data-rmnew]');if(nw){nw.style.display=S.rm.join?'none':'flex';}}
function s1059nj(){return ['receipt','statement','credit_note'].indexOf(S.kind)>=0;}
function s1059paint(j){var bx=$('rm1059');if(!bx){return;}var r=j.rm,pf=$('paidf');
 if(S.dest!='rm'||!r||!S.rm||s1059nj()){bx.style.display='none';return;}
 if(pf){pf.style.display='none';}
 if(bx.getAttribute('data-for')==String(j.id)&&bx.innerHTML){bx.style.display='flex';s1059line();return;}
 var R=S.rm,h='<b>Repair &amp; maintenance — the job</b>';
 if(r.on_job_word){h+='<div class=muted style="font-size:12px">'+esc(r.on_job_word)+'</div>';}
 h+='<label style="font-size:13px">Joins an open job? <select data-rm=join>'+s1059opt(r.jobs,R.join,'No — a new job')+'</select></label>';
 h+='<div data-rmnew style="display:flex;flex-direction:column;gap:4px;font-size:13px">';
 h+='<label>Trade <select data-rm=trade>'+s1059opt(r.trades,R.trade,'— to fill —')+'</select></label>';
 h+='<label>Where <select data-rm=place>'+s1059opt((r.places||[]).map(function(p){return [p,p];}),R.place,'— to fill —')+'</select></label>';
 h+='<label>Who attended <select data-rm=person>'+s1059opt(r.people,R.person,'— pick from the list —')+'</select></label>';
 if(r.vendor&&!r.vendor_known){h+='<label><input type=checkbox data-rm=addv style="width:auto;display:inline"'+(R.addv?' checked':'')+'> Add “'+esc(r.vendor)+'” to the list as a contractor</label>';}
 h+='<label>Machine (optional) <select data-rm=machine>'+s1059opt(r.machines,R.machine,'— none —')+'</select></label>';
 h+='<label>Final amount (Rs) <input data-rm=final inputmode=decimal value="'+esc(R.final)+'" placeholder="paper says '+esc(r.printed_word)+' — kept beside it"></label>';
 h+='<label>For whom <select data-rm=fw>'+s1059opt(r.fw_list,R.fw,'— choose —')+'</select></label>';
 h+='<label>Paid? <select data-rm=paid>'+s1059opt(r.paid_list,R.paid,null)+'</select></label></div>';
 h+='<div class=muted style="font-size:12px" data-rmline></div>';
 bx.innerHTML=h;bx.setAttribute('data-for',String(j.id));bx.style.display='flex';s1059line();}
function s1059gate(){if(!S.cur||S.dest!='rm'||!S.rm||s1059nj()){return;}if(!S.rm.join&&!S.rm.fw){$('save').disabled=true;$('save').textContent='Choose for whom';}}
function s1059body(b,j){if(S.dest=='rm'&&S.rm&&!s1059nj()){b.rm={trade:S.rm.trade,place:S.rm.place,person:S.rm.person,addv:!!S.rm.addv,machine:S.rm.machine,final:S.rm.final,fw:S.rm.fw,paid:S.rm.paid,join:S.rm.join};}}
function s1059set(t){if(!t||!t.hasAttribute||!t.hasAttribute('data-rm')||!S.rm){return false;}S.rm[t.getAttribute('data-rm')]=(t.type=='checkbox')?t.checked:t.value;return true;}
document.addEventListener('change',function(e){if(s1059set(e.target)){s1059line();paint2();}});
document.addEventListener('input',function(e){var t=e.target;if(t&&t.getAttribute&&t.getAttribute('data-rm')=='final'){s1059set(t);}});
"""
sd = edit(sd, "loadList(C.open||0);\n})();\n</script></body></html>\"\"\"\n",
          JS + "loadList(C.open||0);\n})();\n</script></body></html>\"\"\"\n", name="sd js functions")
PY = '''

# ---------------------------------------------------------------------------------------------- S1059_RM_CORE (D1217, D1219)
# The owner's word 08:22 IST 02-Dec-2026 (mock-up v2 FINAL): ONE new desk choice under Clinic expense, "Repair & maintenance", with
# a short form; Save makes the job RM-#### (rm.py) -- or joins the paper to an open job -- and opens its card. The paper's place
# follows For whom (never guessed -- the form refuses without it): Clinic -> the clinic lane, group 'rm' (accepted as a clinic
# group is); Dr MK personal -> his expense lane; NK Pathology -> the lab lane. Without rm.py the choice is not offered and the
# desk runs exactly as before.
def _s1059_rm(db=None, owner=None):
    """rm.py when it is mounted -- and, given the database, only when this person may use it (the owner; Shavez while rm.on is ON)."""
    m = sys.modules.get("rm")
    if m is None or not getattr(m, "MOUNTED", False):
        return None
    if db is not None and not m.may_see(db, "owner" if owner else "manager"):
        return None
    return m


def _s1059_lane(db, b, fw, status0):
    """Place a paper as R&M for 'clinic' / 'mk' / 'nk' (the desk's Save, and a job card's For whom). Returns: accept it?"""
    bid = b["id"]
    if fw == "clinic":
        _relane(db, b, "clinic", status0)
        _set_sub(db, bid, "rm", status0)
        b2 = _row(db, bid)
        if (b2["kind"] or "") == "Asset":                            # an R&M paper is never an asset purchase (once Clinic equipment)
            k0 = AR._lane_kind_status("clinic")[0]
            db.execute("UPDATE bills SET kind=? WHERE id=?", (k0, bid))
            AR._audit_bill(db, bid, "kind", {"from": "Asset", "to": k0, "via": "desk S1059"})
        return True
    if fw == "mk":
        _relane(db, b, "owner_expense", status0)
        _set_sub(db, bid, None, status0)
        if (_col(_row(db, bid), "pe_who") or None) is not None:
            db.execute("UPDATE bills SET pe_who=NULL WHERE id=?", (bid,))
            AR._audit_bill(db, bid, "pe_who", {"to": "mk", "via": "desk S1059"})
        return False
    if fw == "nk":
        _relane(db, b, "lab_purchase", status0)
        _set_sub(db, bid, None, status0)
        return False
    raise DeskError("Repair & maintenance: choose for whom.")


S1059_NOT_JOB = ("receipt", "statement", "credit_note")


def _s1059_place(db, b, p, status0):
    if str(p.get("kind") or "").strip() in S1059_NOT_JOB:             # filed with the R&M bill it pays / lowers (S560 / S835 chose
        return _s1059_lane(db, _row(db, b["id"]), "clinic", status0)  # 'rm' from that bill): no form, no job, never accepted as spend
    rm = _s1059_rm(db, _owner())
    if rm is None:
        raise DeskError("Repair & maintenance is not open on this server.")
    try:
        fw = rm.desk_for_whom(db, _row(db, b["id"]), p.get("rm"), _owner())
    except rm.Refused as e:
        raise DeskError(str(e))
    return _s1059_lane(db, _row(db, b["id"]), fw, status0)


def _s1059_post(db, bid, p, dest):
    rmm = _s1059_rm()                                                # mounted -- the job links are kept right whoever saves
    if rmm is None:
        return []
    try:
        if dest != "rm":
            try:
                return rmm.left_rm(db, bid, _owner())                # a paper placed elsewhere leaves its job (voided, audited)
            except sqlite3.OperationalError:                         # its tables not there: nothing to keep right
                return []
        if str(p.get("kind") or "").strip() in S1059_NOT_JOB:
            return rmm.receipt_filed(db, _row(db, bid), p, _owner())
    except rmm.Refused as e:
        raise DeskError(str(e))
    rm = _s1059_rm(db, _owner())
    if rm is None:
        raise DeskError("Repair & maintenance is not open on this server.")
    b = _row(db, bid)
    try:
        msg, jid = rm.from_desk(db, b, p.get("rm"), str(p.get("kind") or b["doc_kind"] or ""), _owner())
    except rm.Refused as e:
        raise DeskError(str(e))
    p["_s1059_open"] = url_for("s1059_job", jid=jid)
    return [msg]


def _s1059_res(p):
    return {"open1059": p["_s1059_open"]} if p.get("_s1059_open") else {}


def _s1059_paper(db, b, owner):
    """paper_json's S1059 part: the R&M panel's lists; {} without rm.py or on any error (the desk must never fail for it)."""
    rm = _s1059_rm(db, owner)
    if rm is None:
        return {}
    try:
        return rm.desk_offer(db, b, owner)
    except Exception as ex:                                          # noqa: BLE001
        print("S1059 panel: %s" % ex, file=sys.stderr)
        return {}
'''
if '\nif __name__ == "__main__":' in sd:
    sd = edit(sd, '\nif __name__ == "__main__":', PY + '\n\nif __name__ == "__main__":', name="sd py block")
else:
    sd = sd.rstrip("\n") + "\n" + PY

# ============================================================================================ asset_register.py
ar = load("asset_register.py")
ar = edit(ar, '    out += [("assets_list", "Machines", url_for("assets_list"))] + _s571_menu(r) + [("renewals", "Renewals", url_for("renewals")),      # S571\n',
          '    out += [("assets_list", "Machines", url_for("assets_list"))] + _s571_menu(r) + _s1059_menu(r) + [("renewals", "Renewals", url_for("renewals")),      # S571; S1059\n',
          name="ar menu")
AR_BLOCK = '''

# --- S1059_RM_CORE begin -- D1217, D1219 (02-Dec-2026): the Repair & Maintenance section (rm.py) ---------------------------------------
# Guarded: if rm.py is absent or cannot load, this app runs exactly as before -- the bar's tile and the desk's choice give nothing.
RM_S1059 = "S1059"


def _s1059_menu(role):
    """The bar's 'Repair & maintenance' item (rm.menu_items): the owner; a manager while rm.on is ON."""
    try:
        _m = _sys.modules.get("rm")
        if _m is not None and getattr(_m, "MOUNTED", False):
            return list(_m.menu_items(role))
    except Exception as _ex:                                      # noqa: BLE001
        print("S1059 menu: %s" % _ex, file=_sys.stderr)
    return []


try:
    import rm as _rm
    _rm.init(_sys.modules[__name__])
except Exception as _ex_s1059:                                 # noqa: BLE001
    print("rm NOT mounted: %s" % _ex_s1059, file=_sys.stderr)
# ---- S1059 end ------------------------------------------------------------------------------------------------------------------------
'''
# the app's main guard sits mid-file (line 5563); every later kit's block (S890 ... S1052) is appended at the foot, after it --
# gunicorn imports the module and never runs the guard. The foot must be S1052's end marker (read, not inferred).
if not ar.rstrip("\n").endswith("# ---- S1052 end " + "-" * 122):
    sys.exit("STOP: asset_register.py does not end with S1052's end marker")
ar = ar.rstrip("\n") + "\n" + AR_BLOCK

os.makedirs(TO, exist_ok=True)
for n, s in (("clinic_papers.py", cp), ("sorting_desk.py", sd), ("asset_register.py", ar)):
    raw = s.encode("utf-8")
    open(os.path.join(TO, n), "wb").write(raw)
    print("%-18s %s -> %s" % (n, PINS[n], md5(raw)[:8]))
