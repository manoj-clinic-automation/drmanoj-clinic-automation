"""walk_s1638 (AF-51 half): code_bundle.py ships the money road's sibling -- on a made-up root, a fake Drive, the real 26-Dec bundle."""
import hashlib, importlib.util, os, shutil, sys, tarfile, tempfile
CODE, BUNDLE, DB = sys.argv[1], sys.argv[2], sys.argv[3]
R = tempfile.mkdtemp(prefix="w1638r_"); os.makedirs(R + "/root/finance"); os.makedirs(R + "/root/state_backup")
shutil.copy(DB, R + "/root/finance/finance.db"); os.environ["ROOT"] = R
s = importlib.util.spec_from_file_location("cb", os.path.join(CODE, "code_bundle.py")); cb = importlib.util.module_from_spec(s); s.loader.exec_module(cb)
res = []
def ok(n, c, w=""):
    res.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ("" if c else "  -- " + str(w)[:300]))
class FakeDrive:
    def __init__(self, names): self.f = {n: {"id": "id_" + n, "name": n} for n in names}; self.up = {}
    def list(self, fid): return list(self.f.values())
    def update_content(self, fid, path): self.up[fid] = open(path, "rb").read()
    def get(self, fid): return {"md5Checksum": hashlib.md5(self.up[fid]).hexdigest()}
    def patch_meta(self, fid, body): pass
logs = []
cb.log = lambda *a: logs.append(" ".join(str(x) for x in a))
summ = {"files": 667, "tar_md5": "x", "finance_app_md5": "y"}
d = FakeDrive(["code_nightly.MD5SUMS", "finance_summary.json", "code_money_road.tar.gz"])
cb.s758_siblings(d, "fid", BUNDLE, summ)
ok("R01 three siblings shipped", sorted(d.up) == ["id_code_money_road.tar.gz", "id_code_nightly.MD5SUMS", "id_finance_summary.json"], (sorted(d.up), logs))
road = os.path.join(R, "road_check.tar.gz"); open(road, "wb").write(d.up.get("id_code_money_road.tar.gz", b""))
names, same, man = [], False, ""
try:
  with tarfile.open(BUNDLE, "r:gz") as b, tarfile.open(road, "r:gz") as t:
    names = t.getnames()
    same = all(hashlib.md5(t.extractfile(n).read()).digest() == hashlib.md5(b.extractfile(n).read()).digest() for n in getattr(cb, "S1638_FILES", ("x",)))
    man = t.extractfile("MONEY_ROAD.md5").read().decode()
except Exception as ex:
    man = "not shipped: %s" % type(ex).__name__
ok("R02 the seven files, byte-equal to the bundle's", same and len([n for n in names if n.startswith("root/")]) == 7, names)
ok("R03 its manifest names each with the bundle's md5", all(n in man for n in getattr(cb, "S1638_FILES", ("x",))) and "Missing: none" in man, man[:300])
ok("R04 under 1 MB (the auditor's channel takes 10)", 0 < len(d.up.get("id_code_money_road.tar.gz", b"")) < 1024 * 1024)
logs.clear(); d2 = FakeDrive(["code_nightly.MD5SUMS", "finance_summary.json"])
cb.s758_siblings(d2, "fid", BUNDLE, summ)
ok("R05 no slot yet: a WARNING line, the two old siblings still shipped", len(d2.up) == 2 and any("code_money_road.tar.gz" in x and "missing" in x for x in logs), logs)
class Boom(FakeDrive):
    def update_content(self, fid, path):
        if "road" in fid: raise IOError("drive refused")
        FakeDrive.update_content(self, fid, path)
logs.clear(); d3 = Boom(["code_nightly.MD5SUMS", "finance_summary.json", "code_money_road.tar.gz"])
cb.s758_siblings(d3, "fid", BUNDLE, summ)
ok("R06 a refused upload is a WARNING, never the run's failure", len(d3.up) == 2 and any("S1638 WARNING" in x for x in logs), logs)
ok("R07 no file of the road is left in the repository's way (the tar.gz stays in state_backup, 0600)",
   os.path.exists(os.path.join(R, "root/state_backup/code_money_road.tar.gz")) and oct(os.stat(os.path.join(R, "root/state_backup/code_money_road.tar.gz")).st_mode & 0o777) == "0o600")
shutil.rmtree(R, ignore_errors=True)
print("WALK road %d/%d" % (sum(res), len(res))); sys.exit(0 if all(res) else 1)
