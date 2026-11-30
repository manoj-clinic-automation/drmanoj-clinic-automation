#!/usr/bin/env python3
"""walk_s1018.py -- the walk for S1018_KIT_ARCHIVE v1.3 on a MADE-UP repository (never the real one).
usage: python walk_s1018.py [path\\to\\kit_archive.py]      exit 0 = all pass
CONTROLS: a copy of kit_archive.py with the pending keep, or the bundle-confirm test, or the night-2 re-hash removed
must go red."""
import hashlib, importlib.util, io, json, os, shutil, stat, subprocess, sys, tarfile, tempfile, time

KA = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "kit_archive.py"))
OLD = time.time() - 45 * 86400
res = []


def check(name, ok, why=""):
    res.append((name, bool(ok)))
    print("%s %s %s" % ("PASS" if ok else "FAIL", name, why))


def load():
    spec = importlib.util.spec_from_file_location("ka_%d" % len(res), KA)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def mk(path, files, old=True):
    os.makedirs(path, exist_ok=True)
    for rel, data in files.items():
        p = os.path.join(path, *rel.split("/"))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as f:
            f.write(data)
        if old:
            os.utime(p, (OLD, OLD))
    if old:
        for dp, dn, fn in os.walk(path):
            os.utime(dp, (OLD, OLD))


def tree_md5(path):
    out = {}
    for dp, dn, fn in os.walk(path):
        for x in fn:
            p = os.path.join(dp, x)
            out[os.path.relpath(p, path)] = hashlib.md5(open(p, "rb").read()).hexdigest()
    return out


def add(tf, name, data):
    ti = tarfile.TarInfo(name)
    ti.size = len(data)
    tf.addfile(ti, io.BytesIO(data))


