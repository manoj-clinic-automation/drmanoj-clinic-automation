#!/usr/bin/env python3
# walk_s1177.py NEWDIR OLDDIR COPYDB [--control] -- kit S1177_SCAN_IS_ARRIVAL. On a fresh copy of COPYDB (its book's newest run 10 minutes
# before now) each folder draws, in its own python: reception's strip (order_flow.rec_body), a late card for EVERY order row of the late
# page's reader (porders_s454._s619_late_card, both languages), and the words of the "Maal aaya?" page, the late page and the order list.
# ORACLE = the live drawing with exactly the decided changes made to it by hand here. Last line "S1177 walk N/M" or
# "CONTROL: R/M went red as they must". Prints no phone number.
import json, os, re, sqlite3, subprocess, sys, tempfile, datetime as dt, shutil
NEW, OLD, DB = sys.argv[1], sys.argv[2], sys.argv[3]
CONTROL = "--control" in sys.argv
TMP = tempfile.mkdtemp(prefix="w1177_")
PROBE = r'''
import json, os, sys, sqlite3, datetime as dt
sys.path.insert(0, os.getcwd())
import order_flow as OF, porders_s454 as S, order_track_page as TP
con = sqlite3.connect(os.environ["FINANCE_DB"])
con.row_factory = sqlite3.Row
c0 = con.total_changes
now = dt.datetime.fromisoformat(os.environ["WALK_NOW"])
G = OF.groups(con, now)
out = dict(strip=OF.rec_body(con, now, G), way=[[int(r["id"]), r.get("vendor") or ""] for r in G["way"] if r.get("id") and not r.get("orderless")])
rows = S._s619_rows(con)
out["cards"] = {"%s:%d" % (en, s["id"]): S._s619_late_card(con, en, s) for s in rows for en in (False, True)}
out["rows"] = {str(s["id"]): [s.get("vendor") or "", bool(s["part"])] for s in rows}
TP._w()
out["words"] = {k: [S.L(False, k), S.L(True, k)] for k in ("nobill", "late_top", "maal_aaya", "baaki_aaya", "maal_top")}
out["words"]["s708_na_s"] = [TP._L(False, "s708_na_s"), TP._L(True, "s708_na_s")]
out["intake"] = {str(i): S.intake(v, back=S.P + "/s454/late") for i, (v, _p) in out["rows"].items()}
out["intake_way"] = {str(i): S.intake(v, back=OF.P) for i, v in out["way"]}
out["kit"] = [getattr(OF, "_rrow_acts_before_s1177", None) is not None, getattr(S, "_s619_late_card_before_s1177", None) is not None]
out["changes"] = con.total_changes - c0
print("JSON" + json.dumps(out, ensure_ascii=False, default=str))
'''
n = [0, 0]; red = []
NOW = dt.datetime.now().replace(microsecond=0)
def fresh():
    p = os.path.join(TMP, "c.db")
    s = sqlite3.connect("file:%s?mode=ro" % DB, uri=True); d = sqlite3.connect(p); s.backup(d); s.close()
    d.execute("UPDATE order_book_run SET at=? WHERE id=(SELECT MAX(id) FROM order_book_run)", ((NOW - dt.timedelta(minutes=10)).strftime("%Y-%m-%dT%H:%M:%S"),))
    # a made-up order on the way (free ids, a dealer name no real order carries), so the strip's 'way' cards are always walked
    oid = (d.execute("SELECT COALESCE(MAX(id),0) FROM purchase_order").fetchone()[0] or 0) + 5000
    lid = (d.execute("SELECT COALESCE(MAX(id),0) FROM purchase_order_line").fetchone()[0] or 0) + 5000
    at = (NOW - dt.timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%S")
    d.execute("INSERT INTO purchase_order (id, created_at, created_by, vendor, status, total_p, supplier_norm, order_via) VALUES (?,?,?,?,?,?,?,?)",
              (oid, at, "walk_s1177", "WALK S1177 DEALER", "sent", 0, "WALK S1177 DEALER", "whatsapp"))
    for k, item in enumerate(("WALK ITEM A", "WALK ITEM B")):
        d.execute("INSERT INTO purchase_order_line (id, order_id, item, packs, pack_size, units, short, missing) VALUES (?,?,?,?,?,?,?,?)", (lid + k, oid, item, 5, 10, 50, 0, 0))
    d.commit(); d.close(); return p
def run(folder):
    env = dict(os.environ, FINANCE_DB=fresh(), PYTHONHASHSEED="0", WALK_NOW=NOW.isoformat())
    r = subprocess.run([sys.executable, "-W", "ignore", "-B", "-c", PROBE], cwd=folder, env=env, capture_output=True, text=True, timeout=900)
    j = [x for x in r.stdout.splitlines() if x.startswith("JSON")]
    if not j:
        raise RuntimeError(re.sub(r"\d{10}", "##########", (r.stderr or r.stdout)[-400:]))
    return json.loads(j[-1][4:])
def chk(name, fn):
    n[1] += 1
    try:
        ok, why = fn()
    except Exception as e:                                    # noqa: BLE001
        ok, why = False, "error %r" % (e,)
    if ok: n[0] += 1
    else: red.append(name)
    print("%s %s%s" % ("ok  " if ok else "FAIL", name, "" if ok else "  -- " + re.sub(r"\d{10}", "##########", str(why))[:400]))
import html
A, B = run(NEW), run(OLD)
P = "/finance/porders"
def strip_oracle(b):
    s = b["strip"]
    for oid, v in b["way"]:
        old = '<a class="lk p" href="%s/s454/maal/%d">Maal aa gaya</a>' % (P, oid)
        new = '<a class="lk p" href="%s">Bill scan kijiye</a> <a class="lk" href="%s/s454/maal/%d">Bill nahi aaya?</a>' % (html.escape(b["intake_way"][str(oid)], quote=True), P, oid)
        s = s.replace(old, new, 1)
    return s.replace(html.escape("Raste mein — maal aaye to 'Maal aa gaya' dabaiye"), "Raste mein", 1)
chk("K0 the made-up order is on the way on the strip (the 'way' cards are walked, not vacuous)", lambda: (any(v == "WALK S1177 DEALER" for _o, v in A["way"]), str(A["way"])[:200]))
chk("K1 reception's strip: no 'Maal aa gaya' tap left; every order on the way offers 'Bill scan kijiye' and 'Bill nahi aaya?' once (%d orders)" % len(A["way"]),
    lambda: ("Maal aa gaya" not in A["strip"] and all(A["strip"].count('/s454/maal/%d">Bill nahi aaya?' % o) == 1 for o, _v in A["way"]) and A["strip"].count("Bill scan kijiye") == len(A["way"]),
             "taps left %d, scans %d of %d" % (A["strip"].count("Maal aa gaya"), A["strip"].count("Bill scan kijiye"), len(A["way"]))))
chk("K2 reception's strip = the live strip with exactly those card buttons and the head line changed -- nothing else differs",
    lambda: (A["strip"] == strip_oracle(B), "differs"))
def k3():
    bad = []
    for k, h in B["cards"].items():
        en, oid = k.split(":")
        en = en == "True"; vendor, part = B["rows"][oid]
        lab = B["words"]["baaki_aaya" if part else "maal_aaya"][1 if en else 0]
        old = '<a class="g" href="%s/s454/maal/%s">%s</a>' % (P, oid, lab)
        new = '<a class="g" href="%s">📷 %s</a>' % (html.escape(B["intake"][oid], quote=True), "Scan the bill" if en else "Bill scan kijiye")
        if A["cards"][k] != h.replace(old, new, 1) or old in A["cards"][k]:
            bad.append(k)
    return (not bad and len(B["cards"]) > 0, "cards differing %s of %d" % (bad[:6], len(B["cards"])))
chk("K3 the late page: every card (both languages) = the live card with its 'Maal aaya' / 'Baaki maal aaya' tap turned into 'Bill scan kijiye'", k3)
chk("K4 the words: 'Bill nahi aaya?', the late page's top line, the order list's late note; 'Maal aaya?' page's head unchanged",
    lambda: (A["words"]["nobill"] == ["Bill nahi aaya?", "No bill came?"] and A["words"]["late_top"][0] == "In order ka maal do din mein nahi aaya. Dealer ko call kijiye."
             and "bill scan kijiye" in A["words"]["s708_na_s"][0] and A["words"]["maal_top"] == B["words"]["maal_top"], json.dumps(A["words"], ensure_ascii=False)[:300]))
def k5():
    bad = []
    for f in ("order_flow.py", "porders_s454.py", "order_track_page.py"):
        a, b = open(os.path.join(NEW, f), "rb").read(), open(os.path.join(OLD, f), "rb").read()
        if not (a.startswith(b) and len(a) > len(b) and b"S1177" in a[len(b):]):
            bad.append(f)
    return (not bad, "not live + one appended block: %s" % bad)
chk("K5 each of the three files is the live file with one block appended -- the arrival screen and every writer untouched", k5)
chk("K6 drawing the pages writes nothing; the kit's wrappers are in place", lambda: (A["changes"] == 0 and A["kit"] == [True, True], "changes=%s kit=%s" % (A["changes"], A["kit"])))
chk("K7 never a ten-digit number added: the strip and the cards carry no number the live ones do not",
    lambda: (set(re.findall(r"\d{10}", A["strip"] + "".join(A["cards"].values()))) <= set(re.findall(r"\d{10}", B["strip"] + "".join(B["cards"].values()))), ""))
shutil.rmtree(TMP, ignore_errors=True)
if CONTROL:
    print("CONTROL: %d/%d went red as they must -- %s" % (len(red), n[1], "; ".join(x.split()[0] for x in red)))
else:
    print("S1177 walk %d/%d" % (n[0], n[1]))
