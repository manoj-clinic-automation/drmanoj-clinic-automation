#!/usr/bin/env python3
"""kit_archive.py -- S1018_KIT_ARCHIVE (S573, D1172 A0: estate housekeeping, the repository half) v1.3

WHAT IT DOES (on manojz, inside NIGHTLY.bat step 3c; the first run is the one-time clean-up).
TWO NIGHTS, never one:
  NIGHT 1 (once a month) -- ZIP AND PROVE, REMOVE NOTHING:
    1. chooses every kit folder deploy_kits\\S<number>_* whose newest file (modified OR created) and folder times are
       older than 30 days, and every _to_delete_* folder (repository root and deploy_kits\\) older than one day;
    2. KEEPS (never archives):
         - a kit named in a still-pending row of the CURRENT pin list (the day page's own test: a DECLARED-PENDING
           row whose hash the newest server bundle does not yet hold; BLIND / no-path rows always count);
         - a folder anything live points at as deploy_kits/<name> (or "deploy_kits", "<name>"): the server bundle
           (its crontab included), _kbtools\\*.py/*.bat/*.ps1, every canon doc the manifest marks CURRENT, and the
           repository's instructions (root files, .claude\\, claude_code_briefs\\, tools\\, docs\\);
         - the fixed list KB_canon_all, PC_KITS, GAS_CURRENT, S229_ITEM_SPINE, S230_GAS_EXPORT; any name holding AGENT;
         - anything not S<number>_* / _to_delete*; a folder holding a file that cannot be read;
    3. ONE zip, kits_archived_<YYYY-MM-DD>.zip, to F:\\ClinicBackup\\DrManojClinic_Automation\\kit_archive\\ AND
       H:\\My Drive\\Clinic_Kit_Archive\\; both proven (CRC test, every member's bytes hashed against the source,
       nothing missing or extra, the two zips identical); a list of every member's hash written beside the SSD zip
       (pending_<zip>.json) and inside the zip (_KIT_ARCHIVE_MANIFEST.tsv).
  NIGHT 2 (any later night, at least 20 h on) -- RE-PROVE, THEN REMOVE:
    4. the keep rules and guards read AGAIN (a folder now pointed at or pending is kept; any guard = nothing removed);
       both zips re-proven against the stored list and night 1's zip hash (the Drive copy is read from this PC's
       Drive folder -- its upload to Google is Drive's own job, not proven here);
    5. each folder re-hashed: removed ONLY if its files are exactly what was zipped; a changed folder is kept;
    6. deploy_kits\\KIT_ARCHIVE_INDEX.txt (name . zip . files . date; no sizes, no hashes) and the SSD's
       KIT_ARCHIVE_INDEX.tsv say where each folder went; the next PUBLISH_ALL carries the removal. Tracked files stay
       in git history as well; untracked or ignored files (the _to_delete folders) live on only in the two zips.
  Any doubt = nothing removed: no SSD, no Drive, a bundle older than 48 h or unreadable, no pin list, a git lock,
  too little space, a copy that does not prove. A failed night 1 is retried after 7 days, not every night.
  Report: KIT_ARCHIVE_LATEST.txt (day_open.py section 8) + reports\\KIT_ARCHIVE_LOG.txt.

MODES
  (default)        night 2 for any proven zip waiting; night 1 when the last OK zip run is 28 days old or more
  --force          night 1 now whatever the date (still every guard)
  --plan           say what night 1 would archive and keep; change nothing
  --restore ZIP    put a zip's folders back (never over an existing folder); --only NAME for one folder
It never changes NIGHTLY.bat's exit code.
"""
import argparse, datetime, hashlib, json, os, re, shutil, stat, sys, tarfile, time, zipfile

VERSION = "S1018 kit_archive 1.3"
KEEP_FIXED = {"KB_canon_all", "PC_KITS", "GAS_CURRENT", "S229_ITEM_SPINE", "S230_GAS_EXPORT"}
KIT_RE = re.compile(r"^S(\d{2,5})_[A-Za-z0-9_\-]+$")
REF_RE = re.compile(rb"deploy_kits(?:[/\\]+|['\"]\)?\s*[,/]\s*['\"])([A-Za-z0-9_\-]+)", re.I)
SNUM_RE = re.compile(r"(?<![A-Za-z0-9])S(\d{2,5})(?!\d)")
INSTR_DIRS = (".claude", "claude_code_briefs", "tools", "docs")
TEXT_EXT = (".md", ".txt", ".py", ".bat", ".cmd", ".ps1", ".sh", ".json", ".yml", ".yaml")
AGE_DAYS, TODEL_AGE_DAYS, MONTHLY_DAYS, FAIL_RETRY_DAYS, BUNDLE_MAX_H = 30, 1, 28, 7, 48
PHASE2_MIN_H = 20
CHUNK = 1 << 20
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
MANIFEST_MEMBER = "_KIT_ARCHIVE_MANIFEST.tsv"


