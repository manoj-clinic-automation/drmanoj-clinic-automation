# -*- coding: utf-8 -*-
"""dth_excel.py -- S1813, NK Pathology, for the lab PC (C:\\ClinicLabAgent). Every 30 minutes (the Windows task ClinicLabDthExcel) it asks the clinic server, signed with this PC's own key,
for the system's DTH Excel of the running month and the one before, and places them read-only in DIR\\<financial year>\\. The desktop shortcuts are named as the staff name theirs: "<the file> - Shortcut".
A file somebody changed or deleted is placed again; a file open in Excel is left and tried the next time.
Once a month it also makes the staff's own blank Excel, a copy of their template in their own folder with their own name, and its shortcut; never over a file that is there, never twice. Writes nothing else."""
import base64
import ctypes
import datetime as dt
import hashlib
import json
import os
import stat
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
DIR = r"G:\DTH SYSTEM EXCEL (READ ONLY)"
STAFF = r"G:\NK PC 2025\DTH PATH STATEMENTS"
TEMPLATE = "DTH PATHOLOGY STATEMENT template 1.xlsx"
STATE = os.path.join(HERE, "dth_excel_state.json")
LOG = os.path.join(HERE, "dth_excel.log")
URL = "/finance/api/lab/dthxl"


def log(t):
    try:
        if os.path.isfile(LOG) and os.path.getsize(LOG) > 200000:
            os.replace(LOG, LOG + ".old")
        with open(LOG, "a", encoding="utf-8") as fh:
            fh.write("%s %s\n" % (dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), t))
    except OSError:
        pass


def sha(p):
    try:
        with open(p, "rb") as fh:
            return hashlib.sha256(fh.read()).hexdigest()
    except OSError:
        return None


def desktop():
    b = ctypes.create_unicode_buffer(260)
    ctypes.windll.shell32.SHGetFolderPathW(None, 0x10, None, 0, b)
    return b.value


def named(target):
    """The staff's own way (his word, 2-Jan 14:51): DTH PATHOLOGY STATEMENT JAN 2027 - Shortcut; the system's: ... JAN 2027 SYSTEM - Shortcut. Last month's stays, as theirs do."""
    return os.path.join(desktop(), os.path.splitext(os.path.basename(target))[0] + " - Shortcut.lnk")


def shortcut(link, target):
    q = lambda s: s.replace("'", "''")                                     # noqa: E731
    s = "$s=(New-Object -ComObject WScript.Shell).CreateShortcut('%s');$s.TargetPath='%s';$s.WorkingDirectory='%s';$s.Save()" % (q(link), q(target), q(os.path.dirname(target)))
    subprocess.run(["powershell", "-NoProfile", "-Command", s], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60, creationflags=0x08000000)
    return os.path.isfile(link)


def place(path, data):
    """True when the file is there with these bytes, read-only; False when it is open in Excel."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".new"
    if os.path.exists(tmp):
        os.chmod(tmp, stat.S_IWRITE)
    with open(tmp, "wb") as fh:
        fh.write(data)
    try:
        if os.path.exists(path):
            os.chmod(path, stat.S_IWRITE)
        os.replace(tmp, path)
    except OSError:
        try:
            os.remove(tmp)
            os.chmod(path, stat.S_IREAD)
        except OSError:
            pass
        return False
    os.chmod(path, stat.S_IREAD)
    return sha(path) == hashlib.sha256(data).hexdigest()


def staff_blank(x, st):
    """The staff's own Excel of the month: their template copied once. A month they began themselves is left alone. Returns the file, for the shortcut."""
    if not x:
        return ""
    d, n = os.path.join(STAFF, os.path.basename(x["dir"])), os.path.basename(x["file"])
    p, (mon, year) = os.path.join(d, n), n[:-5].split()[-2:]
    have = [n] if os.path.isfile(p) else [f for f in (os.listdir(d) if os.path.isdir(d) else []) if f.lower().endswith((".xls", ".xlsx")) and not f.startswith("~") and mon in f.upper() and year[2:] in f.upper().split(mon)[-1]]
    if not have and x["m"] in st["staff"]:                                 # made once; they took it away
        return ""
    if not have:
        t = [os.path.join(a, TEMPLATE) for a in [d] + sorted((os.path.join(STAFF, f) for f in os.listdir(STAFF)), reverse=True) + [STAFF] if os.path.isfile(os.path.join(a, TEMPLATE))]
        if not t:
            raise OSError("the staff's template was not found")
        os.makedirs(d, exist_ok=True)
        with open(t[0], "rb") as a, open(p, "xb") as b:                    # "xb": never over a file
            b.write(a.read())
        os.chmod(p, stat.S_IWRITE)
        log("the staff's blank %s made" % n)
    st["staff"].setdefault(x["m"], n if not have else "theirs: " + have[0])
    return os.path.join(d, have[0]) if have else p


