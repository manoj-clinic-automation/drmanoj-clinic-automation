#!/usr/bin/env python3
"""make_s1156.py -- S1156_VEHICLE_PAPERS_ONE (the parent, S641, 07-Dec-2026). From the live bytes:
  month_jobs.py 33fa557f  -> blk_mj_s1156.py appended
  month_read.py 6611215f  -> blk_mr_s1156.py appended
  aaj_duties.json 9c9d3a2e -> the one entry darpan.paper_renewal: kind sql -> fetch (/finance/monthjobs/kaagaz/api/open); its sql and
                              allowed_days lines out; every other byte as it was
  NEW veh_papers.py (the kit's to/)
Usage: make_s1156.py <live finance dir> <out dir>. Refuses unless each input is exactly its FROM."""
import hashlib
import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FROM = {"month_jobs.py": "33fa557f", "month_read.py": "6611215f", "aaj_duties.json": "9c9d3a2e"}


def md5(b):
    return hashlib.md5(b).hexdigest()


def duties(b):
    s = b.decode("utf-8")
    i = s.index('"id": "darpan.paper_renewal"')
    j = s.index("\n  }", i)
    ent = s[i:j]
    lines = ent.split("\n")
    out = []
    for ln in lines:
        t = ln.strip()
        if t.startswith('"allowed_days"') or t.startswith('"sql"'):
            continue
        if t == '"kind": "sql",':
            ln = ln.replace('"kind": "sql",', '"kind": "fetch",')
        elif t.startswith('"en": '):
            ln = ln[:len(ln) - len(ln.lstrip())] + '"en": "Vehicle papers to renew: {n} (read from the Renewals list, each row\'s own reminder)",'
        elif t.startswith('"how_hi": '):
            ln = ln[:len(ln) - len(ln.lstrip())] + ('"how_hi": "Kholiye: kis gaadi ka kaun sa kaagaz kab khatm ho raha hai. Naya kaagaz banwa kar Dr Manoj ko '
                                                     'dijiye \u2014 Renewals list par nayi date aane tak yeh line rahegi.",')
        out.append(ln)
    new = "\n".join(out)
    ind = "   "
    new = new.replace('%s"door": "/finance/monthjobs/kaagaz",' % ind,
                      '%s"door": "/finance/monthjobs/kaagaz",\n%s"fetch": {\n%s "url": "/finance/monthjobs/kaagaz/api/open",\n%s "field": "open",\n%s "text_field": "text"\n%s},'
                      % (ind, ind, ind, ind, ind, ind), 1)
    if new.count('"kind": "fetch"') != 1 or '"fetch": {' not in new or '"sql"' in new:
        raise SystemExit("REFUSED: the darpan.paper_renewal entry is not in the expected shape")
    s2 = s[:i] + new + s[j:]
    d = json.loads(s2)
    e = [x for x in d["extra"] if x.get("id") == "darpan.paper_renewal"][0]
    if e.get("kind") != "fetch" or "sql" in e or e["fetch"]["url"] != "/finance/monthjobs/kaagaz/api/open":
        raise SystemExit("REFUSED: the remade entry does not read back")
    old = json.loads(s)
    if [x for x in old["extra"] if x.get("id") != "darpan.paper_renewal"] != [x for x in d["extra"] if x.get("id") != "darpan.paper_renewal"] \
            or {k: v for k, v in old.items() if k != "extra"} != {k: v for k, v in d.items() if k != "extra"}:
        raise SystemExit("REFUSED: another entry would change")
    return s2.encode("utf-8")


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    fin, out = sys.argv[1:]
    b = {}
    for k, f8 in FROM.items():
        b[k] = open(os.path.join(fin, k), "rb").read()
        if md5(b[k])[:8] != f8:
            sys.exit("REFUSED: %s is %s, not FROM %s" % (k, md5(b[k])[:8], f8))
        if b"S1156" in b[k]:
            sys.exit("REFUSED: %s already carries S1156" % k)
    if os.path.exists(os.path.join(fin, "veh_papers.py")):
        sys.exit("REFUSED: veh_papers.py is already there")
    os.makedirs(out, exist_ok=True)
    made = {"month_jobs.py": b["month_jobs.py"].rstrip(b"\n") + b"\n" + open(os.path.join(HERE, "blk_mj_s1156.py"), "rb").read(),
            "month_read.py": b["month_read.py"].rstrip(b"\n") + b"\n" + open(os.path.join(HERE, "blk_mr_s1156.py"), "rb").read(),
            "aaj_duties.json": duties(b["aaj_duties.json"])}
    for k, v in made.items():
        with open(os.path.join(out, k), "wb") as fh:
            fh.write(v)
    shutil.copyfile(os.path.join(HERE, "to", "veh_papers.py"), os.path.join(out, "veh_papers.py"))
    print("made " + " . ".join("%s %s" % (k, md5(open(os.path.join(out, k), "rb").read())[:8]) for k in ("month_jobs.py", "month_read.py", "aaj_duties.json", "veh_papers.py")))


if __name__ == "__main__":
    main()