def now_ist():
    return datetime.datetime.now(IST)


def md5_file(p):
    h = hashlib.md5()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(CHUNK), b""):
            h.update(b)
    return h.hexdigest()


def _raise(ex):
    raise ex


def walk_files(folder):
    """Every file under folder. A subfolder that cannot be listed RAISES (never silently left out)."""
    out = []
    for dp, dn, fn in os.walk(folder, onerror=_raise):
        dn.sort()
        for x in sorted(fn):
            out.append(os.path.join(dp, x))
    return out


def _times(st):
    t = st.st_mtime
    if os.name == "nt":                       # creation time: a copied or moved file keeps an old mtime
        t = max(t, getattr(st, "st_birthtime", st.st_ctime))
    return t


def newest_time(folder):
    m = 0.0
    for dp, dn, fn in os.walk(folder):
        try:
            m = max(m, _times(os.stat(dp)))
        except OSError:
            pass
        for x in fn:
            try:
                m = max(m, _times(os.stat(os.path.join(dp, x))))
            except OSError:
                pass
    return m or time.time()


def folder_hashes(path):
    """{relative/posix: md5} or None when any file cannot be read."""
    out = {}
    try:
        for fp in walk_files(path):
            out[os.path.relpath(fp, path).replace(os.sep, "/")] = md5_file(fp)
    except OSError:
        return None
    return out


def current_pins(canon):
    """The manifest's CURRENT live_pins row (day_open.py's own rule), else the highest S-number."""
    try:
        for line in open(os.path.join(canon, "CANONICAL_MANIFEST.md"), encoding="utf-8", errors="replace"):
            m = re.match(r"^\|\s*`(live_pins_S\d+close\.txt)`\s*\|[^|]*\|[^|]*\|\s*\*\*CURRENT\*\*", line)
            if m and os.path.isfile(os.path.join(canon, m.group(1))):
                return m.group(1)
    except OSError:
        pass
    try:
        c = [n for n in os.listdir(canon) if re.match(r"^live_pins_S\d+close\.txt$", n)]
    except OSError:
        return None
    return max(c, key=lambda n: int(re.search(r"S(\d+)", n).group(1))) if c else None


def current_docs(canon):
    """(found paths, CURRENT names that resolve to no file). A row may name the file without .md / .txt."""
    out, missing = [], []
    try:
        for line in open(os.path.join(canon, "CANONICAL_MANIFEST.md"), encoding="utf-8", errors="replace"):
            m = re.match(r"^\|\s*`([^`]+)`\s*\|[^|]*\|[^|]*\|\s*\*\*CURRENT\*\*", line)
            if not m:
                continue
            n = m.group(1)
            hit = next((os.path.join(canon, x) for x in (n, n + ".md", n + ".txt") if os.path.isfile(os.path.join(canon, x))), None)
            if hit:
                out.append(hit)
            else:
                missing.append(n)
    except OSError:
        pass
    todo = os.path.join(canon, "OWNER_TODO_LIVE.md")
    if os.path.isfile(todo) and todo not in out:
        out.append(todo)
    return out, missing


def pending_numbers(canon, got):
    """(numbers, pin list, pending rows); (None, None, 0) = no pin list (a guard)."""
    name = current_pins(canon)
    if not name:
        return None, None, 0
    nums, rows = set(), 0
    with open(os.path.join(canon, name), encoding="utf-8", errors="replace") as f:
        for line in f:
            if line.startswith("#") or "DECLARED-PENDING" not in line:
                continue
            p = line.rstrip("\n").split("\t")
            if len(p) >= 3 and p[0].strip() in ("VPS", "SHORT") and p[2].strip().startswith("/"):
                h, path = p[1].strip().lower(), p[2].strip()
                live = got.get(path)
                if live is not None and ((live == h) if p[0].strip() == "VPS" else live.startswith(h[:8])):
                    continue  # confirmed by the bundle, whatever its words say
            rows += 1
            for n in SNUM_RE.findall(line):
                nums.add(int(n))
    return nums, name, rows