def ask(agent, st):
    have = {k: v["tag"] for k, v in st["files"].items() if sha(v["path"]) == v["sha"]}
    body = json.dumps({"have": have, "state": st.get("say") or {}}).encode("utf-8")
    code, ans, err = agent._post_signed(agent.load_config(), URL, "dthxl", body, timeout=90, max_answer=16 * 1024 * 1024)
    return (None, None, err) if err else (ans.get("months"), ans.get("staff"), None)


def run(agent):
    try:
        with open(STATE, encoding="utf-8") as fh:
            st = json.load(fh)
        st["files"]                                            # noqa: B018 -- the shape
    except (OSError, ValueError, KeyError, TypeError):
        st = {"files": {}}
    st.setdefault("staff", {})
    months, staff, err = ask(agent, st)
    if not months:
        log("not fetched: %s" % err)
        return 1
    note = ""
    for x in months:
        p = os.path.join(DIR, os.path.basename(x["dir"]), os.path.basename(x["file"]))
        if x["b64"]:
            data = base64.b64decode(x["b64"])
            if place(p, data):
                st["files"][x["m"]] = {"path": p, "tag": x["tag"], "sha": hashlib.sha256(data).hexdigest()}
                log("placed %s (%d bytes)" % (os.path.basename(p), len(data)))
            else:
                note = "open in Excel, the newer one waits"
                log("%s is open: tried again next time" % os.path.basename(p))
        else:
            try:
                os.chmod(p, stat.S_IREAD)                                  # somebody took the read-only mark off
            except OSError:
                pass
    own = ""
    try:
        own = staff_blank(staff, st)
        if own and not os.path.isfile(named(own)):
            shortcut(named(own), own)
    except OSError as ex:
        log("the staff's blank: %s" % str(ex)[:160])
    now = st["files"].get(months[0]["m"], {}).get("path") or ""
    link = named(now or "none.xlsx")
    if now and not os.path.isfile(link):
        shortcut(link, now)
    say = {"file": os.path.basename(now), "there": "yes" if now and os.path.isfile(now) else "no", "readonly": "yes" if now and not os.stat(now).st_mode & stat.S_IWRITE else "no",
           "shortcut": "yes" if os.path.isfile(link) else "no", "note": note, "staff": (st["staff"].get(months[0]["m"]) or "not made")[:120], "staff_shortcut": "yes" if own and os.path.isfile(named(own)) else "no"}
    changed = say != st.get("say")
    st["say"] = say
    with open(STATE + ".tmp", "w", encoding="utf-8") as fh:
        json.dump(st, fh)
    os.replace(STATE + ".tmp", STATE)
    if changed:                                                            # the server hears it at once
        ask(agent, st)
    return 0


if __name__ == "__main__":
    try:
        import lab_agent
        sys.exit(run(lab_agent))
    except Exception as ex:                                                # noqa: BLE001
        log("fault: %s: %s" % (type(ex).__name__, str(ex)[:200]))
        sys.exit(1)