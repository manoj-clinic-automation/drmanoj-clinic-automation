"""make_s1100 -- kit S1100_PACK_PARTS_2_4 (the parent, S606, 06-Dec-2026). Remakes the two TO files from the LIVE bytes (S1099's TO):
packs.py gains ONE appended block; packs.html four exact, counted edits. No patient data.

THE OWNER, 00:43 IST 06-Dec ('Ok' to the rest of the mock-up https://claude.ai/artifact/T2EM9D7nAFHDqco2sbyJeR):
part 2 -- the statements on their own cadence (SBI savings / loans quarterly, PPF and Union Bank half-yearly, Zerodha quarterly):
          one table, every month: the last period (on the shelf or not), the next and when it is due. Read from the shelf's own cells().
part 4 -- the scanned bills of the month in every clinic group the pack did not carry (procedure room, X-ray films, stationery,
          other consumables, construction not marked for the accountant, repair & maintenance): bills / challans / other papers,
          what is left, and a send tick (off by default) that puts the group's numbered bundle in the pack (S875's build_bundle,
          tick 'send8:<lane>'). Read only from the asset app's database (the Scan App's) -- nothing written there.
Part 3 (Marg -> Tally, GST CMP-08, GSTR-4) needs uploads: a later kit.
Usage: make_s1100.py <live packs.py> <live packs.html> <outdir>"""
import hashlib
import os
import sys

FROM = {"packs.py": "db4eac74d12080c5bf138d6f8ab6aedc", "packs.html": "255c5e00114d66aeddb9ef72e0208ed6"}

