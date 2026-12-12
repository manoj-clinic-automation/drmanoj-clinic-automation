# ====================================================================================================== S1226_RM_BATCH_PICKERS
# His words 06:46 IST 12-Dec-2026 on the R&M page's Batch entry (S1221): "date box - date picker needed, item name, I type a few
# letters and suggestions come"; and 07:04 on the portal tile's line (S1225): "Next upkeep is scooty in January?". Three changes:
#   Date    a date picker (the phone's / browser's own calendar), today the latest it offers; empty = today, as before. A date picked
#           still copies down to the rows below that have none of their own.
#   Machine a box to type in: a few letters of the machine, printer, vehicle or place and the matching names come up (its group
#           beside each); the one picked is saved exactly as before. A name typed that is on no list turns the box red and the row
#           counts as empty until it is put right.
#   Tile    the portal tile's line (GET /rm/api/tile) also reads the machines' Service-log rows (S1213: a log's 'next due' -- the
#           scooty's service is one), as the Vehicles page already does: the earliest of those and the R&M repeat jobs, within 30 days,
#           with the machine or job named ('upkeep due 09-Jan · Scooty'; 'upkeep overdue · ...' when past). Same people as before.
# The batch's server is unchanged: the same fields reach POST /rm/batch (r<i>_day as yyyy-mm-dd, r<i>_item the machine's key). Re-bound at load
# (F-2038): S1221_TPL by three counted replacements, and tile_line; if any anchor is not found exactly once the page stays as it was and says so
# in the log. Nothing above this line changes.
K17 = "S1226"
S1226_EDITS = (
    ('var d = cell(el("input")); d.name = "r" + i + "_day"; d.placeholder = "dd-mm"; d.value = p.day || "";',
     'var d = cell(el("input")); d.type = "date"; d.name = "r" + i + "_day"; d.max = S1226_TODAY; '
     'd.value = /^\\d{4}-\\d{2}-\\d{2}$/.test(p.day || "") ? p.day : ""; d.style.minWidth = "8.5em";'),
    ('  var m = cell(el("select")); m.name = "r" + i + "_item"; opt(m, "", "pick…");\n'
     '  Q.groups.forEach(function(g){ var og = el("optgroup"); og.label = g[1]; Q.items.forEach(function(it){ if (it.g === g[0]) { var o = el("option", "", it.name); o.value = it.k; og.appendChild(o); } }); if (og.children.length) m.appendChild(og); });\n'
     '  m.value = p.item || "";\n',
     '  var mtd = el("td"), mn = el("input"), m = el("input"); mn.setAttribute("list", "bitems"); mn.placeholder = "type a few letters…"; mn.autocomplete = "off";\n'
     '  mn.setAttribute("aria-label", "Machine"); mn.style.minWidth = "12em"; m.type = "hidden"; m.name = "r" + i + "_item"; mtd.appendChild(mn); mtd.appendChild(m); tr.appendChild(mtd);\n'
     '  m.value = p.item || ""; var it0 = item(m.value); mn.value = it0 ? S1226_LABEL[it0.k] : "";\n'
     '  function pick(){ var v = mn.value.trim().toLowerCase(), k = S1226_KEY[v] || ""; m.value = k; mn.style.borderColor = (v && !k) ? "#B42318" : ""; mn.style.borderWidth = (v && !k) ? "2px" : ""; sync(); }\n'
     '  mn.addEventListener("input", pick); mn.addEventListener("change", pick);\n'),
    ('var B = $("batch"), TB = $("brows"), N = 0;',
     'var B = $("batch"), TB = $("brows"), N = 0;\n'
     '/* S1226: the machine box\'s suggestions (name, its group beside it) and today, the latest date the picker offers */\n'
     'var S1226_KEY = {}, S1226_LABEL = {}, S1226_TODAY = new Date(Date.now() + 19800000).toISOString().slice(0, 10);\n'
     'if (B) { var S1226_DL = el("datalist"); S1226_DL.id = "bitems"; Q.groups.forEach(function(g){ Q.items.forEach(function(it){ if (it.g !== g[0]) return;\n'
     '  var nm = it.name; if (S1226_KEY[nm.toLowerCase()]) nm = it.name + " (" + g[1] + ")"; S1226_KEY[nm.toLowerCase()] = it.k; S1226_LABEL[it.k] = nm;\n'
     '  var o = el("option"); o.value = nm; o.label = g[1]; S1226_DL.appendChild(o); }); }); B.appendChild(S1226_DL); }'),
)
S1226_PLACED = all(S1221_TPL.count(a) == 1 for a, _b in S1226_EDITS)
if S1226_PLACED:
    for _a, _b in S1226_EDITS:
        S1221_TPL = S1221_TPL.replace(_a, _b)
    S1221_TPL = S1221_TPL.replace("<th style=\"width:18%\">Machine</th>", "<th style=\"width:18%\">Machine (type to find)</th>", 1)
else:
    print("S1226 batch pickers NOT placed: an anchor of S1221's page was not found once", file=sys.stderr)


def _s1226_short(name):
    n = str(name or "").split(" \u2014 ")[0].split(" (")[0].strip()
    return n[:28] or "a machine"


def tile_line(db, owner):
    """S1225's line with the machines' Service-log next-due dates counted too (the earliest of everything, within 30 days)."""
    t = _today()
    rows = jobs(db, owner)
    unpaid = [v for v in rows if not v["paid"]]
    cands = [(u["due"], u["title"]) for u in upkeep(db, owner, rows)[:1]]
    ms = dict(machines(db, owner))
    try:
        aids = [r[0] for r in db.execute("SELECT DISTINCT asset_id FROM service_logs WHERE asset_id IS NOT NULL")]
    except sqlite3.Error:
        aids = []
    for aid in aids:
        if aid not in ms:
            continue
        _s, d = _s1213_log_due(_s1213_logs(db, aid))
        if d:
            cands.append((d, ms[aid]))
    bits = []
    if unpaid:
        bits.append("%d unpaid" % len(unpaid))
    due, what = min(cands) if cands else ("", "")
    if due and due <= (t + datetime.timedelta(days=30)).isoformat():
        if due < t.isoformat():
            bits.append("upkeep overdue \u00b7 " + _s1226_short(what))
        else:
            try:
                bits.append("upkeep due %s \u00b7 %s" % (datetime.date.fromisoformat(due).strftime("%d-%b"), _s1226_short(what)))
            except ValueError:
                bits.append("upkeep due \u00b7 " + _s1226_short(what))
    return {"ok": True, "line": " \u00b7 ".join(bits), "unpaid": len(unpaid), "due": due}
# ==================================================================================================== S1226 end


