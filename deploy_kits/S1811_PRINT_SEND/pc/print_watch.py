#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""print_watch.py -- the printer watch (Sanjeevni session 830, 31-Dec-2026; D1786).  Runs ON THE MEDICAL PC as a process of its own, started by
marg_watch and gone with it.  If it fails, neither printing nor capture notices.

The owner's word 18:17: the bills are printed from Marg on the connected printer; he wants the live sale, and a watch on the bills.  Three times a second
it asks Windows which print jobs stand in the printers' queues; of each job it writes one line (time, printer, document, pages) in prints.jsonl.
Of a bill (a print by Marg's own layout, .frx) it keeps
  * Marg's own small table of it, C:\Users\Public\MARG\<n>\tsc_*.tmp: medicines, units, rate, amount, discount (S1776);
  * a picture of Marg's own window as the bill goes to the printer: the bill number and the name stand only there (S1788, S1794).  Only while Marg
    is the window in front; no other window, no other moment.  Marg's data folder is never opened.
S1811: every bill, not the first eight; and each bill is sent to the clinic's server within seconds (live_sale.py there): the table, and of the picture
the top band only.  The key and the way are marg_push's.  A bill that could not go is sent later; the last SEND_DAYS days are made good by themselves.

* It only READS.  It never holds, delays, cancels or changes a print.  A copy that cannot be read is said in the line and left.
* Everything stays in D:\SendToClinic\_prints\ (its own files, the newest KEEP of them, the newest KEEP_SHOTS pictures).
* Off: D:\SendToClinic\_off\PRINT_WATCH_OFF.txt; the sending alone: PRINT_SEND_OFF.txt or ALL_OFF.txt (read all the time; no restart).
"""
import base64
import ctypes
import glob
import json
import os
import re
import struct
import sys
import threading
import time
import zlib

VERSION = "S1811"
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
TABLES = (r"C:\Users\Public\MARG\*\*", r"D:\MARGERP\users\*\*")
NOT_COPIED = (".pdf", ".xls", ".xlsx", ".txt", ".jpg", ".png")      # reports: marg_watch takes those
SPOOL = "C:\\Windows\\System32\\spool\\PRINTERS"
KEEP_SHOTS = 300
BAND = 200                            # the top rows of the picture that go to the server
SEND_DAYS = 10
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
def beside(since, roots=ROOTS, budget=1.5, most=40):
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
                    if len(out) >= most:
                        return out
    return out


def who():
    """The Windows account this runs in, its session, and whether Windows lets it list the print spool."""
    out = ["account " + os.environ.get("USERNAME", "?")]
    try:
        sid = ctypes.c_ulong(0)
        ctypes.windll.kernel32.ProcessIdToSessionId(os.getpid(), ctypes.byref(sid))
        out.append("session %d" % sid.value)
        out.append("screen session %d" % ctypes.windll.kernel32.WTSGetActiveConsoleSessionId())
        out.append("admin %d" % ctypes.windll.shell32.IsUserAnAdmin())
    except Exception as e:                                      # noqa: BLE001
        out.append(type(e).__name__)
    try:
        out.append("spool %d" % len(os.listdir(SPOOL)))
    except OSError as e:
        out.append("spool %s" % type(e).__name__)
    return ", ".join(out)


def png(w, h, bgra):
    """24-bit PNG of a top-down 32-bit picture."""
    rows = bytearray()
    for y in range(h):
        line = bgra[y * w * 4:(y + 1) * w * 4]
        o = bytearray(w * 3)
        o[0::3], o[1::3], o[2::3] = line[2::4], line[1::4], line[0::4]
        rows += b"\0" + o

    def part(k, d):
        return struct.pack(">I", len(d)) + k + d + struct.pack(">I", zlib.crc32(k + d) & 0xffffffff)
    return b"\x89PNG\r\n\x1a\n" + part(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + part(b"IDAT", zlib.compress(bytes(rows), 6)) + part(b"IEND", b"")


def band(path, rows=BAND):
    """The top rows of a picture png() made, as a picture."""
    with open(path, "rb") as fh:
        b = fh.read()
    w, h = struct.unpack(">II", b[16:24])
    n, at = 0, 33
    if b[at + 4:at + 8] == b"IDAT":
        n = struct.unpack(">I", b[at:at + 4])[0]
    if not n or b[24:29] != b"\x08\x02\0\0\0":
        raise ValueError("not a picture of this file's making")
    rows = min(rows, h)
    px = zlib.decompressobj().decompress(b[at + 8:at + 8 + n], rows * (w * 3 + 1))
    if len(px) != rows * (w * 3 + 1):
        raise ValueError("the picture is cut")

    def part(k, d):
        return struct.pack(">I", len(d)) + k + d + struct.pack(">I", zlib.crc32(k + d) & 0xffffffff)
    return b[:8] + part(b"IHDR", struct.pack(">IIBBBBB", w, rows, 8, 2, 0, 0, 0)) + part(b"IDAT", zlib.compress(px, 9)) + part(b"IEND", b"")


def off_screen(u, g, h, m, x, y):
    """The window's place copied off the screen into m -- only while the window in front is Marg's own (it, or one of its boxes)."""
    from ctypes import wintypes as w                            # noqa: PLC0415
    H = ctypes.c_void_p
    a, b, r = w.DWORD(0), w.DWORD(0), w.RECT()
    u.GetWindowThreadProcessId(h, ctypes.byref(a))
    u.GetWindowThreadProcessId(H(u.GetForegroundWindow()), ctypes.byref(b))
    if not a.value or a.value != b.value:
        raise OSError("Marg is not in front")
    u.GetWindowRect(h, ctypes.byref(r))
    sc = H(u.GetDC(None))
    try:
        if not g.BitBlt(m, 0, 0, x, y, sc, r.left, r.top, 0x00CC0020):
            raise OSError("BitBlt")
    finally:
        u.ReleaseDC(None, sc)


def marg_picture():
    """(width, height, pixels) of Marg's own main window, drawn by the window itself: what lies over it on the screen is not in the picture."""
    from ctypes import wintypes as w                            # noqa: PLC0415
    u, g = ctypes.windll.user32, ctypes.windll.gdi32
    H = ctypes.c_void_p
    for f in (u.GetWindowDC, u.GetDC, u.GetForegroundWindow, g.CreateCompatibleDC, g.CreateCompatibleBitmap, g.SelectObject):
        f.restype = H
    best = [0, None, 0, 0]

    def top(h, _l):
        b, r = ctypes.create_unicode_buffer(300), w.RECT()
        u.GetWindowTextW(H(h), b, 300)
        if u.IsWindowVisible(H(h)) and "MARG ERP" in b.value and "SERVER" not in b.value and u.GetWindowRect(H(h), ctypes.byref(r)):
            a = (r.right - r.left) * (r.bottom - r.top)
            if a > best[0]:
                best[:] = [a, h, r.right - r.left, r.bottom - r.top]
        return True
    u.EnumWindows(ctypes.WINFUNCTYPE(ctypes.c_bool, H, H)(top), None)
    _a, h, x, y = best
    if not h or not 200 < x < 6000 or not 200 < y < 4000:
        raise OSError("no Marg window")
    dc = H(u.GetWindowDC(H(h)))
    m = H(g.CreateCompatibleDC(dc))
    bm = H(g.CreateCompatibleBitmap(dc, x, y))
    old = H(g.SelectObject(m, bm))
    try:
        if not u.PrintWindow(H(h), m, 2):
            off_screen(u, g, H(h), m, x, y)
        g.SelectObject(m, old)
        head = (ctypes.c_uint32 * 11)(40, x, (-y) & 0xffffffff, 1 | (32 << 16), 0, 0, 0, 0, 0, 0, 0)
        px = ctypes.create_string_buffer(x * y * 4)
        if g.GetDIBits(m, bm, 0, y, px, ctypes.byref(head), 0) != y:
            raise OSError("GetDIBits")
        return x, y, px.raw
    finally:
        g.DeleteObject(bm)
        g.DeleteDC(m)
        u.ReleaseDC(H(h), dc)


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
            fh.write("print watch %s  %s  (%s)\n%s\n" % (VERSION, now(), who(), "\n".join(sorted(self.h))))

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
                    self.first_look(j, s["stamp"])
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

    def shots(self, stamp, job):
        """Marg's window at the print; tried once more a second later if Marg was not in front."""
        d = os.path.join(self.out, "shots")
        for k in (0, 1):
            try:
                os.makedirs(d, exist_ok=True)
                b = png(*marg_picture())
                with open(os.path.join(d, "%s__job%d__%d.png" % (stamp, job, k)), "wb") as fh:
                    fh.write(b)
                break
            except Exception as e:                              # noqa: BLE001
                self.write("notes.jsonl", dict(at=now(), note="picture: %s %s" % (type(e).__name__, str(e)[:80])))
                time.sleep(1)
        try:
            for x in sorted(x for x in os.listdir(d) if x.endswith(".png"))[:-KEEP_SHOTS]:
                os.remove(os.path.join(d, x))
        except OSError:
            pass

    def first_look(self, j, stamp):
        """A bill: the picture, beside the watch and never in its way; its printed layout, once."""
        d = str(j["doc"] or "")
        if d.lower().endswith(".frx"):
            threading.Thread(target=self.shots, args=(stamp, j["id"]), daemon=True).start()
            for p in glob.glob(d[:-1] + "?"):
                n = os.path.join(self.out, "form__" + os.path.basename(p))
                try:
                    if not os.path.exists(n) and os.path.getsize(p) <= TABLE_MAX:
                        with open(p, "rb") as fh:
                            b = fh.read()
                        with open(n, "wb") as fh:
                            fh.write(b)
                except OSError as e:
                    self.write("notes.jsonl", dict(at=now(), note="layout %s: %s" % (os.path.basename(p), type(e).__name__)))

    def take_tables(self, s):
        """Marg's own tables of the bill being printed: each copied once, tried again while the job stands if Marg still holds it."""
        for pat in self.tables:
            for p in glob.glob(pat):
                if p in s["tables"] or p.lower().endswith(NOT_COPIED) or "shutdown" in p.lower():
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


# ------------------------------------------------------------------ to the clinic's server
class Sender(object):
    """Each printed bill once to the server: what prints.jsonl has and sent.txt has not."""
    def __init__(self, out=OUT, offdir=None, call=None):
        self.out, self.offdir, self.call = out, offdir or os.path.join(HERE, "_off"), call or self.wire
        self.sent, self.mark, self.told, self.rest = None, None, None, 0.0

    def wire(self, body=None):
        """(HTTP code, answer) of the clinic's Marg door: a question without a body, a bill with one."""
        import urllib.error                                     # noqa: PLC0415
        import urllib.request                                   # noqa: PLC0415
        import marg_push as MP                                  # noqa: PLC0415 -- beside this file: the key, the address
        tok = MP.token()
        if not tok:
            return 0, {}
        q = urllib.request.Request(MP.URL, data=json.dumps(body).encode("ascii") if body else None, method="POST" if body else "GET")
        q.add_header("X-Finance-Marg", tok)
        if body:
            q.add_header("Content-Type", "application/json")
            q.add_header("X-Marg-Note", "printed")
        try:
            with urllib.request.urlopen(q, timeout=40, context=MP._ctx()) as r:
                return r.status, json.loads(r.read().decode("utf-8", "replace") or "{}")
        except urllib.error.HTTPError as e:
            return e.code, {}
        except Exception:                                       # noqa: BLE001
            return 0, {}

    def say(self, what):
        if what != self.told:
            self.told = what
            with open(os.path.join(self.out, "notes.jsonl"), "a", encoding="utf-8") as fh:
                fh.write(json.dumps(dict(at=now(), note="sending: " + what)) + "\n")

    def done(self, k, how):
        self.sent.add(k)
        with open(os.path.join(self.out, "sent.txt"), "a", encoding="ascii") as fh:
            fh.write("%s %s %s\n" % (k, how, now()))

    def waiting(self):
        """The bills not sent yet, oldest first: [(key, row, the table's file)]."""
        if self.sent is None:
            try:
                with open(os.path.join(self.out, "sent.txt"), encoding="ascii", errors="replace") as fh:
                    self.sent = {x.split()[0] for x in fh if x.strip()}
            except OSError:
                self.sent = set()
        since = time.strftime("%Y%m%d", time.localtime(time.time() - SEND_DAYS * 86400))
        out = []
        with open(os.path.join(self.out, "prints.jsonl"), encoding="utf-8", errors="replace") as fh:
            for x in fh:
                try:
                    r = json.loads(x)
                    k = "%s-%d" % (r["stamp"], r["job"])
                    t = [n for n in r["tables"] if "__tsc_" in n]
                except (ValueError, KeyError, TypeError):
                    continue
                if k not in self.sent and t and str(r.get("doc") or "").lower().endswith(".frx") and re.match(r"^\d{8}-\d{6}-\d+$", k) and k[:8] >= since:
                    out.append((k, r, os.path.join(self.out, t[0])))
        return out

    def body(self, k, r, t):
        with open(t, "rb") as fh:
            b = dict(k=k, at=str(r["at"])[:19], pc="MEDICAL", version=VERSION, table=base64.b64encode(zlib.compress(fh.read(), 9)).decode("ascii"))
        for n in (0, 1):
            p = os.path.join(self.out, "shots", "%s__job%d__%d.png" % (r["stamp"], r["job"], n))
            if os.path.exists(p):
                try:
                    b["band"] = base64.b64encode(band(p)).decode("ascii")
                    break
                except (ValueError, OSError, struct.error, zlib.error) as e:
                    self.say("the picture of %s: %s" % (k, str(e)[:60]))
        return b

    def once(self):
        """One look; True when a bill went."""
        if any(os.path.exists(os.path.join(self.offdir, n)) for n in ("PRINT_SEND_OFF.txt", "ALL_OFF.txt")):
            return False
        try:
            m = os.path.getmtime(os.path.join(self.out, "prints.jsonl"))
        except OSError:
            return False
        if m == self.mark or time.time() < self.rest or 0 <= time.time() - m < 2:       # nothing new; or resting; or a line being written
            return False
        L = self.waiting()
        if L:
            c, a = self.call()
            if c != 200 or a.get("printed") is not True:        # not the server this was made for, or not reachable: later
                self.rest = time.time() + 60
                self.say("waits (%s)" % (c or "no answer"))
                return False
        for k, r, t in L:
            try:
                b = self.body(k, r, t)
            except OSError:
                self.done(k, "no-table")
                continue
            c, a = self.call(b)
            if c == 200:
                self.done(k, "sent")
                self.say("on")
            elif c == 400:
                self.done(k, "refused")
            else:
                self.rest = time.time() + 60
                self.say("waits (%s)" % (c or "no answer"))
                return False
            time.sleep(0.3)
        self.mark = m
        return bool(L)

    def loop(self):
        while True:
            try:
                self.once()
            except Exception as e:                              # noqa: BLE001 -- never the watch's trouble
                self.rest = time.time() + 60
                try:
                    self.say("%s: %s" % (type(e).__name__, str(e)[:120]))
                except OSError:
                    pass
            time.sleep(2)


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
    threading.Thread(target=Sender().loop, daemon=True).start()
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