def read_bundle(bundle, max_h):
    """(md5 by '/path', referenced names, why); md5 None = missing / old / unreadable."""
    if not os.path.isfile(bundle):
        return None, None, "no server bundle at %s" % bundle
    age_h = (time.time() - os.path.getmtime(bundle)) / 3600.0
    if age_h > max_h:
        return None, None, "server bundle %.0f h old (more than %d h)" % (age_h, max_h)
    refs, got = set(), {}
    try:
        with tarfile.open(bundle, "r:gz") as tf:
            for m in tf.getmembers():
                if not m.isfile():
                    continue
                data = tf.extractfile(m).read()
                got["/" + m.name.lstrip("./")] = hashlib.md5(data).hexdigest()
                refs.update(x.decode("ascii", "replace").lower() for x in REF_RE.findall(data))
    except Exception as ex:
        return None, None, "server bundle unreadable: %s" % ex
    return got, refs, "server bundle %.0f h old, %d files, %d folder names read by its code" % (age_h, len(got), len(refs))


def file_refs(paths, unread=None):
    """Folder names (lower case) pointed at. A file that cannot be read is listed in unread (a guard for docs)."""
    refs = set()
    for p in paths:
        try:
            with open(p, "rb") as fh:
                refs.update(x.decode("ascii", "replace").lower() for x in REF_RE.findall(fh.read()))
        except OSError:
            if unread is not None:
                unread.append(os.path.basename(p))
    return refs


def instruction_files(repo, tools):
    out = [os.path.join(tools, f) for f in os.listdir(tools)
           if f.lower().endswith((".py", ".bat", ".ps1")) and f != os.path.basename(__file__)]
    for f in os.listdir(repo):
        p = os.path.join(repo, f)
        if os.path.isfile(p) and f.lower().endswith(TEXT_EXT):
            out.append(p)
    for d in INSTR_DIRS:
        if not os.path.isdir(os.path.join(repo, d)):
            continue
        for fp in walk_files(os.path.join(repo, d)):
            if fp.lower().endswith(TEXT_EXT):
                out.append(fp)
    return out


def choose(repo, pend, refs, now_ts):
    kits = os.path.join(repo, "deploy_kits")
    arch, kept = [], {}

    def keep(reason, name):
        kept.setdefault(reason, []).append(name)

    for name in sorted(os.listdir(kits)):
        p = os.path.join(kits, name)
        if not os.path.isdir(p) or os.path.islink(p):
            continue
        if name.startswith("_to_delete"):
            if now_ts - newest_time(p) >= TODEL_AGE_DAYS * 86400:
                arch.append(("deploy_kits/" + name, p))
            else:
                keep("to_delete younger than a day", name)
            continue
        m = KIT_RE.match(name)
        if not m:
            keep("not a kit folder", name)
        elif name in KEEP_FIXED:
            keep("read by live code (fixed list)", name)
        elif name.lower() in refs:
            keep("pointed at by live code / canon / instructions", name)
        elif "AGENT" in name.upper():
            keep("an agent's reinstall kit", name)
        elif int(m.group(1)) in pend:
            keep("DECLARED-PENDING", name)
        elif now_ts - newest_time(p) < AGE_DAYS * 86400:
            keep("30 days or younger", name)
        else:
            arch.append(("deploy_kits/" + name, p))
    for name in sorted(os.listdir(repo)):
        p = os.path.join(repo, name)
        if name.startswith("_to_delete") and os.path.isdir(p) and not os.path.islink(p):
            if now_ts - newest_time(p) >= TODEL_AGE_DAYS * 86400:
                arch.append((name, p))
            else:
                keep("to_delete younger than a day", name)
    return arch, kept


def write_zip(zpath, arch):
    """Streamed. Returns {label: {rel: md5}}, bytes. Removes the .part on any failure."""
    src, total = {}, 0
    tmp = zpath + ".part"
    try:
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED, allowZip64=True) as z:
            for label, path in arch:
                src[label] = {}
                files = walk_files(path)
                if not files:
                    z.writestr(label + "/", b"")
                for fp in files:
                    rel = os.path.relpath(fp, path).replace(os.sep, "/")
                    h = hashlib.md5()
                    with open(fp, "rb") as f, z.open(label + "/" + rel, "w", force_zip64=True) as w:
                        for b in iter(lambda: f.read(CHUNK), b""):
                            h.update(b)
                            w.write(b)
                            total += len(b)
                    src[label][rel] = h.hexdigest()
            man = "".join("%s\t%s\t%s\n" % (lab, rel, md) for lab in sorted(src) for rel, md in sorted(src[lab].items()))
            z.writestr(MANIFEST_MEMBER, man.encode("utf-8"))
        os.replace(tmp, zpath)
    finally:
        if os.path.exists(tmp):
            try:
                os.remove(tmp)
            except OSError:
                pass
    return src, total


