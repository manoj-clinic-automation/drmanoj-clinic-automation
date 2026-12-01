"""make_s1028.py -- S1028_CLEAN_LIST (S582, 01-Dec-2026): records.py = its exact FROM bytes + the block. usage: python make_s1028.py <from_dir> <blocks> <out>"""
import hashlib, os, sys
FROM = {"records.py": "7c2f63dc2e72f627c6f610fd2d131206"}
def main(fd, bd, od):
    with open(os.path.join(fd, "records.py"), "rb") as fh:
        b = fh.read()
    if hashlib.md5(b).hexdigest() != FROM["records.py"]:
        sys.exit("REFUSED records.py: FROM is %s, expected 7c2f63dc" % hashlib.md5(b).hexdigest()[:8])
    s = b.decode("utf-8")
    if "S1028" in s or not s.endswith("    return items[:XRAY_BATCH], notes\n"):
        sys.exit("REFUSED records.py: its end is not S1025's, or S1028 is already there")
    with open(os.path.join(bd, "records.block.py"), "rb") as fh:
        t = (s + fh.read().decode("utf-8")).encode("utf-8")
    os.makedirs(od, exist_ok=True)
    with open(os.path.join(od, "records.py"), "wb") as fh:
        fh.write(t)
    print("%s  records.py" % hashlib.md5(t).hexdigest())
if __name__ == "__main__":
    main(*sys.argv[1:4])
