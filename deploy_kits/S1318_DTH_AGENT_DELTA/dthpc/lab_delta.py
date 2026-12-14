#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_delta.py -- S1313_LAB_AGENT_DELTA (NK Pathology, session 701, 14-Dec-2026). Runs ON THE LAB PC (and, the same
file, on the DTH laptop), started by lab_agent.py S655.5 at low priority, never by hand.

His word 06:45-06:52 14-Dec: a Labmate entry on the pages within a minute or two. The full copy of Lab.mdb (80 MB,
~12 MB zipped, 40-66 s for the server to read) cannot go that often, so between full copies this builds a SMALL UPDATE
from the agent's own copy of Lab.mdb (Labmate itself is never opened for writing and never stopped):
  patient       the bills dated within --days, and any older bill printed / reprinted / reported within --days
  receipt       the receipts of those bills
  resultvalue1  the booked tests of those bills (the codes the pages show) -- left out with --no-tests
  lab_moniter   the log lines after --after-log-id (the first time: the lines dated within --days)
Measured on the lab PC 14-Dec 07:00 (job j_parse_S701): copy 0.7 s, open 3.3 s, patient 11.2 s, receipt 0.2 s,
lab_moniter 5.8 s, resultvalue1 52.3 s -- ~75 s at low priority, so a bill reaches the pages ~2 minutes after its
entry, with its tests (the tests are what the sample pages work from; a bill without them would be half there).
Writes <out>.zip holding DELTA.json {"format": 1, "source", "asof", "agent", "max_log_id", "tables": {table: {column:
[values]}}} and <out>.json (the zip's sha256, bytes, rows, max_log_id, seconds) -- or <out>.err with the reason.
Columns whose values are bytes (pictures) are left out. The rows are patient data: they go only to the clinic's own
server, by the agent's signed road; this file prints counts only.
  python lab_delta.py --src E:\\Labmate982\\Lab.mdb --out <folder>\\labpc_YYYYMMDD_HHMM --libs <access_libs.zip>
                      --source labpc --days 2 --after-log-id 0 --agent S655.5
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import shutil
import sys
import time
import zipfile

VERSION = "S1313"
DATE_COLS = ("date",)
TOUCH_COLS = ("reportprintdatetime", "reportreprintdatetime", "reportingdatetime")


def _copy(src, dst, tries=4):
    last = None
    for i in range(tries):
        try:
            size, mt = os.path.getsize(src), os.path.getmtime(src)
            with open(src, "rb") as a, open(dst, "wb") as b:
                shutil.copyfileobj(a, b, 1 << 20)
            if os.path.getsize(dst) == size and os.path.getsize(src) == size and os.path.getmtime(src) == mt:
                return
            last = "the file changed while it was being copied"
        except OSError as ex:
            last = "%s: %s" % (ex.__class__.__name__, ex)
        time.sleep(1 + 2 * i)
    raise OSError(last or "copy failed")


def _day(v):
    s = ("%s" % (v,)).strip() if v is not None else ""
    return s[:10] if len(s) >= 10 and s[4:5] == "-" and s[7:8] == "-" else ""


def _val(v):
    if v is None or isinstance(v, (bool, int, float, str)):
        return v
    if isinstance(v, (bytes, bytearray, memoryview)):
        return None
    return "%s" % (v,)


def _table(db, real, name):
    t = db.parse_table(real[name])
    return dict((k.lower(), list(v)) for k, v in t.items())


def _rows(t, keep, drop_bytes=True):
    out = {}
    for k, vals in t.items():
        if drop_bytes and any(isinstance(vals[i], (bytes, bytearray, memoryview)) for i in keep if i < len(vals)):
            continue
        out[k] = [_val(vals[i]) if i < len(vals) else None for i in keep]
    return out


def build(src, out, libs, source, days, after_log_id, agent, today=None, tests=True):
    t0 = time.time()
    if libs:
        sys.path.insert(0, libs)
    from access_parser import AccessParser
    from access_parser import access_parser as AP
    if not getattr(AP.AccessTable, "_s1313_wrapped", False):
        orig = AP.AccessTable._parse_memo

        def safe(self, *a, **k):
            try:
                return orig(self, *a, **k)
            except Exception:                                          # noqa: BLE001
                return ""
        AP.AccessTable._parse_memo = safe
        AP.AccessTable._s1313_wrapped = True
    work = out + ".work"
    os.makedirs(work, exist_ok=True)
    cp = os.path.join(work, "c.mdb")
    taken = dt.datetime.now()
    try:
        _copy(src, cp)
        db = AccessParser(cp)
        real = dict((k.lower(), k) for k in db.catalog)
        if "patient" not in real:
            raise ValueError("no patient table")
        d0 = ((today or dt.date.today()) - dt.timedelta(days=max(1, days) - 1)).isoformat()
        pt = _table(db, real, "patient")
        n = max((len(v) for v in pt.values()), default=0)
        keep = []
        for i in range(n):
            dd = [_day(pt[c][i]) for c in DATE_COLS + TOUCH_COLS if c in pt and i < len(pt[c])]
            if any(x and x >= d0 for x in dd):
                keep.append(i)
        tables = {"patient": _rows(pt, keep)}
        refs = set(("%s" % pt["refno"][i]).strip() for i in keep if "refno" in pt and pt["refno"][i] is not None)
        if "receipt" in real:
            rc = _table(db, real, "receipt")
            m = max((len(v) for v in rc.values()), default=0)
            rk = [i for i in range(m) if "refno" in rc and ("%s" % (rc["refno"][i],)).strip() in refs]
            tables["receipt"] = _rows(rc, rk)
        if tests and "resultvalue1" in real:
            rv = _table(db, real, "resultvalue1")
            m = max((len(v) for v in rv.values()), default=0)
            vk = [i for i in range(m) if "refno" in rv and ("%s" % (rv["refno"][i],)).strip() in refs]
            tables["resultvalue1"] = _rows(rv, vk)
        max_log = after_log_id
        if "lab_moniter" in real:
            lm = _table(db, real, "lab_moniter")
            m = max((len(v) for v in lm.values()), default=0)
            lk = []
            for i in range(m):
                try:
                    aid = int(float(lm["id"][i]))
                except (KeyError, TypeError, ValueError):
                    continue
                if (after_log_id and aid > after_log_id) or (not after_log_id and _day(lm.get("m_date", [None] * m)[i]) >= d0):
                    lk.append(i)
                    max_log = max(max_log, aid)
            tables["lab_moniter"] = _rows(lm, lk)
        doc = {"format": 1, "source": source, "asof": taken.strftime("%Y-%m-%d %H:%M:%S"), "agent": agent,
               "builder": VERSION, "max_log_id": max_log, "days": days, "tables": tables}
        zp = out + ".zip"
        tmp = zp + ".tmp"
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("DELTA.json", json.dumps(doc, ensure_ascii=False, separators=(",", ":")))
        os.replace(tmp, zp)
        h = hashlib.sha256(open(zp, "rb").read()).hexdigest()
        meta = {"zip": zp, "sha256": h, "bytes": os.path.getsize(zp), "bills": len(keep),
                "receipts": len(tables.get("receipt", {}).get("refno", [])),
                "tests": len(tables.get("resultvalue1", {}).get("refno", [])),
                "log_lines": len(tables.get("lab_moniter", {}).get("id", [])), "max_log_id": max_log,
                "asof": doc["asof"], "seconds": round(time.time() - t0, 1)}
        with open(out + ".json", "w", encoding="utf-8") as fh:
            json.dump(meta, fh)
        return meta
    finally:
        shutil.rmtree(work, ignore_errors=True)


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--libs", default="")
    ap.add_argument("--source", default="labpc")
    ap.add_argument("--days", type=int, default=2)
    ap.add_argument("--after-log-id", type=int, default=0)
    ap.add_argument("--agent", default="")
    ap.add_argument("--no-tests", action="store_true")
    a = ap.parse_args(argv)
    for x in (".zip", ".json", ".err"):
        try:
            os.remove(a.out + x)
        except OSError:
            pass
    try:
        m = build(a.src, a.out, a.libs, a.source, a.days, a.after_log_id, a.agent, tests=not a.no_tests)
        print("DELTA %d bills . %d receipts . %d tests . %d log lines . %d bytes . %.1f s" % (
            m["bills"], m["receipts"], m["tests"], m["log_lines"], m["bytes"], m["seconds"]))
        return 0
    except Exception as ex:                                            # noqa: BLE001
        with open(a.out + ".err", "w", encoding="utf-8") as fh:
            fh.write(("%s: %s" % (ex.__class__.__name__, ex))[:300])
        print("DELTA FAILED %s" % ex.__class__.__name__)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
