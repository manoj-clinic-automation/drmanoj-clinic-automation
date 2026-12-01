"""make_s1050.py -- S1050_FULL_MOBILE (S588, 01-Dec-2026; his 17:53 "full mobile numbers reach the server, the follow-up tracker lives
on the server itself"): push_patient_join.py = its exact FROM bytes with four exact replacements (each anchor must occur once).
The patient workbook carries the full ten-digit mobile in a 'mobile' column, which finance_patient_sync.py already reads into
patient_ref.mobile (the owner's ruling of 31-Aug, D356). Nothing else changes: the fingerprint and last four still travel.
usage: python make_s1050.py <from_dir (flat)> <out_dir>"""
import hashlib, os, sys
FROM = {"push_patient_join.py": "7d3d9ef331c8cf371e27d09a858d0e31"}
EDITS = [
    ('**A FULL MOBILE NUMBER NEVER LEAVES THIS PC.**\n',
     '**A FULL MOBILE NUMBER NEVER LEAVES THIS PC.** -- superseded on the owner\'s ruling of 31-Aug (D356) and his 01-Dec\n'
     '17:53 word (S1050): the tracker runs on the server itself, and the full number now travels in a `mobile` column\n'
     'to patient_ref.mobile, beside the fingerprint and the last four (which stay the matching keys).\n'),
    ('MASTER_COLS = ["clinic_id", "patient_uid", "name", "mobile_fp", "mobile_last4",\n',
     'MASTER_COLS = ["clinic_id", "patient_uid", "name", "mobile_fp", "mobile_last4", "mobile",\n'),
    ('                    m10[-4:] if m10 else "",\n',
     '                    m10[-4:] if m10 else "",\n                    m10,                                    # S1050: the full number (D356)\n'),
    ('    check("the master header is the shape the VPS expects", len(MASTER_COLS) == 14)\n',
     '    check("the master header is the shape the VPS expects", len(MASTER_COLS) == 15 and MASTER_COLS[5] == "mobile")\n'),
    ('        print("\\nNo full mobile number is among them. Run again with --push to send.")\n',
     '        print("\\nThe full mobile travels in the mobile column (D356). Run again with --push to send.")\n'),
]
def main(fd, od):
    os.makedirs(od, exist_ok=True)
    for n, h in FROM.items():
        with open(os.path.join(fd, n), "rb") as fh:
            b = fh.read()
        if hashlib.md5(b).hexdigest() != h:
            sys.exit("REFUSED %s: FROM is %s, expected %s" % (n, hashlib.md5(b).hexdigest()[:8], h[:8]))
        s = b.decode("utf-8")
        if "S1050" in s:
            sys.exit("REFUSED %s: S1050 already there" % n)
        for a, r in EDITS:
            if s.count(a) != 1:
                sys.exit("REFUSED %s: an anchor occurs %d times: %r" % (n, s.count(a), a[:50]))
            s = s.replace(a, r)
        t = s.encode("utf-8")
        with open(os.path.join(od, n), "wb") as fh:
            fh.write(t)
        print("%s  %s" % (hashlib.md5(t).hexdigest(), n))
if __name__ == "__main__":
    main(*sys.argv[1:3])