def prove_zip(zpath, src):
    flat = {lab + "/" + rel: md for lab, d in src.items() for rel, md in d.items()}
    try:
        with zipfile.ZipFile(zpath) as z:
            if z.testzip() is not None:
                return False, "CRC test failed"
            names = [n for n in z.namelist() if not n.endswith("/") and n != MANIFEST_MEMBER]
            if set(names) != set(flat):
                return False, "members %d, expected %d" % (len(names), len(flat))
            for n in names:
                h = hashlib.md5()
                with z.open(n) as r:
                    for b in iter(lambda: r.read(CHUNK), b""):
                        h.update(b)
                if h.hexdigest() != flat[n]:
                    return False, "member differs: %s" % n
    except Exception as ex:                             # zlib.error, EOFError, BadZipFile, OSError ...
        return False, "not readable: %r" % ex
    return True, "%d members match" % len(flat)


def rm_tree(path):
    def onerr(fn, p, exc):
        os.chmod(p, stat.S_IWRITE)
        fn(p)
    if sys.version_info >= (3, 12):
        shutil.rmtree(path, onexc=onerr)
    else:
        shutil.rmtree(path, onerror=onerr)


def free_bytes(path):
    try:
        return shutil.disk_usage(path).free
    except OSError:
        return 0


def read_latest(latest):
    st = {"last_ok": None, "state": None, "last_try": None}
    try:
        for line in open(latest, encoding="utf-8", errors="replace"):
            k, _, v = line.partition(":")
            k, v = k.strip(), v.strip()
            if k in ("last_ok", "last_try") and re.match(r"^\d{4}-\d{2}-\d{2}", v):
                st[k] = datetime.datetime.strptime(v[:10], "%Y-%m-%d").date()
            elif k == "STATE":
                st["state"] = v.split()[0] if v else None
    except OSError:
        pass
    return st


def safe_print(text):
    try:
        sys.stdout.write(text.encode("ascii", "backslashreplace").decode("ascii") + "\n")
    except Exception:
        pass


class Run:
    def __init__(self, a):
        self.a, self.t0, self.now = a, time.time(), now_ist()
        self.latest = os.path.join(a.tools, "KIT_ARCHIVE_LATEST.txt")
        self.prev = read_latest(self.latest)
        self.detail, self.state = [], "SKIPPED"
        self.last_ok, self.last_try = self.prev["last_ok"], self.prev["last_try"]
        self.removed = self.kept_n = self.freed = 0
        self.zipname = "-"
        self.write_latest = True

    def finish(self):
        lines = ["KIT ARCHIVE -- %s" % VERSION,
                 "when       : %s IST" % self.now.strftime("%Y-%m-%d %H:%M:%S"),
                 "STATE      : %s" % self.state,
                 "last_ok    : %s" % (self.last_ok or "never"),
                 "last_try   : %s" % (self.last_try or "never"),
                 "archived   : %d folders removed . kept %d . freed %.1f MB . zip %s" % (
                     self.removed, self.kept_n, self.freed / 1e6, self.zipname)]
        lines += self.detail
        lines.append("took       : %.1f s" % (time.time() - self.t0))
        text = "\n".join(lines) + "\n"
        if self.write_latest and not self.a.plan:
            try:
                with open(self.latest, "w", encoding="utf-8") as f:
                    f.write(text)
            except OSError:
                pass
        if not self.a.plan:
            try:
                rep = os.path.join(self.a.tools, "reports")
                os.makedirs(rep, exist_ok=True)
                with open(os.path.join(rep, "KIT_ARCHIVE_LOG.txt"), "a", encoding="utf-8") as f:
                    f.write(text + "\n")
            except OSError:
                pass
        safe_print(text)
        return 0


ABANDON_DAYS = 14


RANK = {"ABANDONED": 1, "HELD": 2, "PARTIAL": 3, "FAILED": 4}
QUIET = ("OK", "ZIPPED", "NOT DUE", "SKIPPED", "PLAN")


def bad_state(r, st):
    """The worst state of the night wins: FAILED > PARTIAL > HELD > anything else."""
    if RANK.get(st, 0) >= RANK.get(r.state, 0):
        r.state = st