BLOCK = '''

# ---------------------------------------------------------------------------------------------------- S1100 (the parent, S606)
# THE OWNER, 00:43 IST 06-Dec-2026 ('Ok' to the rest of the packs mock-up): part 2 -- the statements on their own cadence, every
# month; part 4 -- the scanned bills of every clinic group the pack did not carry, each with a send tick (off by default).
S1100_LANES = (("procedure_room", "Procedure-room consumables", ("procedure",)),
               ("xray_films", "X-ray films", ("xray", "xray_small", "xray_11x14")),
               ("stationery", "Stationery & packaging", ("stationery",)),
               ("other_consumables", "Other clinic consumables", ("others",)),
               ("construction_other", "Construction (not marked for the accountant)", ("construction",)),
               ("repair_maintenance", "Repair & maintenance", ("rm",)))
S1100_KIND = {"challan": "challan", "estimate": "estimate slip", "receipt": "receipt", "statement": "statement", "credit_note": "credit note"}


def _s1100_add(ym, n):
    t = int(ym[:4]) * 12 + int(ym[5:7]) - 1 + n
    return "%04d-%02d" % (t // 12, t % 12 + 1)


def s1100_cadence(con, month):
    """S1100: one line per cadence slot -- its last period ending in or before `month` (on the shelf or not) and the next one."""
    ensure(con)
    retired = _csv_setting(con, "packs.retired_slots")
    today, cache, out = _today().isoformat(), {}, []
    for s in [dict(r) for r in con.execute("SELECT key, holder_label, bank FROM stmt_slot ORDER BY sort")]:
        k = s["key"]
        every = SLOT_EVERY.get(k, 1)
        if every <= 1 or k in retired:
            continue
        last = month
        for _i in range(every):
            if _period_end_month(last, every):
                break
            last = _s1100_add(last, -1)
        if last not in cache:
            cache[last] = {c["slot"]: c for c in cells(con, last)}
        c = cache[last].get(k)
        have = bool(c and c.get("file"))
        nxt = _s1100_add(last, every)
        if have:
            status, left = "ready", "on the shelf"
        elif _month_end(last) < today:
            status = "missing"
            left = "not on the shelf" + (MANUAL_HINT.get(s["bank"]) or ((" — download it from %s, then use the Add statements box on this page" % s["bank"])
                                                                         if s["bank"] in MANUAL_BANKS else " yet"))
        else:
            status, left = "notdue", "due after %s" % _dmy(_month_end(last))
        out.append(dict(key=k, label=s["holder_label"], bank=s["bank"], every=every,
                        cadence={3: "Quarterly", 6: "Half-yearly"}.get(every, "Every %d months" % every),
                        last=_period_words(last, every), status=status, left=left, file=(c["file"]["name"] if have else None),
                        next=_period_words(nxt, every), next_due=_dmy(_month_end(nxt))))
    return out


def s1100_lanes(con, month):
    """S1100: (lanes, why) -- the month's scanned papers in each clinic group the pack did not carry. Read only."""
    acon = _assets_con()
    if acon is None:
        return [], "the asset app's database is not readable from here"
    out = []
    try:
        cols = {r[1] for r in acon.execute("PRAGMA table_info(bills)")}
        if not {"lane", "subgroup"} <= cols:
            return [], "the asset app has no groups yet"
        mcol = "COALESCE(NULLIF(bill_month,''), substr(bill_date,1,7))" if "bill_month" in cols else "substr(bill_date,1,7)"
        dk = "COALESCE(doc_kind,'bill')" if "doc_kind" in cols else "'bill'"
        cs = "COALESCE(challan_state,'')" if "challan_state" in cols else "''"
        ta = "COALESCE(to_accountant,0)" if "to_accountant" in cols else "0"
        for key, label, subs in S1100_LANES:
            lanes = "('clinic','other_doc','owner_expense')" if key == "construction_other" else "('clinic')"
            rs = [dict(r) for r in acon.execute(
                "SELECT id, stamp_no, vendor, bill_no, bill_date, total_amount, source_stored, late_for, created_at, %s AS bmonth, %s AS dk, "
                "%s AS cs, %s AS ta FROM bills WHERE COALESCE(lane,'clinic') IN %s AND status<>'rejected' AND COALESCE(subgroup,'') IN (%s) "
                "AND %s=? ORDER BY bill_date, id" % (mcol, dk, cs, ta, lanes, ",".join("?" * len(subs)), mcol), tuple(subs) + (month,))]
            if key == "construction_other":
                rs = [r for r in rs if not (r["ta"] and r["dk"] == "bill")]          # those are 8.4's
            bills = [r for r in rs if r["dk"] == "bill" or (r["dk"] == "challan" and r["cs"] == "final")]
            chal = [r for r in rs if r["dk"] == "challan" and r["cs"] != "final"]
            other = {}
            for r in rs:
                if r not in bills and r not in chal:
                    w = S1100_KIND.get(r["dk"], r["dk"] or "paper")
                    other[w] = other.get(w, 0) + 1
            parts = ["%d bill%s" % (len(bills), "" if len(bills) == 1 else "s")] if bills else []
            parts += ["%d challan%s" % (len(chal), "" if len(chal) == 1 else "s")] if chal else []
            parts += ["%d %s%s" % (n, w, "" if n == 1 else "s") for w, n in sorted(other.items())]
            tot = sum(float(r["total_amount"] or 0) for r in bills)
            if bills and not chal:
                status, left = "ready", "bills Rs %s" % "{:,.0f}".format(tot)
            elif chal:
                status, left = "waiting", "the vendor's bill for the %d challan%s" % (len(chal), "" if len(chal) == 1 else "s") + ((" (bills so far Rs %s)" % "{:,.0f}".format(tot)) if bills else "")
            elif other:
                status, left = "waiting", "%s only -- the bill when it comes" % " and ".join(sorted(other))
            else:
                status, left = "none", "nothing this month"
            out.append(dict(key=key, label=label, scanned=" . ".join(parts) or "none", bills=len(bills), status=status, left=left, bill_rows=bills))
    finally:
        acon.close()
    return out, ""


_s1100_pack_rows = pack_rows


def pack_rows(con, month, light=False):              # noqa: F811 -- the page, the mail and the checklist read this name
    """S1100: a ticked clinic group goes as its own numbered bundle (a row only while it is ticked, so the counts stay as they were)."""
    rows, att = _s1100_pack_rows(con, month, light)
    try:
        sent8 = {str(x[0])[6:] for x in con.execute("SELECT item FROM pack_tick WHERE month=? AND item LIKE 'send8:%'", (month,))}
        if not sent8 & {k for k, _l, _s in S1100_LANES}:
            return rows, att
        found, _why = s1100_lanes(con, month)
    except Exception:                                    # noqa: BLE001
        return rows, att
    for ln in found:
        if ln["key"] not in sent8 or not ln["bill_rows"]:
            continue
        b, why = build_bundle(con, month, ln["key"], count_only=light, pre=(ln["bill_rows"], [], ""))
        name = "%s - %s.pdf" % (ln["label"], _month_name(month))
        rows.append(dict(key="bundle:" + ln["key"], title="9 · Scanned bills: %s (numbered bundle + index)" % ln["label"], status="ready" if b else "missing",
                         why=why or "", files=[name] if (b and not light) else [], preview=None, sanjeevni=False, s1100=True,
                         optin=dict(key="bundle:" + ln["key"], lane=ln["key"], on=True, can=bool(b))))
        if b and not light:
            att.append((name, b, "application/pdf"))
    return rows, att


@bp.route("/finance/packs/api/s1100")
def api_s1100():
    """S1100: parts 2 and 4 of the packs page -- the cadence statements and every clinic group's scans (read only)."""
    u, err = _owner()
    if err:
        return err
    m = str(request.args.get("month") or "")
    if not _good_month(m):
        return jsonify(ok=False, error="bad_month"), 400
    con = _db()
    ensure(con)
    try:
        cad, cw = s1100_cadence(con, m), ""
    except Exception as ex:                              # noqa: BLE001
        cad, cw = [], "the cadence statements could not be read (%s)" % type(ex).__name__
    try:
        lanes, lw = s1100_lanes(con, m)
    except Exception as ex:                              # noqa: BLE001
        lanes, lw = [], "the asset app could not be read (%s)" % type(ex).__name__
    sent8 = {str(x[0])[6:] for x in con.execute("SELECT item FROM pack_tick WHERE month=? AND item LIKE 'send8:%'", (m,))}
    for ln in lanes:
        ln.pop("bill_rows", None)
        ln["on"] = ln["key"] in sent8
    return jsonify(ok=True, month=m, cadence=cad, cadence_why=cw, lanes=lanes, lanes_why=lw)
'''