def build(root, bundle_age_h=1, pins=True):
    repo = os.path.join(root, "repo")
    dk = os.path.join(repo, "deploy_kits")
    tools = os.path.join(root, "tools")
    os.makedirs(os.path.join(tools, "vps_code"))
    mk(os.path.join(dk, "S100_OLD_A"), {"a.py": b"print(1)\n", "README.md": b"x" * 5000, "sub/b.txt": b"b"})
    mk(os.path.join(dk, "S101_OLD_PENDING"), {"p.py": b"pending\n"})
    mk(os.path.join(dk, "S102_OLD_REFD"), {"run.sh": b"echo\n"})
    mk(os.path.join(dk, "S103_RECEPTION_AGENT"), {"agent.py": b"a\n"})
    mk(os.path.join(dk, "S229_ITEM_SPINE"), {"marg_spine.py": b"s\n"})
    mk(os.path.join(dk, "S104_NEW"), {"n.py": b"new\n"}, old=False)
    mk(os.path.join(dk, "S105_TOOLREF"), {"t.py": b"t\n"})
    mk(os.path.join(dk, "S106_READONLY"), {"deep/er/r.txt": b"ro\n", "w.txt": b"w"})
    ro = os.path.join(dk, "S106_READONLY", "deep", "er", "r.txt")
    os.chmod(ro, stat.S_IREAD)
    mk(os.path.join(dk, "S109_NAMEONLY"), {"c.txt": b"c"})
    mk(os.path.join(dk, "S110_JOINREF"), {"j.txt": b"j"})
    mk(os.path.join(dk, "S111_CANONREF"), {"k.txt": b"k"})
    mk(os.path.join(dk, "S112_CLAUDEMD"), {"m.txt": b"m"})
    mk(os.path.join(dk, "S113_BRIEFREF"), {"q.txt": b"q"})
    mk(os.path.join(dk, "S114_OLDDOCREF"), {"o.txt": b"o"})
    mk(os.path.join(dk, "S115_REGREF"), {"r.txt": b"r"})
    mk(os.path.join(dk, "S116_TODOREF"), {"t.txt": b"t"})
    mk(os.path.join(dk, "KB_canon_S187close"), {"old.md": b"o"})
    mk(os.path.join(dk, "_to_delete"), {"junk.txt": b"j"})
    mk(os.path.join(repo, "_to_delete_S900"), {"WHY_SAFE.txt": b"w", "x.py": b"x"})
    mk(os.path.join(repo, "_to_delete_S901"), {"y.py": b"y"}, old=False)
    with open(os.path.join(dk, "lint_bat.py"), "w") as f:
        f.write("# a loose file\n")
    canon = os.path.join(dk, "KB_canon_all")
    os.makedirs(canon)
    with open(os.path.join(canon, "CANONICAL_MANIFEST.md"), "w") as f:
        f.write("| `HANDOFF_RUNBOOK_v9.md` | S900 close | abc | **CURRENT** runbook |\n"
                "| `HANDOFF_RUNBOOK_v8.md` | S899 close | abd | superseded |\n"
                "| `KB_Register_v9_S900close` | S900 close | abf | **CURRENT** register (no extension) |\n"
                "| `GONE_PLAYBOOK` | S800 | abg | **CURRENT** a row naming no file |\n"
                + ("| `live_pins_S900close.txt` | S900 | abe | **CURRENT** pins |\n" if pins else ""))
    with open(os.path.join(canon, "HANDOFF_RUNBOOK_v9.md"), "w") as f:
        f.write("Undo: full text in deploy_kits/S111_CANONREF/README.md\n")
    with open(os.path.join(canon, "KB_Register_v9_S900close.md"), "w") as f:
        f.write("held by their kit deploy_kits/S115_REGREF/\n")
    with open(os.path.join(canon, "OWNER_TODO_LIVE.md"), "w") as f:
        f.write("run D:\\x\\deploy_kits\\S116_TODOREF\\go.bat\n")
    with open(os.path.join(canon, "HANDOFF_RUNBOOK_v8.md"), "w") as f:
        f.write("history: deploy_kits/S114_OLDDOCREF/README.md\n")
    if pins:
        with open(os.path.join(canon, "live_pins_S900close.txt"), "w") as f:
            f.write("# live_pins\n"
                    "VPS\tabc\t/root/x.py\tDECLARED-PENDING until the 01-Dec bundle. S101 from def\n"
                    "VPS\t%s\t/root/y.py\tDECLARED-PENDING until the 01-Dec bundle. S100 from x (words never updated)\n"
                    "BLIND\t-\tcrontab # S109_NAMEONLY\tDECLARED-PENDING until the next bundle's crontab.txt\n"
                    % hashlib.md5(b"y").hexdigest())
        with open(os.path.join(canon, "live_pins_S899close.txt"), "w") as f:
            f.write("VPS\tabc\t/root/z.py\tDECLARED-PENDING S100\n")
        t = time.time() + 60
        os.utime(os.path.join(canon, "live_pins_S899close.txt"), (t, t))   # newer by time, not CURRENT
    with open(os.path.join(repo, "CLAUDE.md"), "w") as f:
        f.write("Model kits: deploy_kits\\S112_CLAUDEMD\\\n")
    os.makedirs(os.path.join(repo, "claude_code_briefs"))
    with open(os.path.join(repo, "claude_code_briefs", "B.md"), "w") as f:
        f.write("see deploy_kits/S113_BRIEFREF/\n")
    mk(os.path.join(repo, ".git"), {"HEAD": b"ref"}, old=False)
    with open(os.path.join(tools, "NIGHTLY.bat"), "w") as f:
        f.write("python deploy_kits\\S105_TOOLREF\\t.py\n")
    with open(os.path.join(tools, "x_tool.py"), "w") as f:
        f.write('k = os.path.join(a.repo, "deploy_kits", "S110_JOINREF")\n')
    bundle = os.path.join(tools, "vps_code", "code_nightly.tar.gz")
    with tarfile.open(bundle, "w:gz") as tf:
        add(tf, "./crontab.txt", b"5 3 * * * /root/deploy/repo/deploy_kits/S102_OLD_REFD/run.sh\n")
        add(tf, "./root/y.py", b"y")
    t = time.time() - bundle_age_h * 3600
    os.utime(bundle, (t, t))
    os.makedirs(os.path.join(root, "F_ClinicBackup"))
    os.makedirs(os.path.join(root, "H_MyDrive"))
    return repo, tools, os.path.join(root, "F_ClinicBackup", "kit_archive"), os.path.join(root, "H_MyDrive", "Clinic_Kit_Archive")


def args(repo, tools, ssd, drv, *extra):
    return ["--repo", repo, "--tools", tools, "--ssd", ssd, "--drive", drv] + list(extra)


def latest(tools):
    return open(os.path.join(tools, "KIT_ARCHIVE_LATEST.txt"), encoding="utf-8").read()


