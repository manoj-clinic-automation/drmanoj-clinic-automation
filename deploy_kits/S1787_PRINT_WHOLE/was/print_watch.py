#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""print_watch.py -- the printer watch (Sanjeevni session 830, 31-Dec-2026; D1786).  Runs ON THE MEDICAL PC as a process of its own, started by
marg_watch and gone with it.  If it fails, neither printing nor capture notices.

The owner's word 18:17: the bills are printed from Marg on the connected printer; he wants the live sale, and a watch on the bills.  This is the
first half: what a printed bill looks like to this PC.  Three times a second it asks Windows which print jobs stand in the printers' queues; of each new
job it writes one line (time, printer, document, pages, size) and, where Windows lets it, keeps a copy of what was sent to the printer.

S1776 (the first evening's seven bills): Windows does not let this account read what goes to the printer, but Marg lays the bill it is about to print in a
small table of its own (C:\Users\Public\MARG\<n>\tsc_*.tmp and its neighbours) a moment before.  Those tables are copied at the print.

* It only READS.  It never holds, delays, cancels or changes a print.  A copy that cannot be read is said in the line and left.
* Everything stays in D:\SendToClinic\_prints\ (its own files, the newest KEEP of them).  Nothing is sent to the server by this file.
* Off: D:\SendToClinic\_off\PRINT_WATCH_OFF.txt (read all the time; no restart).
"""
import ctypes
import glob
import json
import os
import sys
import threading
import time

VERSION = "S1776"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "_prints")
OFF = os.path.join(HERE, "_off", "PRINT_WATCH_OFF.txt")
EVERY = 0.3
RELIST = 120                          # s: the list of printers is read again
MAX_BYTES = 12 * 1024 * 1024
KEEP = 6000
ROOTS = (r"D:\MARGERP\users", r"C:\Users\Public\MARG")
SKIP = ("onenote", "fax", "redirected")
SPOOLING = 0x8
TABLES = (r"C:\Users\Public\MARG\*\ts*.tmp", r"C:\Users\Public\MARG\*\tb*.tmp")
TABLE_MAX = 3 * 1024 * 1024
FRESH = 25                            # s: a table written this shortly before the print is this print's


def now():
    t = time.time()
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(t)) + ".%d" % int(t * 10 % 10)


# ------------------------------------------------------------------ Windows
class Win(object):
    """The five questions asked of Windows' print system, and nothing that could change a job."""
    def __init__(self):
        from ctypes import wintypes as w
        self.w = w
        P, D = ctypes.POINTER, w.DWORD
        s = self.s = ctypes.WinDLL("winspool.drv", use_last_error=True)

        class DEFAULTS(ctypes.Structure):
            _fields_ = [("pDatatype", w.LPWSTR), ("pDevMode", ctypes.c_void_p), ("DesiredAccess", D)]

        class INFO4(ctypes.Structure):
            _fields_ = [("name", w.LPWSTR), ("server", w.LPWSTR), ("attr", D)]

        class SYSTEMTIME(ctypes.Structure):
            _fields_ = [(n, w.WORD) for n in ("y", "m", "dw", "d", "hh", "mm", "ss", "ms")]

        class JOB2(ctypes.Structure):
            _fields_ = [("id", D)] + [(n, w.LPWSTR) for n in ("printer", "machine", "user", "doc", "notify", "datatype", "proc", "params", "driver")] + \
                       [("devmode", ctypes.c_void_p), ("status_text", w.LPWSTR), ("sd", ctypes.c_void_p)] + \
                       [(n, D) for n in ("status", "priority", "position", "start", "until", "pages", "size")] + \
                       [("submitted", SYSTEMTIME), ("time", D), ("printed", D)]
        self.DEFAULTS, self.INFO4, self.JOB2 = DEFAULTS, INFO4, JOB2
        s.EnumPrintersW.argtypes = [D, w.LPWSTR, D, ctypes.c_void_p, D, P(D), P(D)]
        s.OpenPrinterW.argtypes = [w.LPWSTR, P(w.HANDLE), ctypes.c_void_p]
        s.ClosePrinter.argtypes = [w.HANDLE]
        s.EnumJobsW.argtypes = [w.HANDLE, D, D, D, ctypes.c_void_p, D, P(D), P(D)]
        s.ReadPrinter.argtypes = [w.HANDLE, ctypes.c_void_p, D, P(D)]
        for f in (s.EnumPrintersW, s.OpenPrinterW, s.ClosePrinter, s.EnumJobsW, s.ReadPrinter):
            f.restype = w.BOOL

    def printers(self):
        D, n, c = self.w.DWORD, self.w.DWORD(0), self.w.DWORD(0)
        self.s.EnumPrintersW(6, None, 4, None, 0, ctypes.byref(n), ctypes.byref(c))
        if not n.value:
            return []
        b = ctypes.create_string_buffer(n.value)
        if not self.s.EnumPrintersW(6, None, 4, b, n.value, ctypes.byref(n), ctypes.byref(c)):
            return []
        a = ctypes.cast(b, ctypes.POINTER(self.INFO4))
        return [str(a[i].name) for i in range(c.value) if a[i].name]

    def open(self, name, read_job=False):
        h = self.w.HANDLE()
        d = self.DEFAULTS(None, None, 0x20)                     # JOB_READ
        ok = self.s.OpenPrinterW(name, ctypes.byref(h), ctypes.byref(d) if read_job else None)
        if not ok:
            raise OSError("open: error %d" % ctypes.get_last_error())
        return h

    def close(self, h):
        self.s.ClosePrinter(h)

    def jobs(self, h):
        n, c = self.w.DWORD(0), self.w.DWORD(0)
        self.s.EnumJobsW(h, 0, 32, 2, None, 0, ctypes.byref(n), ctypes.byref(c))
        if not n.value:
            return []
        size = n.value + 4096
        b = ctypes.create_string_buffer(size)
        if not self.s.EnumJobsW(h, 0, 32, 2, b, size, ctypes.byref(n), ctypes.byref(c)):
            return []
        a = ctypes.cast(b, ctypes.POINTER(self.JOB2))
        return [dict(id=int(a[i].id), doc=str(a[i].doc or ""), user=str(a[i].user or ""), datatype=str(a[i].datatype or ""), driver=str(a[i].driver or ""),
                     status=int(a[i].status), pages=int(a[i].pages), size=int(a[i].size)) for i in range(c.value)]

    def data(self, printer, job):
        """What was sent to the printer for this job (JOB_READ: reading only)."""
        h = self.open("%s,Job %d" % (printer, job), read_job=True)
        out, got = [], 0
        try:
            b = ctypes.create_string_buffer(65536)
            n = self.w.DWORD(0)
            while got < MAX_BYTES:
                if not self.s.ReadPrinter(h, b, 65536, ctypes.byref(n)):
                    if not out:
                        raise OSError("read: error %d" % ctypes.get_last_error())
                    break
                if not n.value:
                    break
                out.append(b.raw[:n.value])
                got += n.value
        finally:
            self.close(h)
        return b"".join(out)


# ------------------------------------------------------------------ the watch
def beside(since, roots=ROOTS, budget=1.5):
    """Names of the files Marg wrote around the print: does it leave the bill somewhere itself?"""
    out, t0 = [], time.time()
    for r in roots:
        for d, _s, fs in os.walk(r):
            if time.time() - t0 > budget:
                return out
            for f in fs:
                p = os.path.join(d, f)
                try:
                    st = os.stat(p)
                except OSError:
                    continue
                if st.st_mtime >= since:
                    out.append("%s  %d" % (p, st.st_size))
                    if len(out) >= 40:
                        return out
    return out


class Watch(object):
    def __init__(self, win, out=OUT, roots=ROOTS, tables=TABLES):
        self.win, self.out, self.roots, self.tables = win, out, roots, tables
        self.h, self.seen, self.listed = {}, {}, 0.0
        os.makedirs(out, exist_ok=True)

    def write(self, name, row):
        with open(os.path.join(self.out, name), "a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")

    def relist(self):
        self.listed = time.time()
        names = [p for p in self.win.printers() if not any(s in p.lower() for s in SKIP)]
        for p in list(self.h):
            if p not in names:
                self.win.close(self.h.pop(p))
        for p in names:
            if p not in self.h:
                try:
                    self.h[p] = self.win.open(p)
                except OSError as e:
                    self.write("notes.jsonl", dict(at=now(), printer=p, note=str(e)))
        with open(os.path.join(self.out, "alive.txt"), "w", encoding="utf-8") as fh:
            fh.write("print watch %s  %s\n%s\n" % (VERSION, now(), "\n".join(sorted(self.h))))

    def step(self):
        """One look at the queues."""
        if time.time() - self.listed > RELIST:
            self.relist()
        for p, h in list(self.h.items()):
            live = set()
            for j in self.win.jobs(h):
                k = (p, j["id"])
                live.add(k)
                s = self.seen.get(k)
                if s is None:
                    s = self.seen[k] = dict(at=now(), t=time.time(), printer=p, job=j["id"], file="", why="", tables={}, not_read=[],
                                             stamp=time.strftime("%Y%m%d-%H%M%S"))
                s.update({x: j[x] for x in ("doc", "user", "datatype", "driver", "status")}, pages=max(j["pages"], s.get("pages", 0)), size=max(j["size"], s.get("size", 0)))
                self.take_tables(s)
                part = bool(j["status"] & SPOOLING)
                if not s.get("whole") and (not part or time.time() - s.get("tried", 0) > 0.8):   # a job still being written is read again when it is whole
                    self.copy(s, part)
            for k in [k for k in self.seen if k[0] == p and k not in live]:      # gone from the queue: printed (or cancelled)
                s = self.seen.pop(k)
                self.take_tables(s)
                s["tables"], s["not_read"] = sorted(s["tables"].values()), sorted(set(s["not_read"]) - set(s["tables"]))
                s["secs"] = round(time.time() - s["t"], 1)
                s.pop("tried", None)
                s["beside"] = beside(s.pop("t") - 15, self.roots)
                if not s["file"] and not s["why"]:
                    s["why"] = "gone before it could be read"
                self.write("prints.jsonl", s)
                self.prune()

    def take_tables(self, s):
        """Marg's own tables of the bill being printed: each copied once, tried again while the job stands if Marg still holds it."""
        for pat in self.tables:
            for p in glob.glob(pat):
                if p in s["tables"]:
                    continue
                try:
                    st = os.stat(p)
                    if not 0 < st.st_size <= TABLE_MAX or st.st_mtime < s["t"] - FRESH:
                        continue
                    with open(p, "rb") as fh:
                        b = fh.read()
                    n = "%s__job%d__%s" % (s["stamp"], s["job"], os.path.basename(p))
                    with open(os.path.join(self.out, n), "wb") as fh:
                        fh.write(b)
                    s["tables"][p] = n
                except OSError as e:
                    if p not in s["not_read"]:
                        s["not_read"].append(p)
                        s["table_why"] = "%s %s" % (type(e).__name__, getattr(e, "winerror", None) or e.errno)

    def copy(self, s, part):
        s["tried"], s["whole"] = time.time(), not part
        try:
            b = self.win.data(s["printer"], s["job"])
            if not b:
                s["why"] = "empty"
                return
            if len(b) < s.get("bytes", 0):
                return
            s["why"] = ""
            n = s["file"] or "%s__job%d.spl" % (time.strftime("%Y%m%d-%H%M%S"), s["job"])
            with open(os.path.join(self.out, n), "wb") as fh:
                fh.write(b)
            s["file"], s["bytes"] = n, len(b)
            self.prune()
        except OSError as e:
            s["why"] = s["why"] or ("" if s["file"] else str(e))

    def prune(self):
        f = sorted(x for x in os.listdir(self.out) if x.endswith((".spl", ".tmp")))
        for x in f[:-KEEP]:
            try:
                os.remove(os.path.join(self.out, x))
            except OSError:
                pass


def main():
    def gone():                                                 # the parent holds our stdin open: when it ends, so do we
        try:
            while sys.stdin.buffer.read(1):
                pass
        except Exception:                                       # noqa: BLE001
            pass
        os._exit(0)
    threading.Thread(target=gone, daemon=True).start()
    w = Watch(Win())
    told = None
    mine = os.stat(os.path.abspath(__file__)).st_mtime
    while True:
        why = None
        try:                                                    # a newer copy of this file: end, and the watcher begins that one
            if os.stat(os.path.abspath(__file__)).st_mtime != mine:
                os._exit(3)
        except OSError:
            pass
        try:
            if os.path.exists(OFF):
                time.sleep(20)
                continue
            w.step()
        except Exception as e:                                  # noqa: BLE001
            why = "%s: %s" % (type(e).__name__, str(e)[:200])
            if why != told:
                try:
                    w.write("notes.jsonl", dict(at=now(), note=why))
                except OSError:
                    pass
            time.sleep(5)
        told = why
        time.sleep(EVERY)


if __name__ == "__main__":
    main()
