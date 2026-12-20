#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1503.py <folder with the NEW lab files> <folder with the OLD lab files> [frame] [portal]
S1503_LAB_DOOR_FOLD (NK Pathology, session 744, 20-Dec-2026). The lab PC's and the DTH laptop's signed road, old door beside new:
every door asked the same things with keys made up here (Ed25519, signed by this walk's own code, checked against RFC 8032's
first vector), and _thin_names asked 400 made-up indexes. Old and new must answer alike, case for case. Then five mutants of
the new file (one folded part taken out each) must each answer differently somewhere -- else the walk proves nothing.
Every name, key and byte here is made up; nothing is read from or written to the live server. Last line: WALK equal/cases."""
import base64
import hashlib
import io
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile

# ---------------------------------------------------------------------------------------------------- Ed25519, signing side
P = 2 ** 255 - 19
L = 2 ** 252 + 27742317777372353535851937790883648493
D = -121665 * pow(121666, P - 2, P) % P
I = pow(2, (P - 1) // 4, P)


def _xr(y, s):
    x2 = (y * y - 1) * pow(D * y * y + 1, P - 2, P) % P
    x = pow(x2, (P + 3) // 8, P)
    if (x * x - x2) % P:
        x = x * I % P
    if x & 1 != s:
        x = P - x
    return x


GY = 4 * pow(5, P - 2, P) % P
G = (_xr(GY, 0), GY, 1, _xr(GY, 0) * GY % P)


def _add(a, b):
    A, B = (a[1] - a[0]) * (b[1] - b[0]) % P, (a[1] + a[0]) * (b[1] + b[0]) % P
    C, E = 2 * a[3] * b[3] * D % P, 2 * a[2] * b[2] % P
    e, f, g, h = B - A, E - C, E + C, B + A
    return (e * f % P, g * h % P, f * g % P, e * h % P)


def _mul(s, q):
    r = (0, 1, 1, 0)
    while s:
        if s & 1:
            r = _add(r, q)
        q, s = _add(q, q), s >> 1
    return r


def _enc(q):
    zi = pow(q[2], P - 2, P)
    x, y = q[0] * zi % P, q[1] * zi % P
    return (y | ((x & 1) << 255)).to_bytes(32, "little")


def _sec(seed):
    h = hashlib.sha512(seed).digest()
    a = int.from_bytes(h[:32], "little") & ((1 << 254) - 8) | (1 << 254)
    return a, h[32:], _enc(_mul(a, G))


def sign(seed, msg):
    a, pre, pub = _sec(seed)
    r = int.from_bytes(hashlib.sha512(pre + msg).digest(), "little") % L
    R = _enc(_mul(r, G))
    k = int.from_bytes(hashlib.sha512(R + pub + msg).digest(), "little") % L
    return R + ((r + k * a) % L).to_bytes(32, "little")


def pub_of(seed):
    return _sec(seed)[2]


V1 = bytes.fromhex("9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60")


def signer_ok():
    return pub_of(V1).hex() == "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a" and sign(V1, b"").hex() == (
        "e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e065224901555fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b")


# ---------------------------------------------------------------------------------------------------- one door, asked everything
K_LAB, K_DTH, K_JOB = hashlib.sha256(b"made-up lab").digest(), hashlib.sha256(b"made-up dth").digest(), hashlib.sha256(b"made-up job").digest()


def run(folder, out):
    tmp = tempfile.mkdtemp(prefix="w1503_")
    os.environ.update(LAB_HOME=tmp, LAB_DB=os.path.join(tmp, "lab.db"), LAB_DTH_DB=os.path.join(tmp, "dth", "lab.db"),
                      LAB_PUSH_STUB=os.path.join(tmp, "x"), LAB_DELTA_SPAWN="0", LAB_DISC_SINCE="off")
    with open(os.path.join(tmp, "lab_keys.txt"), "w") as fh:
        fh.write("# made up\n%s labpc\n%s dth laptop\n" % (pub_of(K_LAB).hex(), pub_of(K_DTH).hex()))
    with open(os.path.join(tmp, "lab_job_keys.txt"), "w") as fh:
        fh.write("%s owner pc\n" % pub_of(K_JOB).hex())
    sys.path.insert(0, folder)
    fa = type(sys)("finance_app")
    fa.current_user = lambda: {}
    sys.modules["finance_app"] = fa
    from flask import Flask
    import lab_door as LD
    app = Flask("w1503")
    LD.init(app, lambda: None)
    cl = app.test_client()
    res = []
    now = int(os.environ.get("W1503_NOW") or time.time())                  # one clock for old, new and the mutants

    def post(case, path, kind, key, name, body, ts=None, mtime="", sig=None, fresh=True):
        if fresh:
            del LD._hits[:]
        ts = str(now if ts is None else ts)
        msg = LD.upload_message(kind, ts, name, mtime, body) if hasattr(LD, "upload_message") else b""
        s = sig if sig is not None else sign(key, msg).hex()
        r = cl.post(path, data=body, headers={"X-Rx-Time": ts, "X-Rx-Sig": s, "X-Rx-Name": name, "X-Rx-Mtime": mtime})
        j = r.get_json(silent=True) or {}
        j.pop("server_time", None)
        j.pop("message", None) if j.get("status") in ("KEPT", "CLOCK") else None      # the clock's seconds are the real clock's
        res.append([case, r.status_code, j])

    def files():
        beat = [p for p in ("lab_heartbeat.json", "lab_heartbeat_dth.json") if os.path.isfile(os.path.join(tmp, p))]
        idx = {}
        try:
            idx = json.load(open(os.path.join(tmp, "incoming", "snapshots.json")))
        except Exception:                                                  # noqa: BLE001
            pass
        return [beat, sorted((n, bool(r.get("delta")), r.get("from"), r.get("bytes")) for n, r in idx.items()),
                sorted(os.listdir(os.path.join(tmp, "incoming"))) if os.path.isdir(os.path.join(tmp, "incoming")) else []]

    day = time.strftime("%Y%m%d", time.localtime(now))
    LN, DN = "labpc_%s_0600.zip" % day, "dthpc_%s_0600.zip" % day
    post("beat lab", "/finance/api/lab/heartbeat", "heartbeat", K_LAB, "", b'{"x": 1}')
    post("beat dth", "/finance/api/lab/heartbeat", "heartbeat", K_DTH, "", b'{"x": 2}')
    res.append(["beat files", 0, files()[0]])
    st = lambda nm, n=2: json.dumps({"parts": n}).encode()                    # noqa: E731
    for case, key, nm in (("status lab/lab", K_LAB, LN), ("status lab/dth", K_LAB, DN), ("status dth/dth", K_DTH, DN),
                          ("status dth/lab", K_DTH, LN), ("status lab/other", K_LAB, "xyz_%s_0600.zip" % day)):
        post(case, "/finance/api/lab/snap/status", "snap-status", key, nm, st(nm))
    blob = b"".join(hashlib.sha256(b"%d" % i).digest() for i in range(160)) + b"made up"
    a, b = blob[:3000], blob[3000:]
    for case, key, nm, body in (("part lab 1", K_LAB, LN + ".part001of002", a), ("part lab 2", K_LAB, LN + ".part002of002", b),
                                ("part dth on lab", K_DTH, LN + ".part001of002", a), ("part lab on dth", K_LAB, DN + ".part001of001", a),
                                ("part odd name", K_LAB, "labpc_x.zip.part001of001", a)):
        post(case, "/finance/api/lab/snap/part", "snap-part", key, nm, body)
    fin = lambda nm, n, data: json.dumps({"name": nm, "parts": n, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(), "agent": "w", "files": [{"name": "Lab.mdb", "bytes": 1}]}).encode()      # noqa: E731
    post("finish lab", "/finance/api/lab/snap/finish", "snap-finish", K_LAB, LN, fin(LN, 2, blob))
    post("status lab again", "/finance/api/lab/snap/status", "snap-status", K_LAB, LN, st(LN))
    zb = io.BytesIO()
    with zipfile.ZipFile(zb, "w") as z:
        z.writestr(zipfile.ZipInfo("DELTA.json", date_time=(2026, 12, 20, 6, 0, 0)), '{"made": "up"}')
    zd = zb.getvalue()
    post("part dth delta", "/finance/api/lab/snap/part", "snap-part", K_DTH, DN + ".part001of001", zd)
    post("finish dth delta", "/finance/api/lab/snap/finish", "snap-finish", K_DTH, DN, fin(DN, 1, zd))
    post("finish lab on dth", "/finance/api/lab/snap/finish", "snap-finish", K_LAB, DN, fin(DN, 1, zd))
    res.append(["kept", 0, files()[1:]])
    JN = time.strftime("%Y%m%dT%H%M%S", time.localtime(now + 19800 - time.localtime(now).tm_gmtoff)) + "_made_up.ps1"
    jb = b"Write-Output 'made up'"
    del LD._hits[:]
    r = cl.post("/finance/api/lab/jobs/submit", json={"name": JN, "sig": sign(K_JOB, LD.JOB_CONTEXT + JN.encode() + b"\n" + jb).hex(), "job": base64.b64encode(jb).decode()})
    res.append(["job submit", r.status_code, (r.get_json(silent=True) or {}).get("status")])
    for case, kind, key, path, nm, body in (("next lab", "jobs-next", K_LAB, "next", "", b""), ("next dth", "jobs-next", K_DTH, "next", "", b""),
                                            ("ack dth", "jobs-ack", K_DTH, "ack", JN, b"taken"), ("result dth", "job-result", K_DTH, "result", JN, b"r"),
                                            ("ack lab", "jobs-ack", K_LAB, "ack", JN, b"taken"), ("result lab", "job-result", K_LAB, "result", JN, b"done"),
                                            ("ack lab bad name", "jobs-ack", K_LAB, "ack", "nope.txt", b"taken")):
        post(case, "/finance/api/lab/jobs/" + path, kind, key, nm, body)
    post("bad signature", "/finance/api/lab/heartbeat", "heartbeat", K_LAB, "", b'{"x": 3}', sig="ab" * 64)
    post("wrong key's signature", "/finance/api/lab/heartbeat", "heartbeat", K_JOB, "", b'{"x": 3}')
    post("clock", "/finance/api/lab/heartbeat", "heartbeat", K_LAB, "", b'{"x": 3}', ts=now - 5000)
    post("headers", "/finance/api/lab/heartbeat", "heartbeat", K_LAB, "", b'{"x": 3}', ts="12")
    post("too big", "/finance/api/lab/snap/status", "snap-status", K_LAB, LN, b"x" * 9000)
    del LD._hits[:]
    LD._hits.extend([time.time()] * LD.RATE_PER_MIN)
    post("slow down", "/finance/api/lab/heartbeat", "heartbeat", K_LAB, "", b'{"x": 4}', fresh=False)
    del LD._hits[:]
    ts = str(int(time.time()))
    r = cl.post("/finance/api/lab/snap/list", json={"ts": ts, "sig": sign(K_JOB, LD.SNAP_LIST_CONTEXT + ts.encode()).hex()})
    j = r.get_json(silent=True) or {}
    res.append(["list", r.status_code, sorted((s.get("name"), s.get("present"), s.get("delta"), s.get("from")) for s in j.get("snapshots") or [])])
    os.rename(os.path.join(tmp, "lab_keys.txt"), os.path.join(tmp, "lab_keys.off"))
    post("no key", "/finance/api/lab/heartbeat", "heartbeat", K_LAB, "", b'{"x": 5}')
    # _thin_names, 400 made-up indexes
    rnd = random.Random(1503)
    T = 1800000000
    for k in range(400):
        idx, mt = {}, {}
        for _ in range(rnd.randint(0, 14)):
            pre = rnd.choice(("labpc_", "dthpc_", "labpc_", "dthpc_", "other_", "labpc"))
            d = rnd.choice(("20261218", "20261219", "20261220"))
            nm = "%s%s_%02d%02d.zip" % (pre, d, rnd.randint(7, 21), rnd.choice((0, 15, 30, 45)))
            if rnd.random() < 0.05:
                idx[nm] = "not a row"
            else:
                got = d if rnd.random() < 0.8 else "20240101"
                idx[nm] = {"received_ist": "%s-%s-%sT10:00:00" % (got[:4], got[4:6], got[6:]), **({"delta": True} if rnd.random() < 0.3 else {})}
            mt[nm] = rnd.choice((None, T - 3600, T - 5 * 3600, T - 7 * 3600, T - 47 * 3600, T - 49 * 3600, T - 200 * 3600))
        res.append(["thin %d" % k, 0, LD._thin_names(idx, T, mt.get)])
    with open(out, "w") as fh:
        json.dump(res, fh, sort_keys=True, default=str)
    shutil.rmtree(tmp, ignore_errors=True)


MUTANTS = (
    ("m1 S1312's refusal of another computer's names", 'if str(kind).startswith("snap-") and name and re.match(r"^(?:labpc|dthpc)_", name)',
     'if False and str(kind).startswith("snap-") and name and re.match(r"^(?:labpc|dthpc)_", name)'),
    ("m2 S1317's refusal of jobs to the DTH laptop", "if _is_dth(label) and kind in JOB_KINDS_S1317:", "if False:"),
    ("m3 S1317's thinning per computer", 'own = dict((n, r) for n, r in idx.items() if str(n).startswith(pre))',
     'own = dict((n, r) for n, r in idx.items() if str(n)[:6] in ("labpc_", "dthpc_")) if pre == "labpc_" else {}'),
    ("m4 S1312's small updates kept apart", 'deltas = set(n for n, r in own.items() if isinstance(r, dict) and r.get("delta"))', "deltas = set()"),
    ("m5 S1312's dthpc_ names", 'SNAP_NAME_RE = re.compile(r"^(?:labpc|dthpc)_\\d{8}_\\d{4}\\.zip$")', 'SNAP_NAME_RE = re.compile(r"^labpc_\\d{8}_\\d{4}\\.zip$")'),
)


def one(folder, tmp, tag):
    out = os.path.join(tmp, tag + ".json")
    p = subprocess.run([sys.executable, "-W", "ignore", "-B", os.path.abspath(__file__), "--run", folder, out], capture_output=True, text=True, timeout=300)
    if not os.path.isfile(out):
        print("RED %s did not run: %s" % (tag, (p.stderr or p.stdout).strip()[-300:]))
        return None
    return dict((c[0], c[1:]) for c in json.load(open(out)))


def main():
    if sys.argv[1:2] == ["--run"]:
        return run(sys.argv[2], sys.argv[3])
    NEW, OLD = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
    if not signer_ok():
        print("RED the walk's own signer is not RFC 8032's")
        print("WALK 0/1")
        return
    tmp = tempfile.mkdtemp(prefix="w1503m_")
    os.environ["W1503_NOW"] = str(int(time.time()))
    o, n = one(OLD, tmp, "old"), one(NEW, tmp, "new")
    if o is None or n is None:
        print("WALK 0/1")
        return
    eq = 0
    for k in o:
        if o[k] == n.get(k):
            eq += 1
        else:
            print("RED %s: old %s | new %s" % (k, json.dumps(o[k])[:200], json.dumps(n.get(k))[:200]))
    # the cases must mean something: the refusals and the keeps happened on the OLD door
    want = {"status lab/dth": 403, "status dth/lab": 403, "next dth": 403, "ack dth": 403, "result dth": 403, "part dth on lab": 403,
            "status lab/lab": 200, "status dth/dth": 200, "finish lab": 200, "finish dth delta": 200, "bad signature": 401, "clock": 401, "no key": 503, "slow down": 429}
    for k, v in want.items():
        if o.get(k, [None])[0] != v:
            print("RED the old door answers %s with %s, not %s: the case proves nothing" % (k, o.get(k, [None])[0], v))
            eq -= 1
    if not any(r for _c, (s, r) in [(k, v) for k, v in o.items() if k.startswith("thin ")] if r) or not any(x[1] for x in o["kept"][1][0]):
        print("RED the made-up indexes thin nothing, or no small update was kept: the thinning proves nothing")
        eq -= 1
    src = open(os.path.join(NEW, "lab_door.py"), encoding="utf-8").read()
    red = 0
    for tag, a, b in MUTANTS:
        if src.count(a) != 1:
            print("RED mutant %s: its anchor is not in the new file once" % tag)
            continue
        md = os.path.join(tmp, tag[:2])
        shutil.copytree(NEW, md, ignore=shutil.ignore_patterns("__pycache__", "*.db"))
        open(os.path.join(md, "lab_door.py"), "w", encoding="utf-8").write(src.replace(a, b))
        m = one(md, tmp, tag[:2])
        if m is not None and any(o[k] != m.get(k) for k in o):
            red += 1
        else:
            print("RED mutant %s answers like the old door: a part this walk cannot see" % tag)
    print("MUTANTS %d/%d red" % (red, len(MUTANTS)))
    shutil.rmtree(tmp, ignore_errors=True)
    print("WALK %d/%d" % (eq if red == len(MUTANTS) else min(eq, len(o) - 1), len(o)))


if __name__ == "__main__":
    main()