def phase2(r, ssd_dir, drv_dir):
    """Night 2 for every proven zip waiting. Returns True when something was waiting."""
    a = r.a
    if not os.path.isdir(ssd_dir):
        if r.prev["state"] in ("ZIPPED", "FAILED", "PARTIAL", "HELD"):
            bad_state(r, "HELD")
            r.detail.append("night 2  : the SSD folder is not reachable (%s) -- nothing removed" % ssd_dir)
            return True
        return False
    waiting = sorted(f for f in os.listdir(ssd_dir) if f.startswith("pending_") and f.endswith(".json"))
    if not waiting:
        return False
    for pj in waiting:
        pjp = os.path.join(ssd_dir, pj)
        try:
            res = phase2_one(r, ssd_dir, drv_dir, pj, pjp)
        except Exception as ex:                         # one bad list never stops the night or the page
            res = "FAILED"
            bad_state(r, "FAILED")
            r.detail.append("night 2  : %s -- %r -- nothing more removed for it" % (pj, ex))
        try:                                            # a list that never re-proves is set aside after 14 days
            if res == "FAILED" and os.path.exists(pjp) and time.time() - os.path.getmtime(pjp) > ABANDON_DAYS * 86400:
                os.replace(pjp, os.path.join(ssd_dir, "abandoned_" + pj[len("pending_"):]))
                r.detail.append("night 2  : %s set aside as ABANDONED after %d days (a copy is lost: see above); night 1 makes a fresh zip" % (pj, ABANDON_DAYS))
                r.abandoned = True
        except OSError:
            pass
    if getattr(r, "abandoned", False) and r.state in QUIET + ("FAILED",):
        r.state = "ABANDONED"
    return True


def phase2_one(r, ssd_dir, drv_dir, pj, pjp):
    """Returns this list's own result: WAIT, HELD, FAILED, PARTIAL or OK."""
    a = r.a
    with open(pjp, encoding="utf-8") as fh:
        P = json.load(fh)
    zipname = P["zip"]
    r.zipname = zipname
    age_h = (time.time() - P["created_ts"]) / 3600.0
    if age_h < max(a.phase2_min_hours, 0):
        if r.state in QUIET:
            r.state = "ZIPPED"
        r.detail.append("night 2  : %s proven %.0f h ago; removal after %.0f h" % (zipname, age_h, a.phase2_min_hours))
        return "WAIT"
    pend, refs, guards = context(r)
    if guards:
        bad_state(r, "HELD")
        r.detail.extend("guard    : " + g for g in guards)
        r.detail.append("night 2  : %s waits -- nothing removed" % zipname)
        return "HELD"
    src = P["folders"]
    oks = []
    for d, nm in ((ssd_dir, "SSD"), (drv_dir, "Drive")):
        zp = os.path.join(d, zipname)
        ok, why = prove_zip(zp, src)
        if ok:
            try:
                if md5_file(zp) != P["zip_md5"]:
                    ok, why = False, "the zip's bytes differ from night 1's"
            except OSError as ex:
                ok, why = False, "not readable: %s" % ex
        oks.append(ok)
        r.detail.append("night 2  : %s %s -- %s" % (nm, zipname, why))
    if not all(oks):
        bad_state(r, "FAILED")
        r.detail.append("NOTHING REMOVED (a copy did not re-prove); tried again next night")
        return "FAILED"
    stamp = r.now.strftime("%Y-%m-%d")
    done, changed, gone, bad, nowkept, partly = [], [], [], [], [], []
    for label in sorted(src):
        path = os.path.join(a.repo, *label.split("/"))
        if not os.path.exists(path):
            gone.append(label)
            continue
        if still_keep(label.split("/")[-1], pend, refs):
            nowkept.append(label)
            continue
        if folder_hashes(path) != src[label]:
            changed.append(label)
            continue
        try:
            rm_tree(path)
        except Exception as ex:
            bad.append("%s (%s)" % (label, ex))
        if os.path.exists(path):
            if not any(b.startswith(label) for b in bad):
                bad.append(label)
            partly.append(label)
        else:
            done.append(label)
            r.removed += 1
    r.freed += sum(P.get("bytes", {}).get(l, 0) for l in done)
    # the records -- each its own try; a failure here never hides the night
    try:
        with open(os.path.join(ssd_dir, "KIT_ARCHIVE_INDEX.tsv"), "a", encoding="utf-8", newline="\n") as f:
            for l in sorted(src):
                f.write("%s\t%s\t%s\t%d\t%s\n" % (stamp, l, zipname, len(src[l]),
                                                 "removed" if l in done else "already gone" if l in gone
                                                 else "KEPT: changed since zipped" if l in changed
                                                 else "KEPT: now pointed at / pending" if l in nowkept
                                                 else "PARTLY REMOVED -- the full copy is in this zip" if l in partly else "NOT REMOVED"))
    except OSError as ex:
        r.detail.append("note     : SSD index not written (%s)" % ex)
    try:
        idx = os.path.join(a.repo, "deploy_kits", "KIT_ARCHIVE_INDEX.txt")
        new = not os.path.exists(idx)
        with open(idx, "a", encoding="utf-8", newline="\n") as f:
            if new:
                f.write("# KIT_ARCHIVE_INDEX -- every repository folder kit_archive.py (S1018) took out of the working tree.\n"
                        "# Each is in the named zip on F:\\ClinicBackup\\DrManojClinic_Automation\\kit_archive\\ and on Drive\n"
                        "# (My Drive\\Clinic_Kit_Archive); tracked files are also in git history. Put back: python kit_archive.py --restore <zip>\n"
                        "# folder\tzip\tfiles\tremoved\n")
            for l in done:
                f.write("%s\t%s\t%d\t%s\n" % (l, zipname, len(src[l]), stamp))
            for l in partly:
                f.write("%s\t%s\t%d\t%s PARTLY REMOVED: restore from this zip\n" % (l, zipname, len(src[l]), stamp))
    except OSError as ex:
        r.detail.append("note     : repository index not written (%s)" % ex)
    try:
        os.replace(pjp, os.path.join(ssd_dir, "done_" + pj[len("pending_"):]))
    except OSError as ex:
        r.detail.append("note     : %s not renamed (%s)" % (pj, ex))
    r.detail.append("night 2  : removed %d . changed since zipped, KEPT %d . now pointed at / pending, KEPT %d . already gone %d . not removed %d" % (
        len(done), len(changed), len(nowkept), len(gone), len(bad)))
    if changed or nowkept:
        r.detail.append("kept: " + " ".join((changed + nowkept)[:15]))
    if bad:
        bad_state(r, "PARTIAL")
        r.detail.append("not removed: " + "; ".join(bad[:10]))
        return "PARTIAL"
    if r.state in QUIET:
        r.state = "OK"
    return "OK"