SECTIONS = ('<div id="rows">loading…</div></div></details>\n'
            '<!-- S1100: parts 2 and 4 of the packs mock-up -->\n'
            '<details class="sec" id="d_cad" open><summary>Statements on their own cadence <span class="sm">SBI savings and loans quarterly · '
            'PPF and Union Bank half-yearly · Zerodha</span></summary><div class="in"><div id="cad">loading…</div></div></details>\n'
            '<details class="sec" id="d_lanes" open><summary>Scanned bills of the month — every clinic group <span class="sm">tick a group to send '
            'it with the pack</span></summary><div class="in"><div id="lanes">loading…</div></div></details>')

JS = r'''
/* S1100: parts 2 and 4 of the mock-up -- the cadence statements and every clinic group's scans, read from /finance/packs/api/s1100 */
function s1100Part1(j){var c={};for(var k in j)c[k]=j[k];c.rows=(j.rows||[]).filter(function(r){return !r.s1100});return c}
function s1100Load(m){fetch("/finance/packs/api/s1100?month="+encodeURIComponent(m)+"&_="+Date.now(),{cache:"no-store"}).then(function(r){return r.json()}).then(function(d){
  if(!d.ok){$("cad").innerHTML=$("lanes").innerHTML='<span class="bad">'+esc(d.message||d.error)+'</span>';return}
  $("cad").innerHTML=s1100Cad(d); $("lanes").innerHTML=s1100Lanes(d)}).catch(function(e){$("cad").innerHTML='<span class="bad">could not be read</span>'})}
function s1100Chip(s){return s==="ready"?'<span class="c99 cr">Ready</span>':(s==="missing"?'<span class="c99 cm">Missing</span>':(s==="waiting"?'<span class="c99 cw">Waiting</span>':'<span class="c99 cn">'+(s==="none"?"None":"Not due")+'</span>'))}
function s1100Sort(a){var rk={missing:0,waiting:1,ready:2,notdue:3,none:4};return a.map(function(x,i){return [x,i]}).sort(function(p,q){return ((rk[p[0].status]||0)-(rk[q[0].status]||0))||(p[1]-q[1])}).map(function(p){return p[0]})}
function s1100Cad(d){var rc={missing:"r-miss",waiting:"r-wait"}, c=s1100Sort(d.cadence||[]);
  return (c.length?'<table class="t99"><tr><th>Account</th><th>Comes</th><th>Period</th><th>Status</th><th>What is left</th><th>Next</th></tr>'+c.map(function(x){return '<tr class="'+(rc[x.status]||"")+'"><td>'+esc(x.label)+'</td><td>'+esc(x.cadence)+'</td><td>'+esc(x.last)+'</td><td>'+s1100Chip(x.status)+'</td><td>'+esc(x.left)+(x.file?'<br><span class="mut">'+esc(x.file)+'</span>':'')+'</td><td class="mut">'+esc(x.next)+' — due after '+esc(x.next_due)+'</td></tr>'}).join("")+'</table>':'<span class="mut">No statement on its own cadence is set up.</span>')+(d.cadence_why?'<div class="bad">'+esc(d.cadence_why)+'</div>':'')+
    '<div class="mut" style="margin-top:6px">In the month a period ends, its statements are also lines of the bank statements above, ticked to go.</div>'}
function s1100Lanes(d){var rc={missing:"r-miss",waiting:"r-wait"}, l=s1100Sort(d.lanes||[]);
  return (l.length?'<table class="t99"><tr><th>Group</th><th>Scanned this month</th><th>Status</th><th>What is left</th><th>Send with pack</th></tr>'+l.map(function(x){return '<tr class="'+(rc[x.status]||"")+'"><td>'+esc(x.label)+'</td><td>'+esc(x.scanned)+'</td><td>'+s1100Chip(x.status)+'</td><td>'+esc(x.left)+'</td><td>'+(x.bills?'<label class="snd"><input type="checkbox" '+(x.on?'checked ':'')+'onchange="sendPick([\'bundle:'+esc(x.key)+'\'],this.checked)"> send</label>':'<span class="mut">—</span>')+'</td></tr>'}).join("")+'</table>':'')+(d.lanes_why?'<div class="mut">'+esc(d.lanes_why)+'</div>':'')+
    '<div class="mut" style="margin-top:6px">Dr Bhawna\'s lab purchase, the two expense files and the construction bills marked for the accountant are lines 8.1–8.4 of the pack above. A ticked group goes as its own numbered bundle.</div>'}
function tick(k){'''