GONE = {"S100_OLD_A", "S106_READONLY", "S114_OLDDOCREF", "_to_delete"}
KEPT = {"S101_OLD_PENDING", "S102_OLD_REFD", "S103_RECEPTION_AGENT", "S229_ITEM_SPINE", "S104_NEW", "S105_TOOLREF",
        "S109_NAMEONLY", "S110_JOINREF", "S111_CANONREF", "S112_CLAUDEMD", "S113_BRIEFREF", "S115_REGREF",
        "S116_TODOREF", "KB_canon_S187close",
        "KB_canon_all"}


def all_present(repo):
    dk = os.path.join(repo, "deploy_kits")
    return all(os.path.exists(os.path.join(dk, g)) for g in GONE) and os.path.exists(os.path.join(repo, "_to_delete_S900"))


def main():
    base = tempfile.mkdtemp(prefix="w1018_")
    try:
        # W1 plan changes nothing
        repo, tools, ssd, drv = build(os.path.join(base, "w1"))
        before = tree_md5(repo)
        load().main(args(repo, tools, ssd, drv, "--plan"))
        check("W1 plan changes nothing", tree_md5(repo) == before and not os.path.exists(ssd)
              and not os.path.exists(os.path.join(tools, "KIT_ARCHIVE_LATEST.txt")))

        # W2 night 1: zipped and proven, NOTHING removed
        repo, tools, ssd, drv = build(os.path.join(base, "w2"))
        dk = os.path.join(repo, "deploy_kits")
        a100 = tree_md5(os.path.join(dk, "S100_OLD_A"))
        load().main(args(repo, tools, ssd, drv))
        lt = latest(tools)
        zips = sorted(z for z in os.listdir(ssd) if z.endswith(".zip"))
        check("W2a night 1: ZIPPED, every folder still present", "STATE      : ZIPPED" in lt and all_present(repo), lt.splitlines()[2])
        check("W2b one zip on the SSD = the one on Drive, pending list beside it", len(zips) == 1
              and os.path.exists(os.path.join(drv, zips[0]))
              and open(os.path.join(ssd, zips[0]), "rb").read() == open(os.path.join(drv, zips[0]), "rb").read()
              and any(f.startswith("pending_") for f in os.listdir(ssd)))
        P = json.load(open(os.path.join(ssd, [f for f in os.listdir(ssd) if f.startswith("pending_")][0])))
        chosen = {l.split("/")[-1] for l in P["folders"]}
        check("W2c CONTROL: exactly the old, unpointed-at folders chosen", chosen == GONE | {"_to_delete_S900"},
              sorted(chosen ^ (GONE | {"_to_delete_S900"})))
        check("W2d no .part left anywhere", not any(f.endswith(".part") for d in (ssd, drv) for f in os.listdir(d)))

        # W3 night 2 too soon: nothing removed
        load().main(args(repo, tools, ssd, drv))
        check("W3 night 2 before 20 h: still ZIPPED, nothing removed", "STATE      : ZIPPED" in latest(tools) and all_present(repo))

        # W4 night 2 (min hours 0) with S106 changed in between: S106 KEPT, the rest removed
        os.chmod(os.path.join(dk, "S106_READONLY", "w.txt"), stat.S_IWRITE | stat.S_IREAD)
        with open(os.path.join(dk, "S106_READONLY", "w.txt"), "ab") as f:
            f.write(b"edited after zipping")
        os.chmod(os.path.join(dk, "S106_READONLY", "w.txt"), stat.S_IREAD)
        load().main(args(repo, tools, ssd, drv, "--phase2-min-hours", "0"))
        lt = latest(tools)
        gone_now = [g for g in GONE - {"S106_READONLY"} if not os.path.exists(os.path.join(dk, g))]
        check("W4a night 2: OK, the unchanged folders removed", "STATE      : OK" in lt and len(gone_now) == 3
              and not os.path.exists(os.path.join(repo, "_to_delete_S900")), lt.splitlines()[2])
        check("W4b CONTROL: a folder changed since zipping is KEPT", os.path.exists(os.path.join(dk, "S106_READONLY")))
        check("W4c the kept list is untouched", all(os.path.exists(os.path.join(dk, k)) for k in KEPT)
              and os.path.exists(os.path.join(repo, "_to_delete_S901")) and os.path.exists(os.path.join(dk, "lint_bat.py")))
        idx = open(os.path.join(dk, "KIT_ARCHIVE_INDEX.txt")).read()
        check("W4d the repository index names each removed folder, not S106, no hash", "deploy_kits/S100_OLD_A" in idx
              and "_to_delete_S900" in idx and "S106_READONLY" not in idx and P["zip_md5"] not in idx)
        check("W4e the pending list is now done_", any(f.startswith("done_") for f in os.listdir(ssd))
              and not any(f.startswith("pending_") for f in os.listdir(ssd)))

        # W5 monthly: nothing more this month
        mk(os.path.join(dk, "S107_LATER_OLD"), {"l.py": b"l"})
        load().main(args(repo, tools, ssd, drv))
        check("W5 not due within 28 days", os.path.exists(os.path.join(dk, "S107_LATER_OLD")) and "NOT DUE" in latest(tools)
              and "last_ok    : " + time.strftime("%Y-%m-%d") in latest(tools))

        # W6 restore S100 identical; a second restore refused
        rc = load().main(["--repo", repo, "--tools", tools, "--restore", os.path.join(ssd, zips[0]), "--only", "S100_OLD_A"])
        check("W6a restore S100 identical", rc == 0 and tree_md5(os.path.join(dk, "S100_OLD_A")) == a100)
        rc = load().main(["--repo", repo, "--tools", tools, "--restore", os.path.join(ssd, zips[0]), "--only", "S100_OLD_A"])
        check("W6b restore over an existing folder REFUSED", rc == 2)

        # W7 the Drive copy damaged between the nights: FAILED, nothing removed, the list waits
        repo, tools, ssd, drv = build(os.path.join(base, "w7"))
        load().main(args(repo, tools, ssd, drv))
        z = [f for f in os.listdir(drv) if f.endswith(".zip")][0]
        with open(os.path.join(drv, z), "r+b") as f:
            f.seek(os.path.getsize(os.path.join(drv, z)) // 3)
            f.write(b"\x00\xff\x00\xff\x00")
        load().main(args(repo, tools, ssd, drv, "--phase2-min-hours", "0"))
        check("W7 damaged Drive copy at night 2: FAILED, nothing removed, still pending", "STATE      : FAILED" in latest(tools)
              and all_present(repo) and any(f.startswith("pending_") for f in os.listdir(ssd)))

        # W8 guards at night 1: no Drive / old bundle / no pin list / git lock -> HELD, nothing written
        for nm, kw, prep in (("no Drive", {}, lambda r, t, s, d: shutil.rmtree(os.path.dirname(d))),
                             ("bundle 72 h old", {"bundle_age_h": 72}, None),
                             ("no pin list", {"pins": False}, None),
                             ("git lock", {}, lambda r, t, s, d: open(os.path.join(r, ".git", "index.lock"), "w").close())):
            repo, tools, ssd, drv = build(os.path.join(base, "w8" + nm.replace(" ", "")), **kw)
            if prep:
                prep(repo, tools, ssd, drv)
            load().main(args(repo, tools, ssd, drv))
            check("W8 %s: HELD, nothing removed, no zip" % nm, "STATE      : HELD" in latest(tools) and all_present(repo)
                  and not (os.path.isdir(ssd) and any(f.endswith(".zip") for f in os.listdir(ssd))))

        # W9 the Drive copy arrives damaged at night 1: FAILED, last_ok kept, no .part; retried after 7 days only
        repo, tools, ssd, drv = build(os.path.join(base, "w9"))
        m = load()
        real = m.shutil.copyfile

        def bad_copy(s, d):
            real(s, d)
            with open(d, "r+b") as f:
                f.seek(os.path.getsize(d) // 3)
                f.write(b"\x00\xff\x00\xff")
        m.shutil.copyfile = bad_copy
        try:
            m.main(args(repo, tools, ssd, drv))
        finally:
            m.shutil.copyfile = real
        lt = latest(tools)
        check("W9a damaged copy at night 1: FAILED, nothing removed, nothing pending", "STATE      : FAILED" in lt and all_present(repo)
              and not any(f.startswith("pending_") for f in os.listdir(ssd)) and "last_ok    : never" in lt)
        check("W9b no .part left on either side", not any(f.endswith(".part") for d in (ssd, drv) for f in os.listdir(d)))
        nz = len([f for f in os.listdir(ssd) if f.endswith(".zip")])
        load().main(args(repo, tools, ssd, drv))
        check("W9c the next night does not try again (7-day wait)", len([f for f in os.listdir(ssd) if f.endswith(".zip")]) == nz
              and "STATE      : FAILED" in latest(tools))

        # W10 a write error in the zip removes the .part
        repo, tools, ssd, drv = build(os.path.join(base, "w10"))
        m = load()
        real_open = m.zipfile.ZipFile.open
        calls = [0]

        def bad_open(self, name, mode="r", *a, **k):
            if mode == "w":
                calls[0] += 1
                if calls[0] == 3:
                    raise OSError("disk went away")
            return real_open(self, name, mode, *a, **k)
        m.zipfile.ZipFile.open = bad_open
        try:
            m.main(args(repo, tools, ssd, drv))
        finally:
            m.zipfile.ZipFile.open = real_open
        check("W10 a zip that fails mid-way leaves no .part and removes nothing", all_present(repo)
              and not any(f.endswith(".part") for f in os.listdir(ssd)) and "STATE      : FAILED" in latest(tools))

        # W11 the repository index cannot be written at night 2: folders gone, LATEST and the SSD index still written
        repo, tools, ssd, drv = build(os.path.join(base, "w11"))
        load().main(args(repo, tools, ssd, drv))
        os.makedirs(os.path.join(repo, "deploy_kits", "KIT_ARCHIVE_INDEX.txt"))
        load().main(args(repo, tools, ssd, drv, "--phase2-min-hours", "0"))
        lt = latest(tools)
        check("W11 index unwritable: LATEST says OK with a note, SSD index written", "STATE      : OK" in lt
              and "repository index not written" in lt and os.path.exists(os.path.join(ssd, "KIT_ARCHIVE_INDEX.tsv")))

        # W12 a folder with an unreadable file is kept at night 1
        repo, tools, ssd, drv = build(os.path.join(base, "w12"))
        m = load()
        real_md5 = m.md5_file

        def md5_fail(p):
            if "S100_OLD_A" in p:
                raise OSError("locked")
            return real_md5(p)
        m.md5_file = md5_fail
        m.main(args(repo, tools, ssd, drv))
        P = json.load(open(os.path.join(ssd, [f for f in os.listdir(ssd) if f.startswith("pending_")][0])))
        check("W12 an unreadable folder is KEPT, the rest zipped", "deploy_kits/S100_OLD_A" not in P["folders"]
              and "deploy_kits/S114_OLDDOCREF" in P["folders"] and "a file could not be read" in latest(tools))

        # W14 night 2 reads the guards and keep rules AGAIN
        repo, tools, ssd, drv = build(os.path.join(base, "w14"))
        load().main(args(repo, tools, ssd, drv))
        open(os.path.join(repo, ".git", "index.lock"), "w").close()
        load().main(args(repo, tools, ssd, drv, "--phase2-min-hours", "0"))
        check("W14a a guard at night 2 (git lock): HELD, nothing removed", "STATE      : HELD" in latest(tools) and all_present(repo))
        os.remove(os.path.join(repo, ".git", "index.lock"))
        with open(os.path.join(repo, "CLAUDE.md"), "a") as f:
            f.write("see deploy_kits/S100_OLD_A/\n")
        load().main(args(repo, tools, ssd, drv, "--phase2-min-hours", "0"))
        dk = os.path.join(repo, "deploy_kits")
        check("W14b a folder pointed at since night 1 is KEPT at night 2, the rest removed",
              os.path.exists(os.path.join(dk, "S100_OLD_A")) and not os.path.exists(os.path.join(dk, "S114_OLDDOCREF"))
              and "now pointed at" in latest(tools))

        # W15 a subfolder that cannot be listed: the folder is KEPT, never zipped short
        repo, tools, ssd, drv = build(os.path.join(base, "w15"))
        m = load()
        real_sd = os.scandir

        def sd(p="."):
            if str(p).replace(os.sep, "/").endswith("S100_OLD_A/sub"):
                raise PermissionError("cannot list")
            return real_sd(p)
        os.scandir = sd
        try:
            m.main(args(repo, tools, ssd, drv))
        finally:
            os.scandir = real_sd
        P = json.load(open(os.path.join(ssd, [f for f in os.listdir(ssd) if f.startswith("pending_")][0])))
        check("W15 an unlistable subfolder: the folder KEPT, not zipped", "deploy_kits/S100_OLD_A" not in P["folders"]
              and "deploy_kits/S114_OLDDOCREF" in P["folders"])

        # W16 a pending list whose Drive zip is gone: FAILED nightly, set aside after 14 days
        repo, tools, ssd, drv = build(os.path.join(base, "w16"))
        load().main(args(repo, tools, ssd, drv))
        z = [f for f in os.listdir(drv) if f.endswith(".zip")][0]
        os.remove(os.path.join(drv, z))
        pj = [f for f in os.listdir(ssd) if f.startswith("pending_")][0]
        load().main(args(repo, tools, ssd, drv, "--phase2-min-hours", "0"))
        check("W16a Drive zip gone: FAILED, nothing removed", "STATE      : FAILED" in latest(tools) and all_present(repo))
        t = time.time() - 15 * 86400
        os.utime(os.path.join(ssd, pj), (t, t))
        load().main(args(repo, tools, ssd, drv, "--phase2-min-hours", "0"))
        check("W16b after 14 days: ABANDONED, nothing removed", "STATE      : ABANDONED" in latest(tools) and all_present(repo)
              and any(f.startswith("abandoned_") for f in os.listdir(ssd)))

        # W17 a run lock: a fresh lock holds, an old one is cleared
        repo, tools, ssd, drv = build(os.path.join(base, "w17"))
        open(os.path.join(tools, "kit_archive.lock"), "w").close()
        load().main(args(repo, tools, ssd, drv))
        check("W17a a fresh lock: nothing done", not os.path.isdir(ssd) and all_present(repo))
        t = time.time() - 7 * 3600
        os.utime(os.path.join(tools, "kit_archive.lock"), (t, t))
        load().main(args(repo, tools, ssd, drv))
        check("W17b a 7-hour-old lock is cleared and the run goes on", "STATE      : ZIPPED" in latest(tools)
              and not os.path.exists(os.path.join(tools, "kit_archive.lock")))

        # W18 the CURRENT Register or Runbook missing: HELD
        repo, tools, ssd, drv = build(os.path.join(base, "w18"))
        os.remove(os.path.join(repo, "deploy_kits", "KB_canon_all", "KB_Register_v9_S900close.md"))
        load().main(args(repo, tools, ssd, drv))
        check("W18 no CURRENT Register: HELD", "STATE      : HELD" in latest(tools) and all_present(repo))

        # W19 a pointer in another letter case still keeps the folder (Windows ignores case)
        repo, tools, ssd, drv = build(os.path.join(base, "w19"))
        with open(os.path.join(repo, "CLAUDE.md"), "a") as f:
            f.write("old copy: DEPLOY_KITS\\s100_old_a\\README.md\n")
        load().main(args(repo, tools, ssd, drv))
        P = json.load(open(os.path.join(ssd, [f for f in os.listdir(ssd) if f.startswith("pending_")][0])))
        check("W19 a pointer in another letter case keeps the folder", "deploy_kits/S100_OLD_A" not in P["folders"])

        # W20 the SSD and Drive folders the same place: HELD (one copy is not two)
        repo, tools, ssd, drv = build(os.path.join(base, "w20"))
        load().main(args(repo, tools, ssd, ssd))
        check("W20 SSD = Drive: HELD, nothing written", "STATE      : HELD" in latest(tools) and all_present(repo)
              and not os.path.isdir(ssd))

        # W13 a cp1252 console never breaks the report
        code = "import importlib.util,sys;s=importlib.util.spec_from_file_location('k',%r);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);m.safe_print('na\\u00efve \\u00b7 \\u2192')" % KA
        p = subprocess.run([sys.executable, "-c", code], env=dict(os.environ, PYTHONIOENCODING="cp1252"), capture_output=True)
        check("W13 non-ASCII text on a cp1252 console prints", p.returncode == 0, p.stderr[-120:])
    finally:
        for dp, dn, fn in os.walk(base):
            for x in fn:
                try:
                    os.chmod(os.path.join(dp, x), stat.S_IWRITE | stat.S_IREAD)
                except OSError:
                    pass
        shutil.rmtree(base, ignore_errors=True)
    bad = [n for n, ok in res if not ok]
    print("WALK %d/%d %s" % (len(res) - len(bad), len(res), "ALL PASS" if not bad else "FAIL: " + ", ".join(bad)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
