#!/usr/bin/env python3
"""patch_s1665.py -- S1665_APPROVALS_PAGE_TEXT (the parent, S791, 26-Dec-2026). ONE route body in /root/finance/finance_app.py:
page_approvals() sends finance_approvals.html as a text answer instead of send_file, so once_save.after() can dress it (the owner's
day-entry saves reach S1663's covered doors with the once-only key). The file cannot travel in the repository (D1688), so the change
is applied in place under the installer's hash gate: the anchor below is the live file's own line (6f2b21db, the 26-Dec bundle = the pin).
    patch_s1665.py <src> <dst>      write dst = src with the one change (refuses unless the anchor is there exactly once and the new block absent)
    patch_s1665.py --check <file>   exit 0 when the file carries the change (new block once, old line gone), 1 otherwise
"""
import sys

OLD = '    return send_file(os.path.join(UI_DIR, "finance_approvals.html"))\n'
NEW = ('    # S1665: sent as a text answer, not send_file, so once_save.after() can dress the page (his day-entry saves reach\n'
       '    # S1663\'s covered doors with the once-only key); a send_file answer passes through untouched. Read fresh each time.\n'
       '    with open(os.path.join(UI_DIR, "finance_approvals.html"), "rb") as fh:\n'
       '        body = fh.read()\n'
       '    r = app.response_class(body, mimetype="text/html")\n'
       '    r.headers["Cache-Control"] = "no-cache"\n'
       '    return r\n')


def check(text):
    return text.count(NEW) == 1 and OLD not in text


def main(a):
    if len(a) == 3 and a[1] == "--check":
        with open(a[2], "r", encoding="utf-8") as f:
            t = f.read()
        return 0 if check(t) else 1
    if len(a) != 3:
        print(__doc__); return 2
    with open(a[1], "r", encoding="utf-8", newline="") as f:
        t = f.read()
    if t.count(OLD) != 1:
        print("patch_s1665: the anchor is not there exactly once (%d) -- nothing written" % t.count(OLD), file=sys.stderr); return 1
    if NEW in t:
        print("patch_s1665: the new block is already there -- nothing written", file=sys.stderr); return 1
    out = t.replace(OLD, NEW, 1)
    if not check(out) or len(out) != len(t) - len(OLD) + len(NEW):
        print("patch_s1665: the result does not read back as one change -- nothing written", file=sys.stderr); return 1
    with open(a[2], "w", encoding="utf-8", newline="") as f:
        f.write(out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
