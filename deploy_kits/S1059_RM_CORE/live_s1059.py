#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""live_s1059.py -- S1059_RM_CORE on the LIVE SHAPE: a copy of the live assets.db (sqlite backup API) in a scratch folder under TMPW,
the real app run twice on it -- the live files, then the kit's -- and compared. COUNTS ONLY are printed (no name, no number, no amount
of a real paper). The live database is opened read-only for the copy and never written; the scratch is removed.

    python3 -B live_s1059.py --live <the app folder> --shared <shared> --files <folder with the kit's files> --db <assets.db>

  1. The month, section by section, for the last 13 months: every section's total and paper count with the live files == with the
     kit's files (before the first entries no paper is on R&M, so nothing may move).
  2. The first entries on the copy: RM-0001 from B-0368 (or the reason it refuses -- printed, not a failure).
  3. After them: every section but R&M unchanged except where B-0368 itself counted; every R&M page, the desk and both month
     pages answer 200 for the owner.
  Last line: "LIVE: ..." (green) or "LIVE RED: ..." (the installer stops).
"""
import json, os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


if "--inner" not in ARGS:
    LIVE, FILES, SHARED, DB = opt("--live"), opt("--files"), opt("--shared"), opt("--db")
    work = tempfile.mkdtemp(prefix="s1059live_", dir=os.environ.get("TMPW") or None)
    try:
        os.chmod(work, 0o700)
        src = sqlite3.connect("file:%s?mode=ro" % DB, uri=True, timeout=30)
        dst = sqlite3.connect(os.path.join(work, "assets.db"))
        src.backup(dst)
        src.close()
        dst.close()

        def lay(name, with_kit):
            app = os.path.join(work, name)
            os.makedirs(app)
            for f in os.listdir(LIVE):
                p = os.path.join(LIVE, f)
                if os.path.isfile(p) and re.fullmatch(r"[A-Za-z0-9_]+\.(py|js|json)", f) and f != "rm.py":
                    shutil.copy(p, os.path.join(app, f))
            if with_kit:
                for f in ("asset_register.py", "sorting_desk.py", "clinic_papers.py", "rm.py"):
                    shutil.copy(os.path.join(FILES, f), os.path.join(app, f))
            return app

        env = dict(os.environ, ASSETS_DB=os.path.join(work, "assets.db"), ASSETS_UPLOADS=os.path.join(work, "uploads"),
                   SHARED_LIB_DIR=SHARED or os.path.join(work, "noshared"), SCANAPP_ANTHROPIC_KEY_FILE=os.path.join(work, "nokey"),
                   SCANAPP_ANTHROPIC_URL="https://made-up.invalid/v1", CLINIC_PORTAL_DIR=os.path.join(work, "noportal"),
                   FINANCE_LOCAL_URL="http://127.0.0.1:9", READER_WATCH_STATE=os.path.join(work, "rw.json"),
                   READER_WATCH_STUB=os.path.join(work, "rw_sent.jsonl"), READER_WATCH_ALL_OFF=os.path.join(work, "_off", "ALL_OFF"))
        for k in ("SARVAM_API_KEY", "ANTHROPIC_API_KEY"):
            env.pop(k, None)
        os.makedirs(os.path.join(work, "uploads"))
        out = {}
        for name, kit in (("from", False), ("to", True)):
            r = subprocess.run([sys.executable, "-B", os.path.abspath(__file__), "--inner", lay(name, kit), name], env=env, cwd=work,
                               capture_output=True, text=True, timeout=900)
            last = (r.stdout.strip().splitlines() or [""])[-1]
            if not last.startswith("{"):
                print("LIVE RED: the %s run did not finish (%s)" % (name, (r.stderr.strip().splitlines() or ["no output"])[-1][:160]))
                sys.exit(1)
            out[name] = json.loads(last)
        a, b = out["from"], out["to"]
        def same_month(k):
            """every live section unchanged; the new R&M section empty before the first entries; no other new section"""
            x, y = a["months"][k], b["before"].get(k, {})
            return (all(y.get(sk) == v for sk, v in x.items()) and y.get("rm", [0, 0]) == [0, 0]
                    and set(y) - set(x) <= {"rm"})
        same = [k for k in a["months"] if same_month(k)]
        moved = [k for k in a["months"] if not same_month(k)]
        after_moved = []
        for k, secs in b["after"].items():
            for sk, v in secs.items():
                if sk != "rm" and v != b["before"].get(k, {}).get(sk) and not (sk in b.get("first_from", []) and k == b.get("first_month")):
                    after_moved.append("%s %s" % (k, sk))
        pages_ok = [p for p, s in b["pages"].items() if s == 200]
        line = "months %d . sections same before %d/%d . %s . sections moved after %d . pages %d/%d 200 . R&M papers %d" % (
            len(a["months"]), len(same), len(a["months"]), b["first"], len(after_moved), len(pages_ok), len(b["pages"]), b["rm_papers"])
        if moved or after_moved or len(pages_ok) != len(b["pages"]):
            print("LIVE RED: " + line + (" -- moved before: %s" % moved[:4] if moved else "") + (" -- moved after: %s" % after_moved[:4] if after_moved else "")
                  + (" -- pages: %s" % {p: s for p, s in b["pages"].items() if s != 200} if len(pages_ok) != len(b["pages"]) else ""))
            sys.exit(1)
        print("LIVE: " + line)
        sys.exit(0)
    finally:
        shutil.rmtree(work, ignore_errors=True)

# ------------------------------------------------------------------------------------------------ inside one run
APPD, NAME = ARGS[ARGS.index("--inner") + 1], ARGS[ARGS.index("--inner") + 2]
_me = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") not in (_me, os.path.abspath("."))]
sys.path.insert(0, APPD)
import datetime                                                      # noqa: E402
import asset_register as ar                                          # noqa: E402
from flask import g, url_for                                         # noqa: E402

sd = sys.modules["sorting_desk"]
db = sqlite3.connect(os.environ["ASSETS_DB"], timeout=30)
db.row_factory = sqlite3.Row
today = datetime.date.today()
yms = []
y, m = today.year, today.month
for _i in range(13):
    yms.append("%04d-%02d" % (y, m))
    y, m = (y, m - 1) if m > 1 else (y - 1, 12)


def months():
    out = {}
    with ar.app.test_request_context("/"):
        g.user = {"role": "owner", "display_name": "S1059 live shape", "username": "s1059", "id": 0}
        for ym in yms:
            secs, _apart, _nwait = sd.month_data(db, ym, True)
            out[ym] = {s["key"]: [round(float(s["total"] or 0), 2), len(s["money_ids"]) + len(s["final_ids"])] for s in secs}
    return out


before = months()
if NAME == "from":
    print(json.dumps({"months": before}))
    sys.exit(0)
rm = sys.modules.get("rm")
b0 = db.execute("SELECT id, " + sys.modules["clinic_papers"].MONTH_OF + " AS mo FROM bills b WHERE upper(stamp_no)='B-0368'").fetchone()
first = rm.first_entries(os.environ["ASSETS_DB"]) if rm is not None else "rm.py not mounted"
first_word = ("first entries made: RM-0001" if first.startswith("first entries made") else
              ("first entries refused (%s)" % re.sub(r"[0-9]", "#", first.split(":", 1)[1].split("--")[0].strip())[:90] if "NOT made" in first else first[:60]))
after = months()
own = db.execute("SELECT * FROM users WHERE role='owner' AND active=1 ORDER BY id LIMIT 1").fetchone()
epoch = (db.execute("SELECT value FROM settings WHERE key='auth_epoch'").fetchone() or [""])[0]
c = ar.app.test_client()
with c.session_transaction() as ss:
    ss["uid"] = own["id"]
    ss["epoch"] = epoch
pages = {}
with ar.app.test_request_context():
    urls = {"rm": url_for("s1059_rm"), "people": url_for("s1059_people"), "view": url_for("s1059_view"), "new": url_for("s1059_job_new"),
            "desk": url_for("s551_desk"), "month": url_for("s551_month") + "?ym=" + yms[0], "month_prev": url_for("s551_month") + "?ym=" + yms[1],
            "papers_month": url_for("d664_month")}
    if first.startswith("first entries made"):
        urls["job1"] = url_for("s1059_job", jid=1)
        urls["person1"] = url_for("s1059_person", pid=db.execute("SELECT MIN(id) FROM rm_person").fetchone()[0])
        urls["desk_paper"] = url_for("s551_api_paper", bid=b0["id"])
for k, u in urls.items():
    pages[k] = c.get(u).status_code
nrm = db.execute("SELECT COUNT(*) FROM rm_job_paper WHERE voided_at=''").fetchone()[0]
print(json.dumps({"before": before, "after": after, "first": first_word, "pages": pages, "rm_papers": nrm,
                  "first_month": (b0["mo"] if b0 else ""), "first_from": ["rm"]}))
