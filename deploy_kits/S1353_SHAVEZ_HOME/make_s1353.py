"""make_s1353.py -- S1353: remakes /root/portal/portal.py from the LIVE bytes (F-2170: the kit carries only the pin of this
large file). FROM must be f6aa5cf2 (S1332's); the block portal_block_S1353.txt goes in once, before the one __main__ line.
usage: python3 make_s1353.py <portal.py FROM> <block.txt> <out>   -> prints the out md5"""
import hashlib, sys
FROM = "f6aa5cf2c5cdfbd67410f2aa5d319b7e"
src, blk, out = sys.argv[1:4]
b = open(src, "rb").read()
if hashlib.md5(b).hexdigest() != FROM:
    sys.exit("FROM_MISMATCH %s" % hashlib.md5(b).hexdigest())
s = b.decode("utf-8")
anchor = '\nif __name__ == "__main__":'
if s.count(anchor) != 1 or "S1353_USERS" in s:
    sys.exit("ANCHOR")
s = s.replace(anchor, "\n" + open(blk, encoding="utf-8").read().rstrip("\n") + "\n\n" + anchor, 1)
open(out, "wb").write(s.encode("utf-8"))
print(hashlib.md5(s.encode("utf-8")).hexdigest())
