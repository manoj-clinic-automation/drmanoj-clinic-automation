#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""pc_kits.py -- kit S450_CLINIC_PCS_TILE (session 290, 02-Oct-2026, D660). PARENT. S451: see the end of this note.

THE OWNER, 02-Oct-2026: "The agent kit you have parked in the Google Drive is a buried location and I think a better
place will be a server and a tile on my portal for all these kits which will be rarely required and the kit should be
self-sufficient to do an install after the Windows reinstall" ... "I log in into my portal in that PC in the browser.
And from there, I, by a very simple click, run and install the agent in that PC." And, on the mock: "looks good to me.
Go ahead with it."

  GET  /finance/pcs                      the page -- one card per clinic PC: is it working, and (when its kit is packed
                                         and rehearsed) one button. THE OWNER ONLY (the medical unit's checker).
  POST /finance/pcs/setup/<pc>           the button: hands the browser ONE small file, ClinicSetup_<PC>.cmd, carrying a
                                         one-time code. Keep, Run -- that is all a person does.
  GET  /finance/api/pc-kit/fetch         the setup file fetches the kit with that code      (part=kit | part=python)
  POST /finance/api/pc-kit/enroll        ...and gives the server that PC's new PUBLIC upload key with it

THE CODE is the only thing that opens the two api paths (they are in finance_app's PUBLIC_PATHS; this module checks the
code itself). It is made when the owner, signed in, presses the button; it names ONE PC; it lasts 60 minutes; only its
SHA-256 is kept on this box. It can fetch that PC's kit -- which holds no secret, no patient and no number -- and enrol
ONE upload key, which can do nothing but post that PC's heartbeat and the two Docterz reports (reception_door.py, S449).

THE KITS are files in the repository clone (deploy_kits/PC_KITS/<pc>/kit.zip, a zip so Windows line endings survive git;
the bundled Python is deploy_kits/PC_KITS/_shared/). A PC whose folder is not there shows no button -- never a button
that cannot work. WHETHER A PC IS WORKING is the same row /finance/health shows, in the same words.

Stdlib + Flask. One small state file beside this module (pc_kit_codes.json, mode 600) and one log (pc_kit_log.txt).

S451 (02-Oct-2026, the same day), two things the first live use found:
  * F-684 -- THE BUTTON REFUSED ITS OWN OWNER. S450 compared the request's Origin header with this server's address and
    refused anything else; on the live box the owner's own press came back 403 (signed in, the medical checker, the
    page itself open). The walk had tested "no Origin" and "another site's Origin" and never the real one behind the
    real front server. Now: a press is refused only when the BROWSER says it came from another site (Sec-Fetch-Site:
    cross-site), or -- from a browser that does not say -- when Origin names another host. Every refusal says WHY on
    the page and in the trail, with what was seen.
  * F-685 -- THE SETUP FILE DID NOT ASK WHICH COMPUTER IT WAS ON. Run on the wrong PC it would have installed the
    reception agent there and replaced the reception PC's key. It now names the computer, stops on the clinic's other
    known PCs, and asks before going on when the name is not the expected one; the enrol door refuses those names too.

S492 (07-Oct-2026): the page also carries 'Other set-ups' -- notes and links for the biometric machine, and the list of
set-ups still to be built. The notes are data in setup_notes.py; this file only imports it under a guard and gives it one
place on the page. No new door, nothing written, the same owner-only gate.

S821 (14-Nov-2026): a PC's card can say how that PC is set up NOW, and how its kit is kept current -- the owner's word,
14-Nov-2026 05:57 IST: the Medical PC's card must say how that PC is set up now, and that its kit keeps itself current.
Two optional keys on an entry of PCS, both plain text and both escaped: `setup_now` (a dated list, shown below the 'Only
a person can do these' list) and `kit_keeps` (one sentence after 'Kit on the server: ...', saying what the nightly
pc_kits_current.py does for that kit). A PC without them renders exactly the bytes it did before. Display only: no new
door, nothing written, the same owner-only gate.

S822 (14-Nov-2026, D972): the server pulls the repository clone this page serves from by itself, every half hour
(cron '# S822_REPO_PULL', /root/deploy/repo_pull_s822.sh, fast-forward only) -- a kit repacked on Dr Manoj's PC by the
nightly pc_kits_current.py reaches this page within half an hour of his publish, with no server line. Only the Medical
PC's `kit_keeps` sentence changes here. Display only.
"""
import datetime as dt
import fcntl
import hashlib
import html
import json
import os
import re
import secrets
import sqlite3
import sys
import time

from flask import Blueprint, Response, jsonify, request, send_file

HERE = os.path.dirname(os.path.abspath(__file__))
KIT_ROOT = os.environ.get("PC_KITS_ROOT", "/root/deploy/repo/deploy_kits/PC_KITS")
CODES_FILE = os.environ.get("PC_KIT_CODES", os.path.join(HERE, "pc_kit_codes.json"))
LOG_FILE = os.environ.get("PC_KIT_LOG", os.path.join(HERE, "pc_kit_log.txt"))
SERVER_URL = os.environ.get("PC_KIT_SERVER_URL", "https://followup.dr-manoj.in")
CODE_MINUTES = 60
RATE_PER_MIN = 30

# One entry per clinic PC. `health` is the key of the row /finance/health already computes for that machine.
# S821, both optional and both plain text (escaped on the page): `setup_now` {"noted": date words, "items": [lines]} is
# how that PC is physically set up today; `kit_keeps` is one sentence on how its kit is kept current. A kit that changes
# a PC's set-up changes these lines in the same kit.
PCS = [
    {"id": "reception", "label": "Reception PC", "what": "Docterz reports · X-rays · Google Drive watch",
     "health": "reception", "file": "ClinicSetup_Reception.cmd", "key_label": "receptionpc", "names": ["RECEPTIONPC"],
     "person": [("drive", "Google Drive — sign in with the clinic account"),
                ("tailscale", "Tailscale — sign in"),
                ("share", "Your read-only view of this PC — the setup window offers it at the end; "
                          "type its password when it asks")],
     "kit_keeps": "Checked every night against this PC's recorded programs; a difference is reported. "
                  "This kit is not repacked by itself."},
    # S460: these two are set up by the kit's own setup_pc.py (Python), which ONLY PUTS BACK WHAT IS NOT THERE.
    # `setup_label` is the plain-letters name the setup file prints; `pyhome` is where that PC keeps its own Python
    # ("" = it has none of its own: the setup file brings one just to run the installer).
    {"id": "medical", "label": "Medical PC (Sanjeevni)", "what": "Marg exports · Marg backups", "health": "watcher",
     "names": ["MEDICAL"], "file": "ClinicSetup_Medical.cmd", "setup_label": "the Medical PC", "pyhome": "D:\\SendToClinic",
     "person": [("marg", "Marg and its data on D:\\MARGERP — the Marg engineer restores it"),
                ("accounts", "The two Windows accounts; the PC signs itself in at power-on"),
                ("drive", "Google Drive — sign in with the clinic account"),
                ("tailscale", "Tailscale — sign in; D: shared as DDrive for your PC"),
                ("token", "token.txt — Claude gives the one line"),
                ("user", "The staff account: double-click ENABLE_AGENT_THIS_ACCOUNT.bat once")],
     "setup_now": {"noted": "14-Nov-2026 (network line 13-Dec-2026)", "items": [
         "Network: the cable (Ethernet); a Wi-Fi dongle is fitted beside it as a spare. Which one is in use now is on the "
         "'up to date' line at the top of this card (S1263, from the PC's own heartbeat).",
         "USB: the Wi-Fi dongle is in a FRONT USB port — the working one of the two front ports. "
         "The pen drive (the agent's backup stick) is in a REAR USB port.",
         "After a reinstall, a repair or a move: put the cable, the dongle and the pen drive back the same way."]},
     "kit_keeps": "Checked every night against the programs this PC actually runs; a changed program is repacked "
                  "into the kit by itself, or the night's report says why not. A new program on that PC joins the kit "
                  "the same way. The new kit shows here within half an hour of your publish."},
    {"id": "manojz", "label": "Dr Manoj’s PC", "what": "Nightly records · follow-up tracker", "health": "pipeline",
     "names": ["MANOJZ"], "file": "ClinicSetup_DrManojPC.cmd", "setup_label": "Dr Manoj's PC", "pyhome": "",
     "person": [("ssd", "The ClinicBackup SSD plugged in, as drive F: — this PC is restored from it"),
                ("python", "Python from python.org, with “Add python.exe to PATH” ticked"),
                ("git", "Git for Windows; then the repository (one line, on the setup window)"),
                ("drive", "Google Drive — the clinic account, as drive H:"),
                ("tailscale", "Tailscale — sign in"),
                ("claude", "The Claude desktop app, with its folders connected again")]},
    {"id": "shavez", "label": "Shavez’s PC", "planned": True},
    # S865 (F-1386 tail a): the lab PC's agent (the NK Pathology chat's S655) runs since 25-Oct; its card reads that agent's
    # own heartbeat file and snapshot index (lab_door.py writes them; read only here). No one-button kit for it yet.
    {"id": "lab", "label": "Pathology lab PC", "what": "Labmate's data to the server every 3 hours · a heartbeat every 5 minutes",
     "health": "labpc",
     "kit_note": "Set up by the lab agent kit: INSTALL_LAB_AGENT.bat on the lab PC (S655). A one-button kit on this page "
                 "is not made yet."},
]
PC_BY_ID = {p["id"]: p for p in PCS}

# S473: the two phones that run MacroDroid. The template (the owner's own export, keys replaced by placeholders) lives in
# the repository under PC_KITS/macrodroid/<id>/; the key goes in at download time, from this box, for the owner only.
PHONES = [
    {"id": "foldphone", "label": "Dr Manoj’s phone (Fold)", "what": "The bank's settlement SMS to the clinic server · 4 macros",
     "file": "MacroDroid_DrManojPhone", "macros": ["SMS to Google Sheet", "Bank SMS to Clinic Server", "Bank SMS 2 (Yes Bank) to Clinic Server", "Clinic setup copy"],
     "keys": [("{{BANK_SMS_KEY}}", "bank_sms")],
     "person": [("macrodroid", "Install MacroDroid from the Play Store; open it once"),
                ("perms", "Allow it to read SMS and to run in the background (battery: unrestricted)"),
                ("import", "Open the downloaded file — MacroDroid imports both macros; switch each on"),
                ("test", "Tap ‘Test’ on ‘Bank SMS to Clinic Server’ once — the server answers 200 on the bank-SMS page"),
                ("setupcopy", "In Chrome on the Fold open https://followup.dr-manoj.in/portal/phone/copy/fold and press Download; import ‘Clinic setup copy’ in "
                              "MacroDroid; that page’s three ticks turn green")],
     "own": ["Clinic setup copy"],
     "also": ["Tailscale (signed in)", "CX File Explorer (the SMB user for this PC)", "The Clinic app (your login)"]},
    {"id": "receptionmobile", "label": "Reception mobile", "what": "Supplier WhatsApp orders · sign-in by the punches · its calls, recordings and loud alerts · 3 macros",
     "file": "MacroDroid_ReceptionMobile", "macros": ["Sanjeevni Whatsapp", "Clinic phone", "Clinic setup copy"],
     "keys": [("{{PHONE_TOKEN}}", "supplier_msg.phone_token")],
     "person": [("macrodroid", "Install MacroDroid from the Play Store; open it once"),
                ("perms", "Allow it to run in the background (battery: unrestricted), to draw over other apps, and its accessibility service"),
                ("import", "Open the downloaded file — MacroDroid imports ‘Sanjeevni Whatsapp’; switch it on"),
                # S1551 (S757, 22-Dec-2026, F-2386): the four lines the card did not have -- lock, WhatsApp Business, MyOperator, the Hindi voice
                ("lock", "Phone settings: Lock screen, Screen lock type, None (with a lock the supplier orders wait)"),
                ("whatsapp", "WhatsApp Business as the only WhatsApp on the phone, signed in with the phone’s own number; chat backup on"),
                ("google", "The phone’s own Google account signed in, contacts sync on"),
                ("myoperator", "The MyOperator app, signed in as Reception Mobile"),
                ("voice", "The Hindi voice: Phone settings, Text-to-speech, install Hindi; then the switch ‘Hindi voice’ on your Reception phone page"),
                # S1550 (S755, 22-Dec-2026): what S1533-S1541 set up on this phone that day
                ("signin", "Make it the reception phone: on your portal open Reception phone and make a code; on the phone, in Chrome, open "
                           "https://followup.dr-manoj.in/portal/phone/setup and enter it"),
                ("record", "In the phone’s own Phone app: call settings, Record calls, all calls automatically"),
                ("clinicphone", "In Chrome on the phone open https://followup.dr-manoj.in/portal/phone/macro : download ‘Clinic phone’, import it in "
                                "MacroDroid, allow Phone, Call logs, Contacts and All files access; that page’s four ticks turn green"),
                ("setupcopy", "In Chrome on the phone open https://followup.dr-manoj.in/portal/phone/copy and press Download; import ‘Clinic setup copy’ in "
                              "MacroDroid; that page’s three ticks turn green")],
     "own": ["Clinic phone", "Clinic setup copy"],
     "also": ["The Clinic app (the shared reception login)", "Callback Tracker (backup)"]},
]
PHONE_BY_ID = {p["id"]: p for p in PHONES}
PHONE_DESK_DB = os.environ.get("PHONE_DESK_DB", "/root/portal/phone_desk.db")   # S1550: read only
PHONE_REC_DB = os.environ.get("PHONE_REC_DB", "/root/portal/phone_rec.db")
PHONES_ROOT = os.environ.get("PHONE_KITS_ROOT", os.path.join(KIT_ROOT, "macrodroid"))
PHONE_COPY_PY = os.environ.get("PHONE_COPY_PY", "/root/portal/phone_copy.py")   # S1551: the portal's module; its card() and restore() alone are used here
_COPY = {}


def _s1551():
    """S1551: phone_copy.py, loaded by its path once; None when it is not there or faulty (the card is then as before it)."""
    if "m" not in _COPY:
        try:
            import importlib.util                              # noqa: PLC0415
            sp = importlib.util.spec_from_file_location("s1551_phone_copy", PHONE_COPY_PY)
            m = importlib.util.module_from_spec(sp)
            sp.loader.exec_module(m)
            _COPY["m"] = m
        except Exception as ex:                                # noqa: BLE001
            print("pc_kits: phone_copy not loaded: %r" % (ex,), file=sys.stderr)
            _COPY["m"] = None
    return _COPY["m"]


def _s1551_card(ph_id):
    """The phone's checked lines, or None (a phone without them, or a fault)."""
    m = _s1551()
    try:
        return m.card(ph_id) if m is not None and ph_id in m.HAND else None
    except Exception as ex:                                    # noqa: BLE001
        print("pc_kits: phone_copy card: %r" % (ex,), file=sys.stderr)
        return None