def context(r):
    """The keep rules and the guards -- read FRESH each night (once, shared by night 2 and night 1)."""
    if getattr(r, "_ctx", None) is not None:
        return r._ctx
    r._ctx = _context(r)
    return r._ctx


def _context(r):
    a = r.a
    canon = os.path.join(a.repo, "deploy_kits", "KB_canon_all")
    got, refs_b, why_b = read_bundle(a.bundle, BUNDLE_MAX_H)
    guards = []
    if got is None:
        guards.append(why_b)
        got, refs_b = {}, set()
    pend, pins_name, prow = pending_numbers(canon, got)
    if pend is None:
        guards.append("no live_pins_S*close.txt in KB_canon_all")
        pend = set()
    docs, missing = current_docs(canon)
    names = [os.path.basename(d) for d in docs]
    if not any(n.startswith("KB_Register_") for n in names) or not any(n.startswith("HANDOFF_RUNBOOK_") for n in names):
        guards.append("the CURRENT Register or Runbook could not be read (%d CURRENT docs found)" % len(docs))
    try:
        unread = []
        refs = refs_b | file_refs(docs, unread) | file_refs(instruction_files(a.repo, a.tools))
        if unread:
            guards.append("CURRENT docs that could not be read: %s" % " . ".join(unread[:6]))
    except OSError as ex:
        guards.append("the repository's instructions could not be read: %s" % ex)
        refs = refs_b
    if os.path.exists(os.path.join(a.repo, ".git", "index.lock")):
        guards.append("a git lock is present (.git\\index.lock)")
    r.detail.append("pin list : %s (%d rows still pending; S-numbers named: %s)" % (
        pins_name, prow, " ".join("S%d" % n for n in sorted(pend)) or "none"))
    r.detail.append("bundle   : %s" % why_b)
    r.detail.append("pointers : %d folder names pointed at (bundle . _kbtools . %d CURRENT docs . the repository's instructions)" % (
        len(refs), len(docs)))
    if missing:
        r.detail.append("note     : CURRENT manifest rows naming no file: %s" % " . ".join(missing[:8]))
    try:
        if os.path.realpath(a.ssd) == os.path.realpath(a.drive):
            guards.append("the SSD and Drive folders are the same place -- one copy only")
    except OSError:
        pass
    return pend, refs, guards


def still_keep(name, pend, refs):
    m = KIT_RE.match(name)
    return (name in KEEP_FIXED or name.lower() in refs or "AGENT" in name.upper()
            or (m is not None and int(m.group(1)) in pend))