def sub(src, old, new, n=1, what=""):
    c = src.count(old)
    if c != n:
        sys.stderr.write("ANCHOR %s: found %d, expected %d\n" % (what or old[:60], c, n))
        sys.exit(1)
    return src.replace(old, new)


def make_py(s):
    if "S1100" in s or "S1099 (the parent, S606)" not in s:
        sys.stderr.write("ANCHOR: the S1099 block must be the tail and S1100 absent\n")
        sys.exit(1)
    for need in ("\ndef cells(con, month):", "\ndef build_bundle(con, month, lane, count_only=False, pre=None):", "\ndef _assets_con():",
                 "\ndef _period_end_month(month, every):", "\ndef _period_words(month, every):", "\ndef _csv_setting(con, key):",
                 "\nSLOT_EVERY = {", "\nMANUAL_HINT = {", "\nMANUAL_BANKS = (", "\ndef api_sendpick():"):
        if s.count(need) != 1:
            sys.stderr.write("ANCHOR %s: found %d\n" % (need.strip(), s.count(need)))
            sys.exit(1)
    return s.rstrip("\n") + "\n" + BLOCK


def make_html(s):
    if "S1100" in s or "s1099Rows" not in s:
        sys.stderr.write("ANCHOR: S1099's page must be the ground and S1100 absent\n")
        sys.exit(1)
    s = sub(s, "table.sub{margin-top:6px}", ".cn{background:#ecebe7;color:#555}table.sub{margin-top:6px}", what="style")
    s = sub(s, '<div id="rows">loading…</div></div></details>', SECTIONS, what="pack section end")
    s = sub(s, "    $(\"rows\").innerHTML=s1099Rows(j);   /* S1099: the mock-up's table (was S875/S1098's one row per item) */",
            "    $(\"rows\").innerHTML=s1099Rows(s1100Part1(j)); s1100Load(j.month);   /* S1099 . S1100: parts 2 and 4 below */", what="rows line")
    s = sub(s, "\nfunction tick(k){", JS, what="functions")
    return s


def main():
    py_in, html_in, outd = sys.argv[1], sys.argv[2], sys.argv[3]
    os.makedirs(outd, exist_ok=True)
    for path, name, fn in ((py_in, "packs.py", make_py), (html_in, "packs.html", make_html)):
        raw = open(path, "rb").read()
        h = hashlib.md5(raw).hexdigest()
        if h != FROM[name]:
            sys.stderr.write("FROM %s is %s, not %s\n" % (name, h[:8], FROM[name][:8]))
            sys.exit(1)
        out = fn(raw.decode("utf-8")).encode("utf-8")
        with open(os.path.join(outd, name), "wb") as fh:
            fh.write(out)
        print("MADE %s %s" % (name, hashlib.md5(out).hexdigest()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