def _s1551_file(ph_id):
    """The phone's own last copy with the live key in, or None: then the packed file is given, as before."""
    m = _s1551()
    try:
        if m is None or ph_id not in m.HAND:
            return None
        body, missing = m.restore(ph_id, _phone_key)
        return None if missing or not body else body
    except Exception as ex:                                    # noqa: BLE001
        print("pc_kits: phone_copy restore: %r" % (ex,), file=sys.stderr)
        return None

# S492: the other set-ups (the biometric machine first). If setup_notes.py is not there or does not load, the page is
# exactly what it was.
try:
    import setup_notes as _setup_notes
except Exception:                                              # noqa: BLE001
    _setup_notes = None

bp = Blueprint("pc_kits", __name__)
_db = None
_require = None
_health = None
_hits = []


def init(app, db_getter, require_fn, health_fn, url_prefix=""):
    """Mounted at import time from finance_app.py, like every other module here."""
    global _db, _require, _health
    _db, _require, _health = db_getter, require_fn, health_fn
    app.register_blueprint(bp, url_prefix=url_prefix)
    return bp


def _ist_now():
    return dt.datetime.utcnow() + dt.timedelta(hours=5, minutes=30)


def _log(pc, event, who=""):
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as fh:
            fh.write("%s | %s | %s | %s\n" % (_ist_now().strftime("%Y-%m-%d %H:%M:%S"), pc, event, who))
        os.chmod(LOG_FILE, 0o600)
    except OSError:
        pass


def _log_tail(pc, n=3):
    try:
        with open(LOG_FILE, "r", encoding="utf-8") as fh:
            rows = [l.rstrip("\n").split(" | ") for l in fh if (" | %s | " % pc) in l]
        return rows[-n:]
    except OSError:
        return []


