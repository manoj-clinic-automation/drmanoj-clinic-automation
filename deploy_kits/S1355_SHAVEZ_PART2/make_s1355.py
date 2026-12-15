"""make_s1355.py -- S1355: remakes two large live files from their LIVE bytes (F-2170: the kit carries only their pins).
  calls_console.py (FROM 02020b44): cc_func_S1355.txt before 'def card_json(c):', cc_route_S1355.txt before the myrec route.
  staff_register.py (FROM c1dafdcf): sr_block_S1355.txt before the one __main__ line.
usage: python3 make_s1355.py <calls_console.py> <staff_register.py> <kitdir> <outdir>   -> prints 'cc <md5>' and 'sr <md5>'"""
import hashlib, os, sys
CC_FROM = "02020b449dd414aabfbb7aa21df1369a"
SR_FROM = "c1dafdcf5bb8e019628260018ac7d64d"
cc, sr, kd, od = sys.argv[1:5]
rd = lambda n: open(os.path.join(kd, n), encoding="utf-8").read()
def one(s, a, ins, tag):
    if s.count(a) != 1:
        sys.exit("ANCHOR " + tag)
    return s.replace(a, ins + a, 1)
b = open(cc, "rb").read()
if hashlib.md5(b).hexdigest() != CC_FROM:
    sys.exit("CC_FROM_MISMATCH %s" % hashlib.md5(b).hexdigest())
s = b.decode("utf-8")
if "s1355_netmissed" in s:
    sys.exit("CC_ALREADY")
s = one(s, "def card_json(c):\n", rd("cc_func_S1355.txt"), "cc1")
s = one(s, '        @app.route("/portal/console/api/myrec/<jk>", endpoint="s747_myrec")', rd("cc_route_S1355.txt"), "cc2")
o = s.encode("utf-8"); open(os.path.join(od, "calls_console.py"), "wb").write(o); print("cc", hashlib.md5(o).hexdigest())
b = open(sr, "rb").read()
if hashlib.md5(b).hexdigest() != SR_FROM:
    sys.exit("SR_FROM_MISMATCH %s" % hashlib.md5(b).hexdigest())
s = b.decode("utf-8")
if "S1355_USERS" in s:
    sys.exit("SR_ALREADY")
s = one(s, '\nif __name__ == "__main__":', "\n" + rd("sr_block_S1355.txt").rstrip("\n") + "\n\n", "sr1")
o = s.encode("utf-8"); open(os.path.join(od, "staff_register.py"), "wb").write(o); print("sr", hashlib.md5(o).hexdigest())
