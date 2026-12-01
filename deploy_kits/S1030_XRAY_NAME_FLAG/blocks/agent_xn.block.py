# ---------------------------------------------------------------- S1030 (S582, 01-Dec-2026; the owner 07:22 IST: "Instant flag" -- an
# X-ray photo uploaded with no clinic ID in its file name is flagged at the reception PC itself, as soon as it is uploaded).
# Every 10 seconds the agent looks at the X-ray inbox (names, sizes and times only; nothing opened, nothing sent anywhere). When the folder
# has stood still for 20 seconds, each photo it has not judged yet is judged by the SERVER'S OWN RULE (records.xray_id / xray_stem): the
# clinic ID is the ONE standalone run of 1-8 digits in the name; two runs is "which one?"; a name with no number is fine when a sister photo
# in the folder with the same name stem carries exactly one. A photo that fails gets a message box on this screen, in Hindi, naming it
# (on this PC only). Each name is judged once while the agent runs; a renamed photo is a new name and is judged again (a good name: silence).
# Counts go to the log, never names. "xray_name_flag": false in config.json turns it off. Any fault: the agent goes on as before.
XN_IMG = re.compile(r"\.(jpe?g|png|bmp|tiff?|dcm)$", re.I)
XN_NUM = re.compile(r"(?<!\d)(\d{1,8})(?!\d)")


def xn_id(name):
    """(clinic ID or '', 'one' / 'none' / 'many') -- records.xray_id on the server, the same rule."""
    stem = XN_IMG.sub("", name or "")
    nums = XN_NUM.findall(stem)
    if len(nums) == 1:
        return nums[0], "one"
    return "", ("none" if not nums else "many")


def xn_stem(name):
    """records.xray_stem: the name with its numbers, dots and extension gone, upper case."""
    stem = XN_IMG.sub("", name or "")
    stem = XN_NUM.sub(" ", stem)
    return re.sub(r"[\s._\-]+", " ", stem).strip().upper()


def xn_judge(names, times=None):
    """{name: '' (fine) | 'none' | 'many'} for the photos in one folder listing. times: {name: epoch seconds}; a no-number
    photo is fine only when the same-day sisters with its name stem carry exactly ONE clinic ID (the server's S351 rule)."""
    times = times or {}
    day = lambda n: time.strftime("%Y-%m-%d", time.localtime(times[n])) if n in times else ""
    ids = {n: xn_id(n) for n in names}
    sisters = {}
    for n, (cid, how) in ids.items():
        if how == "one":
            sisters.setdefault((day(n), xn_stem(n)), set()).add(cid)
    out = {}
    for n, (cid, how) in ids.items():
        if how == "one":
            out[n] = ""
        elif how == "none" and xn_stem(n) and len(sisters.get((day(n), xn_stem(n)), ())) == 1:
            out[n] = ""                                   # a second view: its one same-day sister carries the ID
        else:
            out[n] = how
    return out


XN_TITLE = "X-ray photo: clinic ID theek kijiye"


def xn_text(bad):
    lines = ["In X-ray photo ke naam mein clinic ID theek nahi hai:", ""]
    for n, why in bad[:6]:
        lines.append("  %s   (%s)" % (n, "ID nahi hai" if why == "none" else "do number hain - ek hi ID rakhiye"))
    if len(bad) > 6:
        lines.append("  ... aur %d" % (len(bad) - 6))
    lines += ["", "Abhi desktop ke 'X-ray upload' folder mein photo ka naam badal kar",
              "mareez ki clinic ID likhiye, jaise:  RAM KUMAR 12345.jpg",
              "ID wali photo apne aap file ho jayegi.", "",
              "Agar photo folder se hat chuki hai, to woh 'Check karein' mein aayegi -",
              "wahan sahi clinic ID likhiye."]
    return "\r\n".join(lines)


def xn_box(t):
    """The box itself (the walk replaces this to count boxes)."""
    if IS_WIN:
        import ctypes                                     # noqa: PLC0415
        # MB_OK | MB_ICONWARNING | MB_SETFOREGROUND | MB_TOPMOST
        ctypes.windll.user32.MessageBoxW(None, t, XN_TITLE, 0x0 | 0x30 | 0x10000 | 0x40000)
    else:
        log("x-ray name box (not Windows): %d line(s)" % t.count("\n"))


def xn_show(st, text):
    """One message box at a time, in its own thread, never holding the agent; boxes asked for while one is open wait in a
    list and come one after another -- none is lost."""
    import threading                                      # noqa: PLC0415
    xn = st["xn"]
    lock = xn.setdefault("lock", threading.Lock())
    with lock:
        xn.setdefault("queued", [])
        if xn.get("open"):
            xn["queued"].append(text)
            return
        xn["open"] = True

    def run(t):
        while True:
            try:
                xn_box(t)
            except Exception as ex:                       # noqa: BLE001
                log("x-ray name box FAILED: %s" % ex.__class__.__name__)
            with lock:
                if not xn["queued"]:
                    xn["open"] = False
                    return
                t = xn["queued"].pop(0)
    try:
        threading.Thread(target=run, args=(text,), daemon=True).start()
    except Exception as ex:                               # noqa: BLE001 -- no thread: never leave the box "open" for ever
        with lock:
            xn["open"] = False
        log("x-ray name box FAILED: %s" % ex.__class__.__name__)


def xray_name_pass(st, cfg, now=None):
    """The flag. Returns the list of (name, why) flagged this time (for the walk)."""
    flag = cfg.get("xray_name_flag", True)
    if not flag or str(flag).strip().lower() in ("false", "0", "no", "off"):
        return []
    now = time.time() if now is None else now
    xn = st.setdefault("xn", {"seen": set(), "sig": None, "still_since": 0.0, "last": 0.0, "flagged": 0,
                              "open": False, "queued": []})
    if now - xn["last"] < max(2, int(cfg.get("xray_name_every_seconds", 10) or 10)):
        return []
    xn["last"] = now
    my_drive = st.get("my_drive")
    if not my_drive:
        return []
    inbox = drive_sub(my_drive, cfg["xray_inbox_rel"])
    if not inbox:
        return []
    try:
        names = []
        times = {}
        sig = []
        for e in os.scandir(inbox):
            if e.is_file() and XN_IMG.search(e.name):
                s = e.stat()
                names.append(e.name)
                times[e.name] = s.st_mtime
                sig.append((e.name, s.st_size, int(s.st_mtime)))
    except OSError:
        return []
    sig = tuple(sorted(sig))
    if sig != xn["sig"]:
        xn["sig"], xn["still_since"] = sig, now
        return []
    if now - xn["still_since"] < max(5, int(cfg.get("xray_name_settle_seconds", 20) or 20)):
        return []
    xn["seen"] &= set(names)                              # a photo moved away and put back later is judged again
    new = [n for n in names if n not in xn["seen"]]
    if not new:
        return []
    verdict = xn_judge(names, times)
    for n in new:
        xn["seen"].add(n)
    bad = [(n, verdict[n]) for n in sorted(new) if verdict.get(n)]
    if bad:
        xn["flagged"] += len(bad)
        log("x-ray name check: %d new photo(s), %d flagged on screen (no names in this log)" % (len(new), len(bad)))
        xn_show(st, xn_text(bad))
    return bad


