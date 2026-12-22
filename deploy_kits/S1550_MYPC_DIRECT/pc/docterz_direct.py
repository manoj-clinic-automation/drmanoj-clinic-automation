# -*- coding: utf-8 -*-
r"""docterz_direct.py -- kit S1550_MYPC_DIRECT (session S755, 22-Dec-2026). PARENT. NEW. Runs on manojz.

THE OWNER, 22-Dec-2026 16:09: "Instead of a regular 2-minute check, is it possible that any consultation report that lands triggers
the export immediately?" and his Yes of 17:07.

A small watcher. Within a few seconds of a Docterz export being saved in D:\Downloads it posts the file straight to the clinic server:
    https://followup.dr-manoj.in/finance/api/reception/report      (the door reception's PC uses, reception_door.py)
Until today his exports went only through Google Drive (docterz_clinical_send.py) and could wait about 20 minutes. THAT ROAD STAYS: the
same file still goes to Drive, and the server counts a file that comes twice once (by its content).
  * a one-day consultation report, a follow-up log or a clinical data report, known BY ITS COLUMNS (docterz_clinical_send's own rules);
  * never a file the server fetch brought here (a name with '_reception_', or an md5 in _server_fetch_state.json);
  * only files saved after this program was first started; nothing is moved, renamed or deleted;
  * the server not reachable: tried again after 15 s, 60 s, 5 min, then every 15 min for six hours; Drive has it meanwhile;
  * it prints counts, days and md5s only -- never a name or a number.
SIGNED, NO PASSWORD: each post is signed (Ed25519) with a key made on this PC on his word: D:\Downloads\margsync\_config\manojz_report_key.txt.
The server holds only the public half, and takes nothing from this key but a report. To end the key: take its line out of reception_keys.txt there.
STARTED by docterz_clinical_send.py on every pass of DOCTERZ_PICKUP.bat (Task Scheduler, every 5 minutes) when it is not running. One copy
only (a lock the system drops if the program dies). It ends by itself when its own file changes, and the next pass starts the new one.
SWITCH: D:\Downloads\DocterzArchive\_direct_OFF.txt (or D:\Downloads\margsync\_off\ALL_OFF.txt): it ends within seconds; Drive goes on.
LOG: D:\Downloads\DocterzArchive\_direct_log.txt   STATE: D:\Downloads\DocterzArchive\_direct_state.json
    python docterz_direct.py --watch    the watcher      python docterz_direct.py --once    one look, then end
"""
import glob
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import docterz_clinical_send as S                              # noqa: E402 -- how a report is known, and the folders

KIT = "S1550"
SERVER = os.environ.get("DOCTERZ_DIRECT_SERVER", "https://followup.dr-manoj.in")
KEY_FILE = os.environ.get("DOCTERZ_DIRECT_KEY", r"D:\Downloads\margsync\_config\manojz_report_key.txt")
OFF = os.path.join(S.ARCHIVE, "_direct_OFF.txt")
STATE = os.path.join(S.ARCHIVE, "_direct_state.json")
LOG = os.path.join(S.ARCHIVE, "_direct_log.txt")
LOCK = os.path.join(S.ARCHIVE, "_direct.lock")
LOOK = 2                                                  # seconds between two looks at the folder
WAITS = (15, 60, 300)                                     # after a failed post; then WAIT_LAST
WAIT_LAST, GIVE_UP = 900, 6 * 3600
KEEP = 400                                                # md5s remembered
CONTEXT = b"clinic-reception-upload-v1\n"

# ---- Ed25519 (RFC 8032), the reception agent's own code, standard library only
_EP = 2 ** 255 - 19
_EL = 2 ** 252 + 27742317777372353535851937790883648493


def _einv(x):
    return pow(x, _EP - 2, _EP)