def phase1(r, ssd_dir, drv_dir):
    a = r.a
    pend, refs, guards = context(r)
    arch, kept = choose(a.repo, pend, refs, time.time())
    unread = [(l, p) for l, p in arch if folder_hashes(p) is None]
    for l, _ in unread:
        kept.setdefault("a file could not be read", []).append(l)
    arch = [x for x in arch if x not in unread]
    r.kept_n = sum(len(v) for v in kept.values())
    for k in sorted(kept):
        r.detail.append("kept     : %-48s %d" % (k, len(kept[k])))
    r.detail.append("to archive: %d folders" % len(arch))
    if a.plan:
        r.state = "PLAN"
        r.detail.extend("  would archive " + l for l, _ in arch)
        return
    r.last_try = r.now.date()
    if not arch:
        r.last_ok = r.now.date()
        if r.state in QUIET:
            r.state = "OK"
        r.detail.append("nothing old enough to archive")
        return
    for d, nm in ((ssd_dir, "SSD"), (drv_dir, "Drive")):
        base = os.path.dirname(d.rstrip("\\/")) or d
        if not os.path.isdir(base):
            guards.append("%s not reachable (%s)" % (nm, base))
    if not guards:
        need = sum(os.path.getsize(f) for _, p in arch for f in walk_files(p))
        for d, nm in ((ssd_dir, "SSD"), (drv_dir, "Drive")):
            os.makedirs(d, exist_ok=True)
            if free_bytes(d) < 2 * need + (50 << 20):
                guards.append("%s free space below twice the archive" % nm)
    if guards:
        bad_state(r, "HELD")
        r.last_try = r.prev["last_try"]          # a guard is not a failed try: next night again
        r.detail.extend("guard    : " + g for g in guards)
        return
    stamp = r.now.strftime("%Y-%m-%d")
    zipname, k = "kits_archived_%s.zip" % stamp, 2
    while any(os.path.exists(os.path.join(d, zipname)) for d in (ssd_dir, drv_dir)):
        zipname, k = "kits_archived_%s_%d.zip" % (stamp, k), k + 1
    r.zipname = zipname
    zs, zd = os.path.join(ssd_dir, zipname), os.path.join(drv_dir, zipname)
    try:
        src, total = write_zip(zs, arch)
    except OSError as ex:
        bad_state(r, "FAILED")
        r.detail.append("SSD zip not written: %s -- nothing removed" % ex)
        return
    ok1, why1 = prove_zip(zs, src)
    r.detail.append("SSD zip  : %s -- %s" % (zs, why1))
    ok2, why2 = False, "not copied"
    if ok1:
        try:
            shutil.copyfile(zs, zd + ".part")
            os.replace(zd + ".part", zd)
            ok2, why2 = prove_zip(zd, src)
            if ok2 and md5_file(zs) != md5_file(zd):
                ok2, why2 = False, "Drive copy differs from the SSD zip"
        except OSError as ex:
            why2 = "copy failed: %s" % ex
            if os.path.exists(zd + ".part"):
                try:
                    os.remove(zd + ".part")
                except OSError:
                    pass
    r.detail.append("Drive zip: %s -- %s" % (zd, why2))
    if not (ok1 and ok2):
        bad_state(r, "FAILED")
        r.detail.append("NOTHING REMOVED (a copy did not prove); night 1 tried again after %d days" % FAIL_RETRY_DAYS)
        return
    P = {"zip": zipname, "created": r.now.isoformat(), "created_ts": time.time(), "zip_md5": md5_file(zs),
         "folders": src, "bytes": {l: sum(os.path.getsize(f) for f in walk_files(p)) for l, p in arch}}
    pjp = os.path.join(ssd_dir, "pending_%s.json" % zipname[:-4])
    with open(pjp + ".tmp", "w", encoding="utf-8") as f:
        json.dump(P, f)
    os.replace(pjp + ".tmp", pjp)
    r.last_ok = r.now.date()
    if r.state in QUIET:
        r.state = "ZIPPED"
    r.detail.append("zipped   : %d folders, %d files, %.1f MB, zip md5 %s -- removed on a later night, after both copies re-prove" % (
        len(arch), sum(len(v) for v in src.values()), total / 1e6, P["zip_md5"]))


LOCK_MAX_H = 6


def run(a):
    if a.plan:
        return run_locked(a)
    lock = os.path.join(a.tools, "kit_archive.lock")
    try:
        if os.path.exists(lock) and time.time() - os.path.getmtime(lock) > LOCK_MAX_H * 3600:
            os.remove(lock)                                   # a run cut off hours ago
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        r = Run(a)
        r.state = "HELD"
        r.detail.append("guard    : another kit_archive run holds %s" % lock)
        r.write_latest = False
        return r.finish()
    except OSError as ex:
        r = Run(a)
        r.state = "HELD"
        r.detail.append("guard    : the run lock %s cannot be made or cleared: %s" % (lock, ex))
        return r.finish()
    try:
        os.write(fd, str(os.getpid()).encode())
        os.close(fd)
        return run_locked(a)
    finally:
        try:
            os.remove(lock)
        except OSError:
            pass