# ---------------------------------------------------------------------------------------------------------------------
# the kits on this box
# ---------------------------------------------------------------------------------------------------------------------
def _md5(path):
    h = hashlib.md5()
    with open(path, "rb") as fh:
        for c in iter(lambda: fh.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def kit_info(pc_id):
    """{'kit': path, 'kit_md5', 'python': path, 'python_md5', 'version', 'packed'} or None when the kit is not whole.
    KIT_INFO.txt says what the two files must be; a file that is not what it says makes the kit 'not whole'."""
    try:
        d = os.path.join(KIT_ROOT, pc_id)
        info = {}
        with open(os.path.join(d, "KIT_INFO.txt"), "r", encoding="utf-8") as fh:
            for line in fh:
                if "=" in line and not line.lstrip().startswith("#"):
                    k, v = line.split("=", 1)
                    info[k.strip()] = v.strip()
        kit = os.path.join(d, "kit.zip")
        py = os.path.join(KIT_ROOT, "_shared", info["python_file"])
        if not re.fullmatch(r"[A-Za-z0-9._-]{1,80}", info["python_file"]):
            return None
        if _md5(kit) != info["kit_md5"] or _md5(py) != info["python_md5"]:
            return None
        return {"kit": kit, "kit_md5": info["kit_md5"], "python": py, "python_md5": info["python_md5"],
                "version": info.get("version", ""), "packed": info.get("packed", "")}
    except (OSError, KeyError):
        return None


# ---------------------------------------------------------------------------------------------------------------------
# the one-time codes -- only their SHA-256 is kept
# ---------------------------------------------------------------------------------------------------------------------
class _Codes:
    def __enter__(self):
        self.lock = open(CODES_FILE + ".lock", "a")
        fcntl.flock(self.lock, fcntl.LOCK_EX)
        try:
            with open(CODES_FILE, "r", encoding="utf-8") as fh:
                self.data = json.load(fh)
            if not isinstance(self.data, dict):
                self.data = {}
        except (OSError, ValueError):
            self.data = {}
        now = time.time()
        self.data = {k: v for k, v in self.data.items() if now - float(v.get("at", 0)) < 7 * 86400}
        return self

    def save(self):
        tmp = "%s.%d.tmp" % (CODES_FILE, os.getpid())
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(self.data, fh)
        os.chmod(tmp, 0o600)
        os.replace(tmp, CODES_FILE)

    def __exit__(self, *a):
        fcntl.flock(self.lock, fcntl.LOCK_UN)
        self.lock.close()
        return False


def _h(code):
    return hashlib.sha256(("pc-kit-code-v1:" + str(code)).encode("utf-8")).hexdigest()


def mint(pc_id, who):
    code = secrets.token_urlsafe(24)
    with _Codes() as c:
        c.data[_h(code)] = {"pc": pc_id, "at": time.time(), "by": who, "fetched": 0, "enrolled": ""}
        c.save()
    return code


def _code_row(codes, code):
    """The live row for a presented code, or None (unknown, or older than CODE_MINUTES)."""
    if not re.fullmatch(r"[A-Za-z0-9_-]{20,64}", str(code or "")):
        return None
    row = codes.data.get(_h(code))
    if not row or time.time() - float(row.get("at", 0)) > CODE_MINUTES * 60:
        return None
    return row


def _rate_ok():
    now = time.time()
    while _hits and now - _hits[0] > 60:
        _hits.pop(0)
    if len(_hits) >= RATE_PER_MIN:
        return False
    _hits.append(now)
    return True


def _no(message, code=401):
    return jsonify(ok=False, message=message), code


# ---------------------------------------------------------------------------------------------------------------------
# the two doors the setup file uses
# ---------------------------------------------------------------------------------------------------------------------
@bp.route("/finance/api/pc-kit/fetch", methods=["GET"])
def api_pc_kit_fetch():
    if not _rate_ok():
        return _no("too many requests in a minute", 429)
    part = request.args.get("part", "kit")
    if part not in ("kit", "python"):
        return _no("no such part", 404)
    with _Codes() as c:
        row = _code_row(c, request.headers.get("X-Kit-Code"))
        if not row:
            return _no("this code is not known or is more than %d minutes old -- press the button on the "
                       "Clinic PCs page again" % CODE_MINUTES)
        pc = row["pc"]
        info = kit_info(pc)
        if not info:
            return _no("the kit for this PC is not whole on the server", 503)
        row["fetched"] = int(row.get("fetched", 0)) + 1
        c.save()
    _log(pc, "the %s was fetched" % ("kit" if part == "kit" else "Python part"), request.headers.get("X-Real-IP", ""))
    r = send_file(info["kit"] if part == "kit" else info["python"], mimetype="application/zip")
    r.headers["Content-Disposition"] = 'attachment; filename="%s"' % ("kit.zip" if part == "kit" else "pyportable.zip")
    r.headers["Cache-Control"] = "no-store"
    return r


@bp.route("/finance/api/pc-kit/enroll", methods=["POST"])
def api_pc_kit_enroll():
    if not _rate_ok():
        return _no("too many requests in a minute", 429)
    if (request.content_length or 0) > 4096:
        return _no("too big", 413)
    j = request.get_json(silent=True) or {}
    key = str(j.get("pc_key") or "").strip().lower()
    rd = sys.modules.get("reception_door")
    if rd is None:
        return _no("the reception door is not installed on this server", 503)
    if not re.fullmatch(r"[0-9a-f]{64}", key) or rd._edecompress(bytes.fromhex(key)) is None:
        return _no("that is not a public key", 400)
    with _Codes() as c:
        row = _code_row(c, request.headers.get("X-Kit-Code"))
        if not row:
            return _no("this code is not known or is more than %d minutes old -- press the button on the "
                       "Clinic PCs page again" % CODE_MINUTES)
        pc = PC_BY_ID.get(row["pc"]) or {}
        if not pc.get("key_label"):
            return _no("this PC has no upload key to enrol", 400)
        comp = str(j.get("computer") or "").strip().upper()
        if comp and any(comp in (o.get("names") or []) for o in PCS if o["id"] != row["pc"]):
            _log(row["pc"], "enrolment REFUSED: the computer says it is %s, another clinic PC" % re.sub(r"[^A-Z0-9_-]", "", comp)[:20])
            return _no("this computer is %s, one of the clinic's other PCs -- its key is not enrolled as the %s"
                       % (re.sub(r"[^A-Z0-9_-]", "", comp)[:20], pc.get("label")), 400)
        if row.get("enrolled") and row["enrolled"] != key:
            return _no("this code has already enrolled a key")
        label = pc["key_label"]
        try:
            with open(rd.KEYS_FILE, "r", encoding="utf-8") as fh:
                lines = fh.read().splitlines()
        except OSError:
            lines = ["# reception_keys.txt -- PUBLIC keys that may post to /finance/api/reception/*."]
        keep, had = [], False
        for line in lines:
            parts = line.split(None, 1)
            is_key = bool(parts) and re.fullmatch(r"[0-9a-fA-F]{64}", parts[0])
            if is_key and len(parts) > 1 and parts[1].strip().startswith(label):
                if parts[0].lower() == key:
                    had = True
                    keep.append(line)
                continue                     # this PC's earlier key: its secret went with the old Windows
            keep.append(line)
        if not had:
            keep.append("%s  %s (enrolled from the Clinic PCs page %s IST, button pressed by %s)" % (
                key, label, _ist_now().strftime("%d-%b-%Y %H:%M"), re.sub(r"[^A-Za-z0-9_.-]", "", str(row.get("by")))[:40]))
            tmp = "%s.%d.tmp" % (rd.KEYS_FILE, os.getpid())
            try:
                if os.path.exists(rd.KEYS_FILE):
                    with open(rd.KEYS_FILE, "rb") as a, open(rd.KEYS_FILE + ".prev", "wb") as b:
                        b.write(a.read())
                with open(tmp, "w", encoding="utf-8") as fh:
                    fh.write("\n".join(keep) + "\n")
                os.chmod(tmp, 0o644)
                os.replace(tmp, rd.KEYS_FILE)
            except OSError as ex:
                return _no("could not write the key file: %s" % str(ex)[:120], 500)
        row["enrolled"] = key
        c.save()
    _log(row["pc"], "this PC's upload key was %s" % ("already enrolled" if had else "ENROLLED"),
         str(j.get("computer") or "")[:40])
    return jsonify(ok=True, already=had), 200


# ---------------------------------------------------------------------------------------------------------------------
# the setup file
# ---------------------------------------------------------------------------------------------------------------------
SETUP_RECEPTION = r'''@echo off
setlocal
title Clinic PCs - setting up the Reception PC
set "CODE=__CODE__"
set "SRV=__SRV__"
set "KITMD5=__KITMD5__"
set "PYMD5=__PYMD5__"
set "ROOT=C:\ClinicAgent"
set "W=%TEMP%\ClinicSetup_%RANDOM%%RANDOM%"
echo.
echo   Setting up the Reception PC ...
echo.
REM  F-685: say which computer this is, stop on the clinic's other PCs, ask when the name is not the expected one
set "PCNAME=%COMPUTERNAME%"
for %%N in (__OTHERS__) do if /i "%PCNAME%"=="%%N" set "WHY=this computer is %PCNAME%, one of the clinic's other PCs. This file sets up the Reception PC only" & goto :stop
echo   This computer is %PCNAME%.
if /i "%PCNAME%"=="__EXPECT__" goto :go
echo   It is not named __EXPECT__ - after a Windows reinstall that is normal.
choice /c YN /n /m "   Set up THIS computer as the Reception PC?  Y = yes, N = stop : "
if errorlevel 2 set "WHY=this computer was not confirmed as the Reception PC" & goto :stop
:go
echo.
mkdir "%W%\kit" 2>nul
if not exist "%W%\kit\" set "WHY=could not make a working folder in %TEMP%" & goto :stop
where curl.exe >nul 2>&1
if errorlevel 1 set "WHY=this Windows has no curl.exe - it needs Windows 10 (2018 or later)" & goto :stop
where tar.exe >nul 2>&1
if errorlevel 1 set "WHY=this Windows has no tar.exe - it needs Windows 10 (2018 or later)" & goto :stop

<nul set /p "=   1 of 6  fetching the kit from the clinic server      "
curl.exe -fsS -m 600 -H "X-Kit-Code: %CODE%" -o "%W%\kit.zip" "%SRV%/finance/api/pc-kit/fetch?part=kit"
if errorlevel 1 set "WHY=the server did not hand over the kit. The button's code lasts 60 minutes - press the button on the Clinic PCs page again" & goto :failed
if exist "%ROOT%\pyportable\python.exe" goto :fetched
curl.exe -fsS -m 900 -H "X-Kit-Code: %CODE%" -o "%W%\pyportable.zip" "%SRV%/finance/api/pc-kit/fetch?part=python"
if errorlevel 1 set "WHY=the server did not hand over the Python part" & goto :failed
:fetched
echo ok

<nul set /p "=   2 of 6  checking every file                          "
call :md5of "%W%\kit.zip"
if /i not "%GOT%"=="%KITMD5%" set "WHY=the kit that arrived is not the kit the server holds" & goto :failed
if not exist "%W%\pyportable.zip" goto :unpack
call :md5of "%W%\pyportable.zip"
if /i not "%GOT%"=="%PYMD5%" set "WHY=the Python part that arrived is not the one the server holds" & goto :failed
:unpack
tar.exe -xf "%W%\kit.zip" -C "%W%\kit"
if errorlevel 1 set "WHY=the kit could not be unpacked" & goto :failed
if not exist "%W%\kit\INSTALL_RECEPTION_AGENT.bat" set "WHY=the kit has no installer in it" & goto :failed
if exist "%W%\pyportable.zip" move /y "%W%\pyportable.zip" "%W%\kit\pyportable.zip" >nul
echo ok

<nul set /p "=   3 of 6  its own Python, the agent, the guard         "
REM  the installer keeps its own log beside itself; its console output goes nowhere, so the agent it starts
REM  inherits no open file of ours
call "%W%\kit\INSTALL_RECEPTION_AGENT.bat" >nul 2>&1 <nul
set "ILOG=%W%\kit\install_log.txt"
findstr /c:"DONE. The agent is running" "%ILOG%" >nul 2>&1
if errorlevel 1 set "WHY=the installer did not finish - what it printed is above this line" & set "SHOWLOG=1" & goto :failed
echo ok
copy /y "%W%\kit\share_setup.cmd" "%ROOT%\share_setup.cmd" >nul 2>&1

<nul set /p "=   4 of 6  Chrome's download folder                     "
findstr /r /c:"^Chrome .*: SET to" /c:"^Chrome .*: already set" "%ILOG%" >nul 2>&1
if errorlevel 1 (echo later - Chrome is open or not opened yet; the agent sets it by itself) else (echo ok)

<nul set /p "=   5 of 6  start at every logon                         "
if exist "%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\ClinicAgent.cmd" (echo ok) else (echo MISSING)

<nul set /p "=   6 of 6  first report to the server                   "
"%ROOT%\pyportable\python.exe" "%ROOT%\reception_agent.py" --enroll "%CODE%" > "%W%\enroll_out.txt" 2>&1
if errorlevel 1 goto :noenroll
echo ok
goto :done
:noenroll
echo NOT YET
echo.
type "%W%\enroll_out.txt"
echo   The agent is installed and running; only its direct road to the server is not open.
echo   Press the button on the Clinic PCs page again and run the new file - it is safe to run twice.

:done
echo.
echo   DONE.  The agent is running on this PC and starts by itself at every logon.
echo.
echo   Only a person can do these, once (the Clinic PCs page ticks each as this PC reports it):
echo     - Google Drive: sign in with the clinic account
echo     - Tailscale: sign in
REM  asked of the registry: without administrator rights "net share ReceptionC" fails even when the share is there
reg query "HKLM\SYSTEM\CurrentControlSet\Services\LanmanServer\Shares" /v ReceptionC >nul 2>&1
if not errorlevel 1 goto :cleanup
echo     - your read-only view of this PC, for your phone and your own PC
echo.
choice /c YN /n /m "   Set up that read-only view now? It asks for Yes, then a password twice.  Y = now, N = later : "
if errorlevel 2 goto :cleanup
powershell -NoProfile -Command "Start-Process cmd -Verb RunAs -ArgumentList '/k %ROOT%\share_setup.cmd'"

:cleanup
rd /s /q "%W%" >nul 2>&1
echo.
echo   You can close this window.
echo.
pause >nul
endlocal
exit /b 0

:md5of
set "GOT="
for /f "skip=1 tokens=* delims=" %%H in ('certutil -hashfile "%~1" MD5 2^>nul') do if not defined GOT set "GOT=%%H"
set "GOT=%GOT: =%"
exit /b 0

:failed
echo FAILED
:stop
echo.
if defined SHOWLOG type "%ILOG%"
echo.
echo   STOP: %WHY%.
echo   Nothing else was changed. Tell Claude what this window says.
echo.
pause >nul
endlocal
exit /b 1
'''
SETUP_PYKIT = r'''@echo off
setlocal
title Clinic PCs - setting up __LABEL__
set "CODE=__CODE__"
set "SRV=__SRV__"
set "KITMD5=__KITMD5__"
set "PYMD5=__PYMD5__"
set "PYHOME=__PYHOME__"
set "W=%TEMP%\ClinicSetup_%RANDOM%%RANDOM%"
echo.
echo   Setting up __LABEL__ ...
echo.
REM  F-685: say which computer this is, stop on the clinic's other PCs, ask when the name is not the expected one
set "PCNAME=%COMPUTERNAME%"
for %%N in (__OTHERS__) do if /i "%PCNAME%"=="%%N" set "WHY=this computer is %PCNAME%, one of the clinic's other PCs. This file sets up __LABEL__ only" & goto :stop
echo   This computer is %PCNAME%.
if /i "%PCNAME%"=="__EXPECT__" goto :go
echo   It is not named __EXPECT__ - after a Windows reinstall that is normal.
choice /c YN /n /m "   Set up THIS computer as __LABEL__?  Y = yes, N = stop : "
if errorlevel 2 set "WHY=this computer was not confirmed as __LABEL__" & goto :stop
:go
echo.
mkdir "%W%\kit" 2>nul
if not exist "%W%\kit\" set "WHY=could not make a working folder in %TEMP%" & goto :stop
where curl.exe >nul 2>&1
if errorlevel 1 set "WHY=this Windows has no curl.exe - it needs Windows 10 (2018 or later)" & goto :stop
where tar.exe >nul 2>&1
if errorlevel 1 set "WHY=this Windows has no tar.exe - it needs Windows 10 (2018 or later)" & goto :stop

<nul set /p "=   fetching the kit from the clinic server      "
curl.exe -fsS -m 600 -H "X-Kit-Code: %CODE%" -o "%W%\kit.zip" "%SRV%/finance/api/pc-kit/fetch?part=kit"
if errorlevel 1 set "WHY=the server did not hand over the kit. The button's code lasts 60 minutes - press the button on the Clinic PCs page again" & goto :failed
set "PY="
if defined PYHOME if exist "%PYHOME%\pyportable\python.exe" set "PY=%PYHOME%\pyportable\python.exe"
if defined PY goto :fetched
curl.exe -fsS -m 900 -H "X-Kit-Code: %CODE%" -o "%W%\pyportable.zip" "%SRV%/finance/api/pc-kit/fetch?part=python"
if errorlevel 1 set "WHY=the server did not hand over the Python part" & goto :failed
:fetched
echo ok

<nul set /p "=   checking every file                          "
call :md5of "%W%\kit.zip"
if /i not "%GOT%"=="%KITMD5%" set "WHY=the kit that arrived is not the kit the server holds" & goto :failed
if not exist "%W%\pyportable.zip" goto :unpack
call :md5of "%W%\pyportable.zip"
if /i not "%GOT%"=="%PYMD5%" set "WHY=the Python part that arrived is not the one the server holds" & goto :failed
:unpack
tar.exe -xf "%W%\kit.zip" -C "%W%\kit"
if errorlevel 1 set "WHY=the kit could not be unpacked" & goto :failed
if not exist "%W%\kit\setup_pc.py" set "WHY=the kit has no installer in it" & goto :failed
if defined PY goto :checked
tar.exe -xf "%W%\pyportable.zip" -C "%W%"
if errorlevel 1 set "WHY=the Python part could not be unpacked" & goto :failed
set "PY=%W%\pyportable\python.exe"
if not exist "%PY%" set "WHY=the Python part has no python.exe in it" & goto :failed
:checked
echo ok
echo.

REM  the kit's own installer does the rest and says each step; it only puts back what is not there
"%PY%" -B "%W%\kit\setup_pc.py" --kit "%W%\kit" --pyzip "%W%\pyportable.zip" --log "%W%\install_log.txt"
if errorlevel 1 goto :ended

:ended
rd /s /q "%W%" >nul 2>&1
echo.
echo   You can close this window.
echo.
pause >nul
endlocal
exit /b 0

:md5of
set "GOT="
for /f "skip=1 tokens=* delims=" %%H in ('certutil -hashfile "%~1" MD5 2^>nul') do if not defined GOT set "GOT=%%H"
set "GOT=%GOT: =%"
exit /b 0

:failed
echo FAILED
:stop
echo.
echo   STOP: %WHY%.
echo   Nothing else was changed. Tell Claude what this window says.
echo.
rd /s /q "%W%" >nul 2>&1
pause >nul
endlocal
exit /b 1
'''
SETUPS = {"reception": SETUP_RECEPTION, "medical": SETUP_PYKIT, "manojz": SETUP_PYKIT}


def setup_file(pc_id, code, info):
    pc = PC_BY_ID[pc_id]
    others = " ".join(n for o in PCS if o["id"] != pc_id for n in (o.get("names") or []))
    text = SETUPS[pc_id].replace("__CODE__", code).replace("__SRV__", SERVER_URL) \
        .replace("__KITMD5__", info["kit_md5"]).replace("__PYMD5__", info["python_md5"]) \
        .replace("__OTHERS__", others).replace("__EXPECT__", (pc.get("names") or [""])[0]) \
        .replace("__LABEL__", pc.get("setup_label") or "this PC").replace("__PYHOME__", pc.get("pyhome") or "")
    return text.replace("\r\n", "\n").replace("\n", "\r\n").encode("ascii")


def _seen(v):
    """A header as it may be written into the trail: short, and nothing but address characters."""
    return re.sub(r"[^A-Za-z0-9.:/_-]", "?", str(v or "-"))[:80]


def _cross_site():
    """None when the press came from this site's own page; else a short reason (F-684).
    The browser's own word (Sec-Fetch-Site) decides when it is there. Origin is only asked of a browser that does not
    send it, and then only its HOST is compared -- with this server's name and with the name the request came to."""
    sfs = (request.headers.get("Sec-Fetch-Site") or "").strip().lower()
    if sfs:
        return None if sfs in ("same-origin", "same-site", "none") else "the browser says %s" % sfs[:20]
    origin = (request.headers.get("Origin") or "").strip()
    if not origin or origin == "null":
        return None
    host = re.sub(r"^[a-z]+://", "", origin.lower()).split("/")[0].split(":")[0]
    mine = {re.sub(r"^[a-z]+://", "", SERVER_URL.lower()).split("/")[0].split(":")[0],
            (request.host or "").split(":")[0].lower(), "127.0.0.1", "localhost"}
    return None if host in mine else "it came from %s" % re.sub(r"[^a-z0-9.-]", "", host)[:60]


def phone_template(ph_id):
    """S473: the phone's template file, when it is there and KIT_INFO.txt says it is whole. None otherwise."""
    try:
        d = os.path.join(PHONES_ROOT, ph_id)
        info = {}
        with open(os.path.join(d, "KIT_INFO.txt"), "r", encoding="utf-8") as fh:
            for line in fh:
                if "=" in line and not line.lstrip().startswith("#"):
                    k, v = line.split("=", 1)
                    info[k.strip()] = v.strip()
        tpl = os.path.join(d, "macros.template.mdr")
        if _md5(tpl) != info.get("template_md5"):
            return None
        return {"path": tpl, "template_md5": info["template_md5"], "version": info.get("version", ""), "packed": info.get("packed", "")}
    except (OSError, KeyError):
        return None


def _phone_key(which):
    """S473: the live value a placeholder stands for -- read on this box at download time, never stored in the kit."""
    if which == "bank_sms":
        bs = sys.modules.get("bank_sms")
        try:
            return (bs._key() if bs is not None else "") or ""
        except Exception:                                      # noqa: BLE001
            return ""
    try:
        r = _db().execute("SELECT value FROM setting WHERE key=?", (which,)).fetchone()
        return (r[0] if r else "") or ""
    except Exception:                                          # noqa: BLE001
        return ""


def phone_file(ph, info):
    """S473: the template with the live keys put in. Returns (bytes, missing) -- missing names a key this box could not read."""
    with open(info["path"], "r", encoding="utf-8") as fh:
        text = fh.read()
    missing = []
    for placeholder, which in ph["keys"]:
        val = _phone_key(which)
        if not val:
            missing.append(which)
            continue
        text = text.replace(placeholder, json.dumps(val)[1:-1])
    return text.encode("utf-8"), missing


def _s1550_kv(path, sql):
    """One value from the portal's own store of the reception phone, read only; '' when it is not there or cannot be read."""
    try:
        con = sqlite3.connect("file:%s?mode=ro" % path, uri=True, timeout=2)
        try:
            r = con.execute(sql).fetchone()
        finally:
            con.close()
        return str(r[0] or "") if r else ""
    except sqlite3.Error:
        return ""


def _s1550_reception():
    """The reception phone's sign-in and its 'Clinic phone' macro, as the server knows them this minute (S1533, S1541)."""
    set_at = _s1550_kv(PHONE_DESK_DB, "SELECT set_at FROM device WHERE removed_at='' ORDER BY set_at DESC LIMIT 1")
    seen = _s1550_kv(PHONE_REC_DB, "SELECT v FROM kv WHERE k='md_seen'")
    return "Sign-in: %s · ‘Clinic phone’: %s" % (
        "this phone set up %s" % _when(set_at) if set_at else "no phone is set up as the reception phone",
        "last heard %s" % _when(seen) if seen else "not heard yet")


def _phone_heard(ph_id):
    """S473: what this box last heard from the phone, in the owner's words (its own records; never a number)."""
    try:
        con = _db()
        if ph_id == "foldphone":
            r = con.execute("SELECT MAX(received_at) FROM bank_sms_settlement").fetchone()
            y = con.execute("SELECT MAX(received_at) FROM bank_sms_yes").fetchone()
            a, b = (r[0] if r else None), (y[0] if y else None)
            return ("last bank SMS received %s%s" % (_when(a), (" · last Yes Bank SMS %s" % _when(b)) if b else "")) if a else "no bank SMS has reached the server yet"
        if ph_id == "receptionmobile":
            r = con.execute("SELECT value FROM setting WHERE key='supplier_msg.phone_last'").fetchone()
            if r and r[0]:
                at, _sp, code = str(r[0]).partition(" ")
                return "last asked the order queue %s (%s)" % (_when(at.replace("T", " ")), "answered" if code == "200" else "refused: wrong token")
            return "the phone has not asked the order queue yet"
    except Exception:                                          # noqa: BLE001
        pass
    return "its record could not be read"


@bp.route("/finance/pcs/phone/<ph_id>", methods=["POST"])
def pcs_phone(ph_id):
    """S473: the owner's press -> MacroDroid_<phone>_<date>.mdr with the live key in. Same gate and same cross-site check as a PC."""
    u, err = _require("checker")
    if err:
        return _page("Clinic PCs & phones", _denied()), 403
    why = _cross_site()
    if why:
        _log("phone:" + (ph_id if ph_id in PHONE_BY_ID else "?"), "a press was REFUSED: %s [origin=%s host=%s]" % (
            why, _seen(request.headers.get("Origin")), _seen(request.host)), u.get("user") or "")
        return _page("Clinic PCs & phones", "<h1>Clinic PCs & phones</h1><div class=pc><div class=pcn>Not taken</div><p class=what>The "
                     "press did not come from this page (%s). Open the Clinic PCs tile from your portal and press "
                     "the button there.</p></div>" % html.escape(why)), 403
    ph = PHONE_BY_ID.get(ph_id)
    info = phone_template(ph_id) if ph else None
    if not info:
        return _page("Clinic PCs & phones", "<div class=pc><div class=pcn>No kit</div><p class=what>This phone's macros are not on the "
                     "server yet, so there is nothing to set it up with.</p></div>"), 404
    own = _s1551_file(ph_id)
    body, missing = (own, []) if own else phone_file(ph, info)
    if missing:
        _log("phone:" + ph_id, "the file was NOT made: this box could not read %s" % ", ".join(missing), u.get("user") or "")
        return _page("Clinic PCs & phones", "<div class=pc><div class=pcn>Not made</div><p class=what>This box could not read the key "
                     "the macros need (%s), so no file was made. Tell the assistant.</p></div>" % html.escape(", ".join(missing))), 503
    _log("phone:" + ph_id, "the MacroDroid file was made (%s)" % ("the phone's own last copy" if own else "template %s" % info["template_md5"][:8]), u.get("user") or "")
    r = Response(body, mimetype="application/octet-stream")
    r.headers["Content-Disposition"] = 'attachment; filename="%s_%s.mdr"' % (ph["file"], _ist_now().strftime("%Y%m%d"))
    r.headers["Cache-Control"] = "no-store"
    return r


@bp.route("/finance/pcs/setup/<pc_id>", methods=["POST"])
def pcs_setup(pc_id):
    u, err = _require("checker")
    if err:
        return _page("Clinic PCs", _denied()), 403
    why = _cross_site()
    if why:
        _log(pc_id if pc_id in PC_BY_ID else "?", "a press was REFUSED: %s [origin=%s host=%s]" % (
            why, _seen(request.headers.get("Origin")), _seen(request.host)), u.get("user") or "")
        return _page("Clinic PCs", "<h1>Clinic PCs</h1><div class=pc><div class=pcn>Not taken</div><p class=what>The "
                     "press did not come from this page (%s). Open the Clinic PCs tile from your portal and press "
                     "the button there.</p></div>" % html.escape(why)), 403
    pc = PC_BY_ID.get(pc_id)
    info = kit_info(pc_id) if pc and pc_id in SETUPS else None
    if not info:
        return _page("Clinic PCs", "<div class=pc><div class=pcn>No kit</div><p class=what>This PC's kit is not on the "
                     "server yet, so there is nothing to set it up with.</p></div>"), 404
    code = mint(pc_id, u.get("user") or "")
    _log(pc_id, "the setup file was made", u.get("user") or "")
    r = Response(setup_file(pc_id, code, info), mimetype="application/octet-stream")
    r.headers["Content-Disposition"] = 'attachment; filename="%s"' % pc["file"]
    r.headers["Cache-Control"] = "no-store"
    return r


# ---------------------------------------------------------------------------------------------------------------------
# the page
# ---------------------------------------------------------------------------------------------------------------------
_CSS = """
:root{--bg:#0f2233;--card:#16324a;--ink:#eaf2fa;--muted:#9fb6cc;--blue:#3b82f6;--line:#274b66}
*{box-sizing:border-box}
body{margin:0;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Arial,sans-serif;background:var(--bg);
 color:var(--ink);line-height:1.45}
.wrap{max-width:720px;margin:0 auto;padding:18px 16px 44px}
h1{font-size:19px;margin:6px 0 2px;color:#fff}
.sub{font-size:13px;color:var(--muted);margin:0 0 16px}
.pc{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:14px;margin:0 0 12px}
.row{display:flex;justify-content:space-between;align-items:flex-start;gap:10px;flex-wrap:wrap}
.pcn{font-size:16px;font-weight:650;color:#fff}
.st{font-size:12px;border-radius:999px;padding:3px 10px;font-weight:650;white-space:nowrap}
.st.ok{background:rgba(34,197,94,.16);color:#86efac}.st.bad{background:rgba(239,68,68,.2);color:#fca5a5}
.st.warn{background:rgba(245,158,11,.2);color:#fcd34d}.st.info{background:rgba(91,113,132,.3);color:#c5d3e0}
.what{font-size:12.5px;color:var(--muted);margin:4px 0 0}
.said{font-size:13px;color:#d5e2ee;margin:8px 0 0}
button{appearance:none;margin-top:12px;background:var(--blue);color:#fff;font:650 15px/1 inherit;border-radius:10px;
 padding:12px 16px;border:0;cursor:pointer}
button:focus-visible{outline:2px solid #fff;outline-offset:2px}
.todo{margin:12px 0 0;padding:10px 12px;border-radius:10px;background:#10293d;border:1px dashed var(--line);
 font-size:12.5px;color:#c9d8e6}
.todo b{color:#fff}.todo ul{list-style:none;margin:6px 0 0;padding:0}.todo li{margin:4px 0;padding-left:22px;position:relative}
.todo li:before{content:"\\25CB";position:absolute;left:2px;color:var(--muted)}
.todo li.y:before{content:"\\2713";color:#86efac}
.kit{font-size:11.5px;color:var(--muted);margin:10px 0 0}
.how{font-size:12.5px;color:var(--muted);margin:18px 2px 0}
a{color:#93c5fd}
"""
# S821: the 'How this PC is set up now' block has its OWN class (.now belongs to setup_notes.py on this same page). This
# CSS is added to the page only when a card shows the block, so a page without one is the page it was.
_CSS_SETNOW = (".setnow{margin:12px 0 0;padding:10px 12px;border-radius:10px;background:#10293d;border:1px solid var(--line);"
               "font-size:12.5px;color:#c9d8e6}.setnow b{color:#fff}.setnow ul{margin:6px 0 0;padding-left:18px}"
               ".setnow li{margin:4px 0;overflow-wrap:anywhere}"
               ".setnow small{display:block;margin:6px 0 0;font-size:11.5px;color:var(--muted)}\n")


def _setup_now_html(pc):
    """S821: the card's 'How this PC is set up now' block, or "" when the PC has no `setup_now`. Plain text only: every
    string goes through html.escape."""
    try:
        sn = pc.get("setup_now")
        if not sn:
            return ""
        items = [str(x) for x in sn["items"] if str(x).strip()]
        if not items:
            return ""
        return ("<div class=setnow><b>How this PC is set up now</b><ul>%s</ul><small>Noted %s.</small></div>"
                % ("".join("<li>%s</li>" % html.escape(x) for x in items), html.escape(str(sn["noted"]))))
    except Exception:                                          # noqa: BLE001 -- the page never dies of a note
        return ""


def _page(title, body, refresh=False, css=""):
    return ("<!doctype html><html lang=en><head><meta charset=utf-8>"
            "<meta name=viewport content='width=device-width,initial-scale=1'>%s"
            "<title>%s</title><style>%s</style></head><body><div class=wrap>%s</div></body></html>"
            % ("<meta http-equiv=refresh content=60>" if refresh else "", html.escape(title), _CSS + css, body))


def _denied():
    return ("<h1>Clinic PCs</h1><div class=pc><div class=pcn>Not permitted</div><p class=what>This page sets up the "
            "clinic's computers. It is open to Dr Manoj's login only.</p></div>")


_WORD = {"ok": "Working", "warn": "Needs a look", "bad": "Not working", "info": "Off or not heard"}   # S868: was "No report"


def _s868_state(pc_id, state, detail):
    """S868 (the owner, 18-Nov: the reception PC said "No report" though heard 2 minutes ago): the health page gives the
    reception PC an information row; heard within 20 minutes is Working."""
    if pc_id == "reception" and state == "info":
        m = re.search(r"heard (\d+) minute", detail or "")
        if m and int(m.group(1)) <= 20:
            return "ok"
    return state


def _when(stamp):
    """'2026-10-02 13:05:10' -> '02-Oct 13:05' (the owner's way of writing a date)."""
    try:
        return dt.datetime.strptime(stamp[:16], "%Y-%m-%d %H:%M").strftime("%d-%b %H:%M")
    except ValueError:
        return stamp[:16]


LAB_BEAT = os.environ.get("LAB_BEAT", "/root/labdata/lab_heartbeat.json")                     # S865: lab_door.py's own files
LAB_INDEX = os.environ.get("LAB_SNAP_INDEX", "/root/labdata/incoming/snapshots.json")        # read only here
LAB_HEARD_MIN = 20              # a heartbeat every 5 minutes: heard within 20 = working
LAB_SILENT_WARN_MIN = 60        # review 1: silent this long while the lab is open = a look
LAB_SILENT_BAD_H = 3            # ... and 3 hours = not working (lab_door.health_row's own rule)
LAB_OFF_HOURS = 26              # outside opening hours, up to 26 hours unheard is 'off', not a fault
LAB_SNAP_HOURS = 26             # lab_door.health_row's own rule: no snapshot for 26 hours = a look (no morning false alarm)


_S868_ATT = (("the agent is SWITCHED OFF", "its agent is switched off"), ("Google Drive is NOT running", "Google Drive is not running"),
             ("My Drive is not visible", "My Drive is not visible"), ("Chrome is NOT saving", "Chrome does not save into Docterz exports"),
             ("the Claude app is not running", "the Claude app is not running"), ("disk space is low", "its disk is nearly full"),
             ("X-ray file", "X-ray files are waiting in its inbox"), ("the server has not accepted", "its uploads are refused by the server"),
             ("the Labmate folder", "the Labmate folder is missing"), ("Labmate file(s) not found", "Labmate files are missing"),
             ("the Labmate snapshot has failed", "the Labmate copy keeps failing"))


def _s868_att_words(att):
    """S868 (the owner, 18-Nov: what is the one thing?): the lab PC's attention items named in OUR fixed words, matched by their
    known beginnings (lab_agent.py's own list) -- never the PC's text (S865 review 3)."""
    out = []
    for x in att:
        s = str(x or "")
        w = next((ours for start, ours in _S868_ATT if s.startswith(start)), "one other thing (on the PC itself)")
        if w not in out:
            out.append(w)
    return "; ".join(out[:4])


def _lab_open(now):
    """lab_door.health_row's opening hours: 08:00-21:00 Monday-Saturday, 08:00-14:00 Sunday (IST)."""
    return 8 <= now.hour < (14 if now.weekday() == 6 else 21)


def _lab_ts(s):
    try:
        return dt.datetime.fromisoformat(str(s or "")[:19])
    except ValueError:
        return None


def _lab_row(now=None):
    """S865: the lab PC's row, shaped as the health page's rows -- from the agent's heartbeat and the snapshot index, by
    lab_door.health_row's own hours and thresholds. Times, sizes and a count only (never text from the PC); never raises."""
    now = now or _ist_now()
    try:
        with open(LAB_BEAT, encoding="utf-8") as fh:
            rec = json.load(fh)
        heard = _lab_ts(rec.get("received_ist"))
        beat = rec.get("beat") if isinstance(rec.get("beat"), dict) else {}
        if heard is None:
            raise ValueError("no time")
    except Exception:                                          # noqa: BLE001
        return dict(key="labpc", state="info", detail="no heartbeat from the lab PC has reached the server yet")
    snap = None
    try:
        with open(LAB_INDEX, encoding="utf-8") as fh:
            idx = json.load(fh)
        for v in (idx.values() if isinstance(idx, dict) else []):        # review 5: each entry parsed, a bad one skipped
            if not isinstance(v, dict):
                continue
            ts = _lab_ts(v.get("received_ist"))
            try:
                size = int(v.get("bytes") or 0)
            except (TypeError, ValueError):
                size = 0
            if ts is not None and (snap is None or ts > snap[0]):
                snap = (ts, size)
    except Exception:                                          # noqa: BLE001
        snap = None
    att = beat.get("attention") if isinstance(beat.get("attention"), list) else []
    hs = heard.strftime("%Y-%m-%d %H:%M")
    if snap:
        mb = snap[1] / 1048576.0
        sn = "Labmate's data last reached the server %s (%s)" % (_when(snap[0].strftime("%Y-%m-%d %H:%M")),
                                                                 ("%.1f MB" % mb) if mb >= 0.1 else "under 0.1 MB")
    else:
        sn = "no Labmate data has reached the server yet"
    extra = ("; the PC asks a look at: %s" % _s868_att_words(att)) if att else ""   # S868: what, in fixed words (never its text)
    age = (now - heard).total_seconds()
    stale = snap is None or (now - snap[0]).total_seconds() > LAB_SNAP_HOURS * 3600
    if age <= LAB_HEARD_MIN * 60:
        state = "warn" if (stale or att) else "ok"
        return dict(key="labpc", state=state, detail="heard %s; %s%s" % (_when(hs), sn, extra))
    if _lab_open(now) and age > LAB_SILENT_WARN_MIN * 60:
        state = "bad" if age > LAB_SILENT_BAD_H * 3600 else "warn"
        return dict(key="labpc", state=state, detail="silent since %s while the lab is open; %s%s" % (_when(hs), sn, extra))
    if age <= LAB_OFF_HOURS * 3600:
        return dict(key="labpc", state="info", detail="switched off since %s (it is off out of hours); %s%s" % (_when(hs), sn, extra))
    return dict(key="labpc", state="warn", detail="not heard since %s; %s%s" % (_when(hs), sn, extra))


def _ticks(pc_id):
    """{'drive': bool|None, ...} from the PC's own last heartbeat (reception only, today)."""
    rd = sys.modules.get("reception_door")
    rec = rd.read_beat() if (rd is not None and pc_id == "reception") else None
    if not rec:
        return {}
    b, ov = rec["beat"], rec["beat"].get("owner_view") or {}
    return {"drive": bool(b.get("google_drive_running") and b.get("my_drive")),
            "tailscale": ov.get("tailscale_running"), "share": ov.get("share_ready")}


_S1551_JS = """<script>(function(){function post(b,q){q.disabled=true;fetch('/portal/phone/copy/owner',{method:'POST',credentials:'same-origin',
headers:{'Content-Type':'application/json','X-Desk':'1'},body:JSON.stringify(b)}).then(function(r){if(!r.ok)throw 0;location.reload();}).catch(function(){q.disabled=false;q.textContent='Not taken. Press again';});}
document.querySelectorAll('details.chk').forEach(function(d,i){var k='s1551_'+i;try{if(sessionStorage.getItem(k)==='1')d.open=true;}catch(e){}
d.addEventListener('toggle',function(){try{sessionStorage.setItem(k,d.open?'1':'0');}catch(e){}});});
document.querySelectorAll('button[data-s1551]').forEach(function(q){q.onclick=function(){post(JSON.parse(q.getAttribute('data-s1551')),q);};});})();</script>"""
_S1551_CSS = (".chk{margin:10px 0 0;border:1px solid var(--line);border-radius:10px;background:#10293d;font-size:12.5px;color:#c9d8e6}.chk summary{cursor:pointer;padding:11px 12px;color:#fff;font-weight:650}"
              ".chk ul{list-style:none;margin:0;padding:0 12px 10px}.chk li{display:flex;gap:8px;align-items:center;padding:8px 0;border-top:1px solid var(--line)}.chk li>i{flex:none;width:16px;font-style:normal;font-weight:700}"
              ".chk li>span{flex:1;min-width:0;overflow-wrap:anywhere}.chk small{display:block;color:var(--muted);font-size:12px}.chk .y>i{color:#86efac}.chk .old>i,.chk .old small{color:#fcd34d}.chk .n>i,.chk .n small{color:#fcd34d}"
              ".chk button{margin:0;flex:none;padding:10px 12px;font-size:12.5px;background:#234a69}.chk .f{padding:0 12px 12px}.todo summary{cursor:pointer}\n")


def _s1551_html(ph_id, cp):
    """The checked lines of one phone, folded; open by itself only when something the server reads by itself is not as it should be."""
    ok = sum(1 for l in cp["lines"] if l["s"] == "y")
    n = len(cp["lines"])
    out = ["<details class=chk%s><summary>Checked: %d of %d%s</summary><ul>" % (" open" if any(l["s"] != "y" and not l["k"] for l in cp["lines"]) else "", ok, n, "" if ok == n else " · %d to look at" % (n - ok))]
    for l in cp["lines"]:
        b = ("<button type=button data-s1551='%s'>Checked today</button>" % html.escape(json.dumps(dict(act="hand", phone=ph_id, k=l["k"])), quote=True)) if l["k"] and l["s"] != "y" else ""
        out.append("<li class=%s><i>%s</i><span>%s<small>%s</small></span>%s</li>" % (l["s"], {"y": "✓", "old": "!", "n": "?"}[l["s"]], html.escape(l["t"]), html.escape(l["w"][:1].upper() + l["w"][1:]), b))
    out.append("</ul>")
    for r in cp["changes"]:
        out.append("<div class=f>%s: %s</div>" % (html.escape(r["at"]), html.escape(r["said"])))
    out.append("<div class=f>%s</div></details>" % ("A copy is asked for: it comes within 15 minutes." if cp["waiting"] else
               "<button type=button data-s1551='%s'>Copy the macros now</button>" % html.escape(json.dumps(dict(act="now", phone=ph_id)), quote=True)))
    return "".join(out)


@bp.route("/finance/pcs", methods=["GET"])
def pcs_page():
    u, err = _require("checker")
    if err:
        return _page("Clinic PCs", _denied()), 403
    try:
        rows = {c["key"]: c for c in _health(_db())["checks"]}
    except Exception:                                          # noqa: BLE001 -- the page never dies of a health check
        rows = {}
    rows.setdefault("labpc", _lab_row())                       # S865: lab_door's health row wins once it is wired
    out = ["<h1>Clinic PCs &amp; phones</h1><p class=sub>After a Windows reinstall: sign in to the portal on that PC, open this "
           "page, press that PC’s button. The phones are below.</p>"]
    planned = []
    now_css = ""                                               # S821: the block's CSS, only when a card shows the block
    s1263_p = _s1263_payload()                                 # S1263 (D1352): the newest manojz report, read once
    for pc in PCS:
        if pc.get("planned"):
            planned.append(pc)
            continue
        row = rows.get(pc["health"])
        state = row["state"] if row else "info"
        said = row["detail"] if row else "its row on the health page could not be read"
        state = _s868_state(pc["id"], state, said)
        card = ["<div class=pc><div class=row><div class=pcn>%s</div><span class='st %s'>%s</span></div>"
                "<p class=what>%s</p><p class=said>%s</p>"
                % (html.escape(pc["label"]), state, _WORD.get(state, state), html.escape(pc["what"]), html.escape(said))]
        card.append(_s1263_html(pc["id"], s1263_p))            # S1263 (D1352): is this PC up to date -- live facts
        info = kit_info(pc["id"]) if pc["id"] in SETUPS else None
        setnow = _setup_now_html(pc)                           # S821: "" for a PC without `setup_now`
        if setnow:
            now_css = _CSS_SETNOW
        if info:
            card.append("<form method=post action='/finance/pcs/setup/%s'><button type=submit>Set up this PC as the %s"
                        "</button></form>" % (pc["id"], html.escape(pc["label"])))
            if pc.get("person"):
                t = _ticks(pc["id"])
                card.append("<div class=todo><b>Only a person can do these, once, after a reinstall:</b><ul>%s</ul>"
                            "A tick is what this PC itself last reported.</div>" % "".join(
                                "<li%s>%s</li>" % (" class=y" if t.get(k) else "", html.escape(words))
                                for k, words in pc["person"]))
            if setnow:
                card.append(setnow)
            last = _log_tail(pc["id"])
            card.append("<p class=kit>Kit on the server: %s, packed %s.%s%s</p>" % (
                html.escape(_s1263_kit_label(pc["id"], info)), html.escape(info["packed"]),          # S1263: the label from the kit itself
                (" " + html.escape(str(pc["kit_keeps"]))) if pc.get("kit_keeps") else "",                # S821
                (" Last: " + html.escape(" · ".join("%s %s" % (_when(r[0]), r[2]) for r in last if len(r) > 2))) if last else ""))
        else:
            if setnow:
                card.append(setnow)
            card.append("<p class=kit>%s</p>" % html.escape(pc["kit_note"]) if pc.get("kit_note") else   # S865
                        "<p class=kit>Its setup kit is not on the server yet — it is being packed and rehearsed. "
                        "Until then this card only shows whether the PC is working.</p>")
        card.append("</div>")
        out.append("".join(card))
    if planned:
        out.append("<div class=pc>%s</div>" % "".join(
            "<div class=row%s><div class=pcn>%s</div><span class='st info'>Not set up yet</span></div>"
            % (" style='margin-top:8px'" if i else "", html.escape(p["label"])) for i, p in enumerate(planned)))
    # S473: the two phones
    out.append("<h1 style='margin-top:18px'>Phones</h1><p class=sub>The MacroDroid macros on the two phones. After a reset or a new phone: "
               "sign in to the portal on that phone, open this page, press its button, open the downloaded file.</p>")
    for ph in PHONES:
        info = phone_template(ph["id"])
        card = ["<div class=pc><div class=row><div class=pcn>%s</div><span class='st %s'>%s</span></div><p class=what>%s</p><p class=said>%s</p>"
                % (html.escape(ph["label"]), "ok" if info else "info", "Macros on the server" if info else "No kit yet",
                   html.escape(ph["what"]), html.escape(_phone_heard(ph["id"])))]
        if ph["id"] == "receptionmobile":
            card.append("<p class=said>%s</p>" % html.escape(_s1550_reception()))
        card.append("<p class=said>Macros: %s</p>" % html.escape(" · ".join(ph["macros"])))
        cp = _s1551_card(ph["id"])
        if cp:
            card.append(_s1551_html(ph["id"], cp))
        # S1550: what keeps itself current and what does not -- said, because a phone cannot be compared as a PC is
        if not (cp and cp["usable"]):
            card.append("<div class=how style='margin:6px 0'><b>Up to date?</b> %sThe file below is a copy taken on the date at the foot of this card: a macro "
                    "changed by hand on the phone does not come here by itself.</div>" % (
                        "".join("‘%s’ is made by the server when it is downloaded, so it is always the latest. " % html.escape(m) for m in ph.get("own", []))))
        if info:
            card.append("<form method=post action='/finance/pcs/phone/%s'><button type=submit>Set up this phone again</button></form>" % ph["id"])
            steps = "<ul>%s</ul>" % "".join("<li>%s</li>" % html.escape(words) for _k, words in ph["person"])
            card.append("<details class=todo><summary><b>A new or reset phone: %d steps only a person can do</b></summary>%s</details>" % (len(ph["person"]), steps) if cp else
                        "<div class=todo><b>Only a person can do these, on the phone:</b>%s</div>" % steps)
            card.append("<p class=said>Also on this phone, not in the file: %s</p>" % html.escape(" · ".join(ph["also"])))
            last = _log_tail("phone:" + ph["id"])
            card.append("<p class=kit>Macros on the server: %s. The key goes in when you press the button; it is not in the kit.%s</p>" % (
                "the phone’s own copy of %s" % html.escape(cp["copied"]) if cp and cp["usable"] else "%s, packed %s" % (html.escape(info["version"]), html.escape(info["packed"])),
                (" Last: " + html.escape(" · ".join("%s %s" % (_when(r[0]), r[2]) for r in last if len(r) > 2))) if last else ""))
        else:
            card.append("<p class=kit>Its macros are not on the server yet.</p>")
        card.append("</div>")
        out.append("".join(card))
    # S492: the other set-ups -- notes and links only; never a password, key or token
    if _setup_notes is not None:
        try:
            out.append(_setup_notes.section())
        except Exception:                                      # noqa: BLE001 -- the page never dies of a note
            pass
    out.append("<p class=how>The button downloads one small file. Chrome asks <b>Keep</b>; you click the file and "
               "Windows asks <b>Run</b>. It then fetches the kit from this server, installs it and reports back — "
               "nothing is typed. The file works for %d minutes and for that one PC. "
               "<a href='/finance/health'>The full health page</a></p>" % CODE_MINUTES)
    if any("class=chk" in x for x in out):                      # S1551
        out.append(_S1551_JS)
        now_css = (now_css or "") + _S1551_CSS
    return _page("Clinic PCs & phones", "".join(out), refresh=True, css=now_css)


# ---- S1263 (13-Dec-2026, kit S1263_PCS_FRESHNESS_LINE, the Sanjeevni chat's session 685 on this PARENT file; D1352, F-2099) ------
#  The owner, 10-Dec-2026 06:05: one line against each PC stating accurately whether it is up to date -- from live facts, so it
#  cannot go stale as the hand-written notes did. Wording: his OK 13:51 13-Dec. Read only, nothing written, the same owner gate.
#   medical   -- manojz's newest pipeline_status payload (table pipeline_status, source manojz), its "pcs_fresh" section
#                (pipeline_status.py S1263): the medical PC's own heartbeat (agent, kit files, network) + last night's kit check.
#   reception, manojz -- the same payload's last-night verdicts (pc_kits_current.py on manojz).
#   lab       -- lab_door's own heartbeat file (LAB_BEAT): the agent's version, when it has the shape S<digits>.
#  The medical card's 'Kit on the server' label is read from the kit itself (payload/medical_agent.py's VERSION), not from
#  KIT_INFO.txt's hand-written words. Every piece guarded: a fault is one plain sentence, never a broken page.
S1263_HB_STALE_H = 2.0          # the health page's pipeline.heartbeat_stale_hours default
S1263_NIGHT_OLD_H = 30.0
_S1263_LABEL = {}


def _s1263_payload():
    try:
        r = _db().execute("SELECT received_at, payload_json FROM pipeline_status WHERE source='manojz' "
                          "ORDER BY id DESC LIMIT 1").fetchone()
        if not r:
            return None
        p = json.loads(r[1])
        if not isinstance(p, dict):
            return None
        try:
            p["_age_h"] = max(0.0, (dt.datetime.now() - dt.datetime.fromisoformat(str(r[0])[:19])).total_seconds() / 3600.0)
        except ValueError:
            p["_age_h"] = 0.0
        return p
    except Exception:                                          # noqa: BLE001
        return None


def _s1263_clock(stamp):
    """'2026-12-13T13:47' or '2026-12-13 03:39' -> '13:47' today, else '12-Dec 13:47'."""
    try:
        t = dt.datetime.strptime(str(stamp)[:16].replace("T", " "), "%Y-%m-%d %H:%M")
    except ValueError:
        return ""
    return t.strftime("%H:%M") if t.date() == _ist_now().date() else t.strftime("%d-%b %H:%M")


def _s1263_hours(h):
    h = float(h)
    return ("%d minutes" % max(1, int(round(h * 60)))) if h < 1 else ("%.0f hour%s" % (h, "" if round(h) == 1 else "s"))


def _s1263_medical(pf, page_age):
    m = pf.get("medical") if isinstance(pf.get("medical"), dict) else {}
    n = pf.get("nightly") if isinstance(pf.get("nightly"), dict) else {}
    out = []
    if not m or m.get("read") is False or not (m.get("agent") or m.get("kit_files")):
        out.append("The PC's heartbeat has not been reported yet.")
        fresh = False
    else:
        age = float(m.get("age_hours") or 0) + page_age
        fresh = age <= S1263_HB_STALE_H
        heard = _s1263_clock(m.get("at", ""))
        if not fresh:
            out.append("Not heard for %s%s — it cannot say now whether it is up to date (the PC may be off)."
                       % (_s1263_hours(age), (" (last at %s)" % heard) if heard else ""))
        else:
            ok_agent = str(m.get("agent_state") or "").lower().startswith("up to date")
            behind = [str(b) for b in (m.get("kit_behind") or []) if b][:12]
            files = int(m.get("kit_files") or 0)
            if ok_agent and not behind and files:
                out.append("Up to date: agent %s and all %d kit files match what the PC runs (heard %s)."
                           % (m.get("agent") or "?", files, heard))
            else:
                bits = []
                if not ok_agent:
                    bits.append("the agent %s says '%s'" % (m.get("agent") or "", str(m.get("agent_state") or "nothing")[:80]))
                if behind:
                    bits.append("%d of %d kit files differ: %s" % (len(behind), files, ", ".join(behind)))
                if not files:
                    bits.append("its kit files were not listed")
                out.append("NOT up to date: %s (heard %s)." % ("; ".join(bits), heard))
        net = str(m.get("network") or "")
        if fresh and net:
            how = "the cable" if re.search(r"ethernet|cable", net, re.I) else ("the Wi-Fi" if re.search(r"wi-?fi", net, re.I) else net)
            wifi = m.get("wifi")
            extra = ""
            if how == "the cable" and wifi == "not connected":
                extra = "; the Wi-Fi dongle is not connected"
            elif how == "the cable" and wifi == "connected":
                extra = "; the Wi-Fi dongle is connected too"
            out.append("Internet: %s%s." % (how, extra))
    nm = (n.get("pcs") or {}).get("medical") if isinstance(n.get("pcs"), dict) else None
    if n.get("medical_reached") is False:
        w = int((nm or {}).get("waiting") or 0)
        out.append("Last night's kit check could not reach the PC (it was off), so %s wait%s for tonight."
                   % (("%d file%s" % (w, "" if w == 1 else "s")) if w else "any new files", "s" if w == 1 else ""))
    elif isinstance(nm, dict) and nm.get("verdict") == "CURRENT":
        out.append("Last night's kit check: the kit matches the PC.")
    elif isinstance(nm, dict) and nm.get("verdict") == "REPACKED":
        rp = [str(x) for x in (nm.get("repacked") or [])][:6]
        out.append("Last night the kit was repacked to match the PC%s." % ((" (%s)" % ", ".join(rp)) if rp else ""))
    elif isinstance(nm, dict) and nm.get("verdict"):
        out.append("Last night's kit check says %s." % str(nm.get("verdict")).lower())
    if n and float(n.get("age_hours") or 0) + page_age > S1263_NIGHT_OLD_H:
        out.append("(That check is %s old.)" % _s1263_hours(float(n.get("age_hours") or 0) + page_age))
    return " ".join(out)


def _s1263_night(pf, pc_id, page_age):
    n = pf.get("nightly") if isinstance(pf.get("nightly"), dict) else {}
    v = (n.get("pcs") or {}).get(pc_id) if isinstance(n.get("pcs"), dict) else None
    if not isinstance(v, dict) or not v.get("verdict"):
        return "Last night's check has not been reported yet."
    when = _s1263_clock(n.get("at", ""))
    when = ("last night, %s" % when) if when else "last night"
    old = (" (That check is %s old.)" % _s1263_hours(float(n.get("age_hours") or 0) + page_age)
           if float(n.get("age_hours") or 0) + page_age > S1263_NIGHT_OLD_H else "")
    text = str(v.get("text") or "")
    if pc_id == "manojz":
        if v["verdict"] == "CURRENT" and "SSD" in text:
            return "Nothing to compare: it is restored from the nightly copy on the SSD." + old
        return "Last night's check says %s (%s)." % (v["verdict"].lower(), when) + old
    if v["verdict"] == "CURRENT":
        k = re.search(r"(\d+) pinned files", text)
        return ("Up to date: its %s program files match its kit (checked %s)." % (k.group(1) if k else "", when)).replace("its  program", "its program") + old
    return ("NOT up to date: last night's check says %s%s (%s)."
            % (v["verdict"].lower(), (" — " + text) if text else "", when)) + old


def _s1263_lab():
    try:
        with open(LAB_BEAT, encoding="utf-8") as fh:
            rec = json.load(fh)
        beat = rec.get("beat") if isinstance(rec.get("beat"), dict) else {}
        ver = next((str(beat.get(k)) for k in ("agent", "version", "agent_version")
                    if re.fullmatch(r"S\d[0-9.]{0,12}", str(beat.get(k) or ""))), "")
        heard = _s1263_clock(str(rec.get("received_ist") or "").replace("T", " "))
    except Exception:                                          # noqa: BLE001
        ver, heard = "", ""
    lead = ("Running agent %s%s. " % (ver, (" (heard %s)" % heard) if heard else "")) if ver else ""
    return lead + "This page has no kit to compare it with."


def _s1263_line(pc_id, p):
    if pc_id == "lab":
        return _s1263_lab()
    if pc_id not in ("medical", "reception", "manojz"):
        return ""
    pf = (p or {}).get("pcs_fresh")
    if not isinstance(pf, dict):
        return "Not reported yet — Dr Manoj's PC sends this with its next pull."
    page_age = float((p or {}).get("_age_h") or 0)
    if pc_id == "medical":
        return _s1263_medical(pf, page_age)
    return _s1263_night(pf, pc_id, page_age)


def _s1263_html(pc_id, p):
    try:
        t = _s1263_line(pc_id, p)
    except Exception:                                          # noqa: BLE001
        t = "This line could not be worked out just now."
    return ("<p class=said><b>Up to date?</b> %s</p>" % html.escape(t)) if t else ""


def _s1263_kit_label(pc_id, info):
    """The medical kit's label from the kit itself: the VERSION line of payload/medical_agent.py inside kit.zip."""
    base = str(info.get("version") or "")
    if pc_id != "medical":
        return base
    key = info.get("kit_md5")
    if key not in _S1263_LABEL:
        ver = ""
        try:
            import zipfile                                     # noqa: PLC0415
            with zipfile.ZipFile(info["kit"]) as z:
                for nm in z.namelist():
                    if nm.endswith("medical_agent.py"):
                        mt = re.search(r"^(?:AGENT_)?VERSION\s*=\s*['\"](S\d[0-9.]{0,12})['\"]",
                                       z.read(nm).decode("utf-8", "replace"), re.M)
                        ver = mt.group(1) if mt else ""
                        break
        except Exception:                                      # noqa: BLE001
            ver = ""
        _S1263_LABEL[key] = ver
    ver = _S1263_LABEL.get(key) or ""
    if not ver:
        return base
    inst = re.match(r"\s*(installer S[0-9.]+)", base)
    return "%sagent %s (read from the kit itself)" % ((inst.group(1) + "; ") if inst else "", ver)
# ---- S1263 end -------------------------------------------------------------------------------------------------------------------