_ED = -121665 * _einv(121666) % _EP
_EI = pow(2, (_EP - 1) // 4, _EP)


def _eadd(a, b):
    A = (a[1] - a[0]) * (b[1] - b[0]) % _EP
    B = (a[1] + a[0]) * (b[1] + b[0]) % _EP
    C = 2 * a[3] * b[3] * _ED % _EP
    D = 2 * a[2] * b[2] % _EP
    E, F, G, H = B - A, D - C, D + C, B + A
    return (E * F % _EP, G * H % _EP, F * G % _EP, E * H % _EP)


def _emul(s, pt):
    q = (0, 1, 1, 0)
    while s > 0:
        if s & 1:
            q = _eadd(q, pt)
        pt = _eadd(pt, pt)
        s >>= 1
    return q


def _eeq(a, b):
    if (a[0] * b[2] - b[0] * a[2]) % _EP:
        return False
    if (a[1] * b[2] - b[1] * a[2]) % _EP:
        return False
    return True


def _erecover_x(y, sign):
    if y >= _EP:
        return None
    x2 = (y * y - 1) * _einv(_ED * y * y + 1) % _EP
    if x2 == 0:
        return None if sign else 0
    x = pow(x2, (_EP + 3) // 8, _EP)
    if (x * x - x2) % _EP:
        x = x * _EI % _EP
    if (x * x - x2) % _EP:
        return None
    if (x & 1) != sign:
        x = _EP - x
    return x


_EGY = 4 * _einv(5) % _EP
_EGX = _erecover_x(_EGY, 0)
_EG = (_EGX, _EGY, 1, _EGX * _EGY % _EP)


def _ecompress(pt):
    zi = _einv(pt[2])
    x, y = pt[0] * zi % _EP, pt[1] * zi % _EP
    return int.to_bytes(y | ((x & 1) << 255), 32, "little")


def _esecret_expand(secret):
    if len(secret) != 32:
        raise ValueError("an Ed25519 secret is 32 bytes")
    h = hashlib.sha512(secret).digest()
    a = int.from_bytes(h[:32], "little")
    a &= (1 << 254) - 8
    a |= (1 << 254)
    return a, h[32:]


def ed_public(secret):
    a, _ = _esecret_expand(secret)
    return _ecompress(_emul(a, _EG))


def ed_sign(secret, msg):
    a, prefix = _esecret_expand(secret)
    pub = _ecompress(_emul(a, _EG))
    r = int.from_bytes(hashlib.sha512(prefix + msg).digest(), "little") % _EL
    rs = _ecompress(_emul(r, _EG))
    h = int.from_bytes(hashlib.sha512(rs + pub + msg).digest(), "little") % _EL
    s = (r + h * a) % _EL
    return rs + int.to_bytes(s, 32, "little")


# ---------------------------------------------------------------------------------------------------------------------
def say(msg):
    try:
        if os.path.exists(LOG) and os.path.getsize(LOG) > 400000:
            os.replace(LOG, LOG + ".1")
        with open(LOG, "a", encoding="utf-8") as fh:
            fh.write("[%s] direct: %s\n" % (S.stamp(), msg))
    except OSError:
        pass


def off():
    return os.path.exists(OFF) or os.path.exists(S.ALL_OFF)


def load():
    try:
        with open(STATE, "r", encoding="utf-8") as fh:
            st = json.load(fh)
        if isinstance(st, dict) and isinstance(st.get("done"), dict) and st.get("from"):
            return st
    except (OSError, ValueError):
        pass
    st = {"from": time.time(), "done": {}}
    save(st)
    return st


def save(st):
    d = st["done"]
    for k in sorted(d, key=lambda k: d[k].get("at", ""))[:max(0, len(d) - KEEP)]:
        del d[k]
    tmp = STATE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(st, fh, indent=1)
    os.replace(tmp, STATE)


def secret():
    try:
        with open(KEY_FILE, "r", encoding="ascii", errors="replace") as fh:
            hx = fh.read().strip()
        return bytes.fromhex(hx) if re.fullmatch(r"[0-9a-fA-F]{64}", hx) else None
    except OSError:
        return None


def message(kind, ts, name, mtime, body):
    """Exactly the bytes reception_door.upload_message() builds."""
    return (CONTEXT + kind.encode("ascii") + b"\n" + str(ts).encode("ascii") + b"\n" + name.encode("utf-8") + b"\n"
            + str(mtime).encode("ascii") + b"\n" + hashlib.sha256(body).hexdigest().encode("ascii"))


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):                       # a login page is not an answer
        return None


def post(name, mtime, body):
    """(http code or None, the answer's status word, the server's day)."""
    key = secret()
    if key is None:
        return None, "NO_KEY_HERE", ""
    ts = int(time.time())
    sig = ed_sign(key, message("report", ts, name, mtime, body))
    req = urllib.request.Request(SERVER + "/finance/api/reception/report", data=body, method="POST", headers={
        "Content-Type": "application/octet-stream", "User-Agent": "DocterzDirect/%s" % KIT, "X-Rx-Time": str(ts), "X-Rx-Sig": sig.hex(),
        "X-Rx-Name": name, "X-Rx-Mtime": str(mtime)})
    raw = b""
    try:
        with urllib.request.build_opener(_NoRedirect).open(req, timeout=40) as r:
            code, raw = r.status, r.read(65536)
    except urllib.error.HTTPError as ex:
        code = ex.code
        try:
            raw = ex.read(65536)
        except Exception:                                      # noqa: BLE001
            raw = b""
    except Exception as ex:                                    # noqa: BLE001 -- no internet, a time-out, a refused connection
        return None, ex.__class__.__name__, ""
    try:
        a = json.loads(raw.decode("utf-8", errors="replace"))
        return code, str(a.get("status") or "?")[:20], str(a.get("day") or "")[:10]
    except (ValueError, AttributeError):
        return code, "NOT_JSON", ""


def what(raw, base):
    """'clinical' / 'followup' / 'consultation' when this file is his own export and one the server takes; '' = not ours; None = ask again."""
    if "_reception_" in base:
        return ""
    if S.clinical_span(raw) is not None:
        return "clinical"
    fc = S.fu_cons_span(raw)
    if fc is None or fc[0] == "cons_skip":
        return ""
    got = S._fetched_md5s()
    if got is None:
        return None
    return "" if hashlib.md5(raw).hexdigest() in got else fc[0]


def look(st, seen, wait, now=None):
    """One look at the folder. seen: path -> (mtime, size) of the last look; wait: md5 -> [tries, next, first]. How many went."""
    now = now or time.time()
    went, here = 0, {}
    for p in glob.glob(os.path.join(S.DOWNLOADS, "*.csv")):
        try:
            s = os.stat(p)
        except OSError:
            continue
        if s.st_mtime < st["from"] - 1 or not 0 < s.st_size <= S.MAX_BYTES:
            continue
        sig = (s.st_mtime, s.st_size)
        was = seen.get(p)
        here[p] = (sig, was[1] if was and was[0] == sig else None)
        if was is None or was[0] != sig:                       # new, or still being written: the next look
            continue
        md5 = was[1]
        if md5 and (md5 in st["done"] or md5 == "-" or now < (wait.get(md5) or [0, 0])[1]):
            continue
        try:
            with open(p, "rb") as fh:
                raw = fh.read()
        except OSError:                                        # still held by the browser
            continue
        md5 = hashlib.md5(raw).hexdigest()
        if md5 in st["done"]:
            here[p] = (sig, md5)
            continue
        kind = what(raw, os.path.basename(p))
        if kind is None:
            continue
        if kind == "":
            here[p] = (sig, "-")
            continue
        here[p] = (sig, md5)
        name = "%s_manojz_%s.csv" % ({"clinical": "clinical_data_report", "followup": "followup_logs", "consultation": "consultation_report"}[kind], md5[:6])
        code, word, day = post(name, int(s.st_mtime), raw)
        if code == 200 and word in ("TAKEN", "ALREADY") or code in (400, 413):
            st["done"][md5] = {"at": S.stamp(), "kind": kind, "as": word, "day": day}
            save(st)
            wait.pop(md5, None)
            went += word == "TAKEN"
            say("%s: %s%s, md5 %s, %d s after it was saved" % (word, kind, " of " + day if day else "", md5[:8], now - s.st_mtime))
            continue
        w = wait.setdefault(md5, [0, 0, now])
        w[0] += 1
        w[1] = now + (WAITS[w[0] - 1] if w[0] <= len(WAITS) else WAIT_LAST)
        if w[0] == 1 or now - w[2] > GIVE_UP:
            say("not taken yet (%s %s): %s, md5 %s -- Drive carries it meanwhile" % (code or "no answer", word, kind, md5[:8]))
        if now - w[2] > GIVE_UP:
            st["done"][md5] = {"at": S.stamp(), "kind": kind, "as": "LEFT TO DRIVE", "day": ""}
            save(st)
    seen.clear()
    seen.update(here)
    return went


def hold():
    """The lock, held while this program lives; None when another copy has it."""
    fh = open(LOCK, "a+")
    try:
        fh.seek(0)
        if os.name == "nt":
            import msvcrt                                      # noqa: PLC0415
            msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl                                       # noqa: PLC0415
            fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return fh
    except OSError:
        fh.close()
        return None


def mine():
    try:
        return tuple(os.path.getmtime(os.path.join(HERE, n)) for n in ("docterz_direct.py", "docterz_clinical_send.py"))
    except OSError:
        return None


def watch():
    lock = hold()
    if lock is None:
        return 0
    born, st, seen, wait, bad = mine(), load(), {}, {}, 0
    say("watching D:\\Downloads (%s)%s" % (KIT, "" if secret() else " -- NO KEY on this PC, nothing can be sent"))
    while not off() and mine() == born:
        try:
            look(st, seen, wait)
            bad = 0
        except Exception as ex:                                # noqa: BLE001 -- said once, and it goes on
            bad += 1
            if bad == 1:
                say("ERROR %s: %s" % (ex.__class__.__name__, str(ex)[:140]))
        time.sleep(LOOK if bad < 5 else 60)
    say("ended (%s)" % ("switched off" if off() else "its file changed"))
    lock.close()
    return 0


def ensure():
    """Called by docterz_clinical_send.main(): starts the watcher when none is running. Never raises."""
    try:
        if off():
            return "off"
        lock = hold()
        if lock is None:
            return "running"
        lock.close()
        kw = dict(stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True, cwd=HERE)
        if os.name == "nt":
            kw["creationflags"] = 0x08000000 | 0x00000200      # no window, its own group
        else:
            kw["start_new_session"] = True
        subprocess.Popen([sys.executable, "-B", os.path.join(HERE, "docterz_direct.py"), "--watch"], **kw)
        return "started"
    except Exception as ex:                                    # noqa: BLE001
        say("could not start: %s: %s" % (ex.__class__.__name__, str(ex)[:140]))
        return "failed"


if __name__ == "__main__":
    if sys.argv[1:] == ["--watch"]:
        sys.exit(watch())
    if sys.argv[1:] == ["--once"]:
        s_, st_, w_ = {}, load(), {}
        look(st_, s_, w_)
        time.sleep(1)
        print("sent %d" % look(st_, s_, w_))