def run_locked(a):
    r = Run(a)
    ssd_dir, drv_dir = a.ssd, a.drive
    if not a.plan:
        phase2(r, ssd_dir, drv_dir)
    due = a.force or a.plan or r.prev["last_ok"] is None or (r.now.date() - r.prev["last_ok"]).days >= MONTHLY_DAYS
    if due and not a.force and not a.plan and r.prev["state"] == "FAILED" and r.prev["last_try"] is not None \
            and (r.now.date() - r.prev["last_try"]).days < FAIL_RETRY_DAYS:
        due = False
        r.detail.append("night 1  : the last try (%s) FAILED; tried again on or after %s" % (
            r.prev["last_try"], r.prev["last_try"] + datetime.timedelta(days=FAIL_RETRY_DAYS)))
        if r.state == "SKIPPED":
            r.state = "FAILED"
    if due:
        if r.state in ("FAILED", "PARTIAL", "HELD") and not a.plan:
            r.detail.append("night 1  : not started (night 2 above did not finish cleanly)")
        else:
            phase1(r, ssd_dir, drv_dir)
    elif r.state == "SKIPPED":
        r.state = "NOT DUE"
        r.detail.append("next night 1 on or after %s" % (r.prev["last_ok"] + datetime.timedelta(days=MONTHLY_DAYS)))
    return r.finish()


def restore(a):
    with zipfile.ZipFile(a.restore) as zf:
        names = [n for n in zf.namelist() if n != MANIFEST_MEMBER]
        top = lambda n: "/".join(n.split("/")[:2]) if n.startswith("deploy_kits/") else n.split("/")[0]
        tops = sorted({top(n) for n in names})
        if a.only:
            tops = [t for t in tops if t.split("/")[-1] == a.only]
            if not tops:
                print("REFUSED: %s is not in %s" % (a.only, a.restore))
                return 2
        clash = [t for t in tops if os.path.exists(os.path.join(a.repo, *t.split("/")))]
        if clash:
            print("REFUSED: these folders already exist: " + ", ".join(clash[:10]))
            return 2
        root = os.path.abspath(a.repo) + os.sep
        for n in names:
            if top(n) not in tops:
                continue
            dest = os.path.join(a.repo, *n.split("/"))
            if not os.path.abspath(dest).startswith(root):
                print("REFUSED: unsafe member %s" % n)
                return 2
            if n.endswith("/"):
                os.makedirs(dest, exist_ok=True)
                continue
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            with zf.open(n) as rd, open(dest, "wb") as w:
                shutil.copyfileobj(rd, w, CHUNK)
    print("RESTORED %d folder(s): %s" % (len(tops), ", ".join(tops[:10])))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=r"D:\dr-manoj-git\drmanoj-clinic-automation")
    ap.add_argument("--tools", default=os.path.dirname(os.path.abspath(__file__)))
    ap.add_argument("--bundle", default=None)
    ap.add_argument("--ssd", default=r"F:\ClinicBackup\DrManojClinic_Automation\kit_archive")
    ap.add_argument("--drive", default=r"H:\My Drive\Clinic_Kit_Archive")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--plan", action="store_true")
    ap.add_argument("--phase2-min-hours", type=float, default=PHASE2_MIN_H)
    ap.add_argument("--restore", default=None)
    ap.add_argument("--only", default=None)
    a = ap.parse_args(argv)
    if a.bundle is None:
        a.bundle = os.path.join(a.tools, "vps_code", "code_nightly.tar.gz")
    if a.restore:
        return restore(a)
    try:
        return run(a)
    except Exception as ex:  # never break the nightly; say it on the day page, keep the last OK date
        prev = read_latest(os.path.join(a.tools, "KIT_ARCHIVE_LATEST.txt"))
        msg = ("KIT ARCHIVE -- %s\nwhen       : %s IST\nSTATE      : FAILED\nlast_ok    : %s\nlast_try   : %s\nerror      : %r\n"
               % (VERSION, now_ist().strftime("%Y-%m-%d %H:%M:%S"), prev["last_ok"] or "never",
                  prev["last_try"] or "never", ex))
        if not a.plan:
            try:
                with open(os.path.join(a.tools, "KIT_ARCHIVE_LATEST.txt"), "w", encoding="utf-8") as f:
                    f.write(msg)
            except OSError:
                pass
        safe_print(msg)
        return 0


if __name__ == "__main__":
    sys.exit(main())
