#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""fold_look.py <old folder> <new folder> <the live finance folder> <the live lab folder> <scratch folder>
S1503 (NK Pathology, session 744, 20-Dec-2026): THE CLEAN-UP'S PROOF. A fold must change nothing a page shows. Two copies of the
live lab.db (and of the DTH laptop's) are made in the scratch folder; the OLD files are mounted on one, the NEW on the other, each
in its own process, the whole lab door as finance_app mounts it. Then every lab address (fold_pages.txt beside this file, and the
links those pages hold, up to HARVEST of them) is opened as each login, old then new. Equal bytes: good. Unequal: both are
opened twice more -- a page that shows the minute or a short-lived cache may have turned -- and one of the new openings must
equal one of the old. Also equal: which
function every route and every lab module's name holds after the mount (the Step 0 table), but for the names FOLD_GONE lists
(the layers' saved copies, which a fold removes) and FOLD_RENAMED (a saved copy a fold names as itself); FOLD_CAME (S1510) a pattern of
the names and doors a kit adds on purpose. The live databases are only read (mode=ro); no phone rings. Prints counts,
logins and addresses with their digits masked -- never a page's words. Last line: FOLD ok; ... | FOLD BAD ..."""
import hashlib
import json
import os
import re
import sqlite3
import subprocess
import sys
import time
import types

HERE = os.path.dirname(os.path.abspath(__file__))
LOGINS = ("manoj", "bhawna", "sukhveer", "shivani", "ranjit", "vikky", "")
HARVEST = int(os.environ.get("FOLD_HARVEST", "150"))
MASKS = [re.compile(x) for x in os.environ.get("FOLD_MASKS", "").split("\n") if x]


def serve(folder, copy, fin, lab, tag=""):
    """One side: the lab door mounted from <folder> on the copy in <copy>; answers one JSON line per asked page."""
    proto = os.fdopen(os.dup(1), "w", encoding="utf-8")
    os.dup2(2, 1)                                                          # a module that prints at import speaks to the log, not to us
    fdb = os.environ.get("FIN_DB", os.path.join(fin, "finance.db"))
    os.environ.update(LAB_HOME=copy, LAB_DB=os.path.join(copy, "lab.db"), LAB_DTH_DB=os.path.join(copy, "dth", "lab.db"), FIN_DB=fdb,
                      LAB_BEAT=os.path.join(copy, "lab_heartbeat.json"), LAB_BEAT_DTH=os.path.join(copy, "lab_heartbeat_dth.json"),
                      LAB_MASTERS_SRC=os.environ.get("LAB_MASTERS_SRC", os.path.join(lab, "masters", "masters_sources.json")),
                      LAB_PUSH_STUB=os.path.join(copy, "pushes.jsonl"), LAB_DELTA_SPAWN="0")
    os.environ.setdefault("HOME_FRAME", "/root/portal/home_frame.py")
    sys.path.insert(0, fin)
    sys.path.insert(0, folder)
    f = sqlite3.connect("file:%s?mode=ro" % fdb, uri=True, timeout=10, check_same_thread=False)
    WHO = {"user": ""}
    fa = type(sys)("finance_app")
    fa.current_user = lambda: {"user": WHO["user"]} if WHO["user"] else {}
    sys.modules["finance_app"] = fa
    from flask import Flask
    import lab_door
    app = Flask("fold_look")
    lab_door.init(app, lambda: f)
    import bhawna_home as BH
    BH.init(app, lambda: f, None, lambda: {"user": WHO["user"]} if WHO["user"] else {})
    cl = app.test_client()
    ctl = os.environ.get("FOLD_CONTROL") == "1" and tag == "new"           # the tool's own control: the new side made different on purpose
    if ctl:
        lab_door._ctl_s1503 = lambda: None

    def ident(fn):
        seen, out = set(), []
        while isinstance(fn, types.FunctionType) and id(fn) not in seen and len(out) < 8:
            seen.add(id(fn))
            out.append("%s.%s%s" % (getattr(fn, "__module__", "?"), getattr(fn, "__qualname__", type(fn).__name__),
                                    "".join(sorted("+" + k for k in vars(fn) if k.startswith("_s1"))) if hasattr(fn, "__dict__") else ""))
            nxt = None
            for cell in (getattr(fn, "__closure__", None) or ()):
                try:
                    v = cell.cell_contents
                except ValueError:
                    continue
                if isinstance(v, types.FunctionType) and (v.__module__ or "").startswith(("lab_", "bhawna_home")):
                    nxt = v
                    break
            fn = nxt
        return " < ".join(out)

    table = {}
    for ep, fn in app.view_functions.items():
        table["route " + ep] = ident(fn)
    for rule in app.url_map.iter_rules():
        table["rule %s %s" % (rule.rule, ",".join(sorted(rule.methods - {"HEAD", "OPTIONS"})))] = rule.endpoint
    for mn, mod in sorted(sys.modules.items()):
        if not mn.startswith("lab_") or mod is None or not getattr(mod, "__file__", "") or not os.path.abspath(mod.__file__).startswith(folder):
            continue
        for k, v in vars(mod).items():
            if isinstance(v, types.FunctionType) and not k.startswith("__"):
                table["name %s.%s" % (mn, k)] = ident(v)
            elif isinstance(v, (int, float, str, tuple)) and k.isupper() and len(repr(v)) < 4000:
                table["value %s.%s" % (mn, k)] = repr(v).replace(copy, "<copy>").replace(folder, "<folder>")
    proto.write(json.dumps({"table": table, "failed": [k for k in vars(lab_door) if k.endswith("_FAILED") and vars(lab_door)[k]]}) + "\n")
    proto.flush()
    for line in sys.stdin:
        q = json.loads(line)
        WHO["user"] = q["u"]
        t = time.time()
        try:
            r = cl.get(q["p"])
            body, st, mt = r.get_data(), r.status_code, r.mimetype or ""
        except Exception as ex:                                            # noqa: BLE001
            body, st, mt = repr(ex).encode()[:200], 599, "text/plain"
        t = time.time() - t
        if ctl and q["p"] == "/finance/lab/pending":
            body = body + b" "
        text = mt.startswith(("text/", "application/json", "application/javascript"))
        b = body.decode("utf-8", "replace") if text else ""
        for m in MASKS:
            b = m.sub("~", b)
        key = hashlib.md5(b.encode("utf-8")).hexdigest() if text else "%s %d" % (mt, len(body))
        links = sorted(set(re.findall(r"""(?:href=|location\.href=|href:)\s*['"](/finance/(?:lab|mine)[^'"<>\s]*)['"]""", b))) if q.get("links") else []
        if os.environ.get("FOLD_DUMP") and text:                           # a debugging aid on a made-up root only: never on the box
            with open(os.path.join(copy, "dump_%s.txt" % hashlib.md5((q["u"] + q["p"]).encode()).hexdigest()[:10]), "w") as fh:
                fh.write(b)
        proto.write(json.dumps({"s": st, "k": key, "l": links, "t": round(t, 3), "tb": "Traceback" in b}) + "\n")
        proto.flush()


class Side:
    def __init__(self, tag, folder, fin, lab, tmp):
        copy = os.path.join(tmp, tag)
        os.makedirs(os.path.join(copy, "dth"), exist_ok=True)
        os.chmod(copy, 0o700)
        for p in ("lab.db", "dth/lab.db"):
            if os.path.isfile(os.path.join(lab, p)):
                a = sqlite3.connect("file:%s?mode=ro" % os.path.join(lab, p), uri=True, timeout=30)
                b = sqlite3.connect(os.path.join(copy, p))
                a.backup(b)
                a.close()
                b.close()
        for p in ("lab_heartbeat.json", "lab_heartbeat_dth.json"):
            if os.path.isfile(os.path.join(lab, p)):
                with open(os.path.join(lab, p), "rb") as s_, open(os.path.join(copy, p), "wb") as d_:
                    d_.write(s_.read())
        self.p = subprocess.Popen([sys.executable, "-W", "ignore", "-B", os.path.abspath(__file__), "--serve", folder, copy, fin, lab, tag],
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=open(os.path.join(tmp, tag + ".log"), "w"),
                                  text=True, cwd=tmp, env=dict(os.environ, PYTHONHASHSEED="1503", PYTHONPYCACHEPREFIX=os.path.join(tmp, "pyc_" + tag)))      # ids built from hash() alike on both sides
        first = self.p.stdout.readline()
        if not first:
            raise RuntimeError("the %s side did not start (its log: %s)" % (tag, open(os.path.join(tmp, tag + ".log")).read()[-300:]))
        self.head = json.loads(first)

    def ask(self, u, p, links=False):
        self.p.stdin.write(json.dumps({"u": u, "p": p, "links": links}) + "\n")
        self.p.stdin.flush()
        return json.loads(self.p.stdout.readline())

    def close(self):
        try:
            self.p.stdin.close()
            self.p.wait(timeout=20)
        except Exception:                                                  # noqa: BLE001
            self.p.kill()


def masked(p):
    return re.sub(r"\d{3,}", "#", p)


def main():
    if sys.argv[1:2] == ["--serve"]:
        return serve(*[os.path.abspath(x) for x in sys.argv[2:6]], tag=sys.argv[6])
    OLD, NEW, FIN, LAB, TMP = (os.path.abspath(x) for x in sys.argv[1:6])
    gone = set(x for x in os.environ.get("FOLD_GONE", "").split(",") if x)
    os.makedirs(TMP, exist_ok=True)
    T0 = time.time()
    o, n = Side("old", OLD, FIN, LAB, TMP), Side("new", NEW, FIN, LAB, TMP)
    bad = []
    if o.head["failed"] or n.head["failed"]:
        bad.append("not mounted: old %s new %s" % (o.head["failed"], n.head["failed"]))
    ot, nt = o.head["table"], n.head["table"]
    came = re.compile(os.environ.get("FOLD_CAME") or r"^$")               # S1510: names and doors a kit adds on purpose; S1517: or a value it changes on purpose
    went = sorted(k for k in ot if k not in nt and not came.search(k))
    new_ = sorted(k for k in nt if k not in ot and not came.search(k))
    want_gone = sorted("name " + g for g in gone)
    if went != want_gone or new_:
        bad.append("the names: went %s (to go: %s), came %s" % (went[:8], want_gone, new_[:8]))
    renamed = set("name " + x for x in os.environ.get("FOLD_RENAMED", "").split(",") if x)      # a saved copy given its own name
    diff_ = sorted(k for k in ot if k in nt and ot[k] != nt[k] and k not in renamed and not came.search(k))
    if diff_:
        bad.append("the Step 0 table differs on %d: %s" % (len(diff_), ", ".join(diff_[:6])))
    pages = [x.strip() for x in open(os.path.join(HERE, "fold_pages.txt"), encoding="utf-8") if x.strip() and not x.startswith("#")]
    pages = pages[:int(os.environ.get("FOLD_PAGES_MAX", "100000"))]
    asked, once, twice, harvest, slow = 0, 0, 0, [], []
    reds = []

    def pair(u, p, links=False):
        nonlocal asked, once, twice
        a, b = o.ask(u, p, links), n.ask(u, p)
        asked += 1
        slow.append((max(a["t"], b["t"]), masked(p)))
        if a["tb"] or b["tb"] or a["s"] >= 500:
            if (a["s"], a["tb"]) != (b["s"], b["tb"]):
                reds.append("%s as %s: old %s new %s%s" % (masked(p), u or "nobody", a["s"], b["s"], " (Traceback)" if b["tb"] else ""))
                return a
        if (a["s"], a["k"]) == (b["s"], b["k"]):
            once += 1
            return a
        olds, news = {(a["s"], a["k"])}, {(b["s"], b["k"])}
        for _r in range(2):                                                # a page that shows the clock or a short-lived cache may turn
            time.sleep(0.5)                                                # between two openings; a fold's difference shows every time
            c, d = o.ask(u, p), n.ask(u, p)
            olds.add((c["s"], c["k"]))
            news.add((d["s"], d["k"]))
            if olds & news:
                twice += 1
                return a
        reds.append("%s as %s: old %s new %s, the bytes differ" % (masked(p), u or "nobody", a["s"], b["s"]))
        return a

    for p in pages:
        for u in LOGINS:
            a = pair(u, p, links=u in ("manoj", "bhawna", "shivani"))
            for l in a["l"]:
                l = l.split("#")[0]
                if l not in pages and l not in harvest and len(harvest) < HARVEST:
                    harvest.append(l)
    for p in harvest:
        for u in ("manoj", "bhawna"):
            pair(u, p)
    o.close()
    n.close()
    slow.sort(reverse=True)
    if reds:
        bad.append("%d pages differ: %s" % (len(reds), " | ".join(reds[:8])))
    said = "%d addresses and %d links found on them, %d openings as %d logins: equal at once %d, equal on a second look %d; the Step 0 table %d entries%s; %d names gone as planned; the slowest %s %.1f s; %.0f s in all" % (
        len(pages), len(harvest), asked, len(LOGINS), once, twice, len(ot), "" if not diff_ else " (%d differ)" % len(diff_), len(gone), slow[0][1] if slow else "-", slow[0][0] if slow else 0, time.time() - T0)
    print(("FOLD ok; " if not bad else "FOLD BAD " + " || ".join(bad)[:1500] + "; ") + said)


if __name__ == "__main__":
    main()
