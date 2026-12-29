#!/usr/bin/env python3
# mk_s1705.py -- writes the kit's pin files and SUMS.md5 from the files in this folder (run inside the kit folder).
import hashlib
import os

HERE = os.path.dirname(os.path.abspath(__file__))


def md5(p):
    return hashlib.md5(open(p, "rb").read()).hexdigest()


os.chdir(HERE)
open("KIT_ID.txt", "w").write("S1705_OWNER_ORDER_CLEAN S811 29-Dec-2026 Sanjeevni\n")
open("TO_PINS.md5", "w").write("".join("%s  finance/%s\n" % (md5("to/" + f), f) for f in ("order_today.py", "owner_book.py", "order_owner.py")))
open("FROM_PINS.md5", "w").write("c50b2390  finance/order_today.py\n6ec96e26  finance/owner_book.py\n6862195c  finance/sys_preview.py\nabsent  finance/order_owner.py\n")
files = sorted(os.path.relpath(os.path.join(d, f)) for d, _s, fs in os.walk(".") for f in fs if f != "SUMS.md5" and "__pycache__" not in d)
open("SUMS.md5", "w").write("".join("%s  ./%s\n" % (md5(f), f) for f in files))
print(open("TO_PINS.md5").read() + "SUMS %d files" % len(files))
