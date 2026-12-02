#!/usr/bin/env python3
# walk_s1076.py · kit S1076_CONSOLE_ORDERS · the console built twice on COPIES of the database by owner_console's own builder
# (--build, as the service's builder runs it): the FROM files and the new ones; the Sanjeevni section compared line by line, the other
# sections must be equal. Usage: walk_s1076.py NEW_FINANCE_DIR COPY_DB --from OLD_FINANCE_DIR [--control]
import json, os, re, shutil, sqlite3, subprocess, sys, tempfile
a = sys.argv[1:]
NEW, DB, OLD = a[0], a[1], a[a.index("--from") + 1]
CONTROL = "--control" in a
res = []


def ck(name, ok, info=""):
    res.append(bool(ok)); print("%s %s %s" % ("ok " if ok else "RED", name, info))


def build(fin, tag, work):
    db = os.path.join(work, tag + ".db")
    s = sqlite3.connect("file:%s?mode=ro" % DB, uri=True); d = sqlite3.connect(db); s.backup(d); d.close(); s.close()
    out = os.path.join(work, tag + ".json")
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    subprocess.run([sys.executable, "-W", "ignore", "-B", os.path.join(fin, "owner_console.py"), "--build", "--db", db, "--out", out],
                   cwd=fin, env=env, capture_output=True, text=True, timeout=400)
    j = json.load(open(out))
    return j.get("sections") or j.get("snapshot", {}).get("sections")


work = tempfile.mkdtemp(prefix="s1076walk_")
try:
    So, Sn = build(OLD, "old", work), build(NEW, "new", work)
except Exception as e:                                            # noqa: BLE001
    print("RED setup %r" % (e,)); print("S1076 walk 0/10"); sys.exit(1)
o, n = So["sanj"], Sn["sanj"]
ot = [str(l.get("text") or "") for l in o["lines"]]; nt = [str(l.get("text") or "") for l in n["lines"]]
ck("W01 the old orders reader is gone, the one from groups() stands", not any(t.startswith("Orders: ") for t in nt) and any(t.startswith("Purchase orders: ") for t in nt))
ck("W02 the retired 'Orthotic shortages' line is gone (as on the Hub)", not any(t.startswith("Orthotic shortages:") for t in nt))
ck("W03 Darpan's out-of-stock taps are counted in the one purchase line (as on the Hub)", not any(t.startswith("Darpan says ") and "out of stock" in t for t in nt))
w = [t for t in nt if "voucher proof has waited" in t]
ck("W04 the count's wait reads in days", (not w) or all(re.search(r"has waited \d+ days", t) for t in w), (w[0][:70] if w else "no such line on the copy"))
ph = [l for l in n["lines"] if str(l.get("text") or "").startswith("Purchase orders · ")]
ck("W05 the phone line: no orthotic count; its figure = the messages waiting", ph and "orthotic" not in ph[0]["text"] and
   str(ph[0].get("fig")) == str(sum(int(x) for x in re.findall(r"(\d+) (?:order|payment) messages?", ph[0]["text"]))))
rv = [l for l in n["lines"] if str(l.get("text") or "").startswith("Review queue · ")]
ck("W06 the review line: one number (its exceptions), no days-awaiting tail", rv and "awaiting approval" not in rv[0]["text"] and
   str(rv[0].get("fig")) == (re.search(r"(\d+) exceptions? open", rv[0]["text"]) or re.search("(0)", "0")).group(1))
m = re.match(r"(\d+) open", str(n.get("chip") or ""))
ck("W07 the section's word counts what its chip counts", m and str(n.get("word") or "").startswith("%s to act on" % m.group(1)), "%s | %s" % (n.get("chip"), n.get("word")))
gone = {t for t in ot if t.startswith(("Orders: ", "Orthotic shortages:", "Darpan says ", "Purchase orders · ", "Review queue · ")) or "voucher proof has waited" in t}
keep_o = [t for t in ot if t not in gone]
keep_n = [t for t in nt if not (t.startswith(("Purchase orders: ", "Purchase orders · ", "Review queue · ")) or "voucher proof has waited" in t)]
ck("W08 every other Sanjeevni line unchanged, in its place", keep_o == keep_n, "%d = %d" % (len(keep_o), len(keep_n)))
def mask(x):
    return re.sub(r"\d", "#", json.dumps(x, sort_keys=True, ensure_ascii=False))
others = [k for k in So if k not in ("sanj", "needs")]
diff = [k for k in others if mask(So[k]) != mask(Sn.get(k))]          # digits masked: a clock or an age may tick between the two builds
ck("W09 the other sections are the same", not diff, ",".join(diff))
on = [str(l.get("text") or "") for l in So["needs"]["lines"]]; nn = [str(l.get("text") or "") for l in Sn["needs"]["lines"]]
kn_o = [t for t in on if t not in gone]; kn_n = [t for t in nn if not (t.startswith("Purchase orders: ") or "voucher proof has waited" in t)]
fl = [l for l in Sn["needs"]["lines"] + n["lines"] if str(l.get("text") or "").startswith("Purchase orders: ")]
ck("W10 Needs you: the same lines go and come as in the section; the flow line opens his grouped page", kn_o == kn_n and fl and all(l.get("href") == "/finance/porders/flow" for l in fl), "%d = %d" % (len(kn_o), len(kn_n)))
shutil.rmtree(work, ignore_errors=True)
g = sum(res)
if CONTROL:
    print("CONTROL: %d of %d went red as they must" % (len(res) - g, len(res)) if len(res) - g >= 5 else "CONTROL: only %d of %d red" % (len(res) - g, len(res)))
else:
    print("S1076 walk %d/%d" % (g, len(res)))
