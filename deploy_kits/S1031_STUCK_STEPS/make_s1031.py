"""make_s1031.py -- S1031_STUCK_STEPS (S582, 01-Dec-2026): records.py = its exact FROM bytes + the block. usage: python make_s1031.py <from_dir> <blocks> <out>"""
import hashlib, os, sys
FROM = "b7773995afeffcd3e46146b696b461f9"
def main(fd, bd, od):
    with open(os.path.join(fd, "records.py"), "rb") as fh:
        b = fh.read()
    if hashlib.md5(b).hexdigest() != FROM:
        sys.exit("REFUSED records.py: FROM is %s, expected b7773995" % hashlib.md5(b).hexdigest()[:8])
    s = b.decode("utf-8")
    if "S1031" in s or "S1028_LAB_DAYS" not in s or not s.endswith("    return out\n"):
        sys.exit("REFUSED records.py: its end is not S1028's, or S1031 is already there")
    with open(os.path.join(bd, "records.block.py"), "rb") as fh:
        t = (s + fh.read().decode("utf-8")).encode("utf-8")
    os.makedirs(od, exist_ok=True)
    with open(os.path.join(od, "records.py"), "wb") as fh:
        fh.write(t)
    print("%s  records.py" % hashlib.md5(t).hexdigest())
if __name__ == "__main__":
    main(*sys.argv[1:4])
