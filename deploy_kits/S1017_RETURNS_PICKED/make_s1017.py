"""make_s1017.py -- builds the TO files of kit S1017_RETURNS_PICKED from the FROM files (exact replacements, each found exactly once)."""
import os, sys
H = os.path.dirname(os.path.abspath(__file__))
P = os.path.join(H, "parts")


def part(n):
    return open(os.path.join(P, n), encoding="utf-8").read()


def rep(s, old, new, name):
    c = s.count(old)
    if c != 1:
        sys.exit("ANCHOR %s found %d times" % (name, c))
    return s.replace(old, new, 1)


def build_pr():
    s = open(os.path.join(H, "from", "purchase_return.py"), encoding="utf-8").read()
    s = rep(s, "Switch: setting preturn.on (1); 0 = no section drawn, every door 409. No phone number, no patient detail is read or printed here.\"\"\"\n",
            part("pr_doc.txt"), "doc")
    s = rep(s, "import json\nimport re\n", "import json\nimport os\nimport re\n", "import")
    s = rep(s, 'VERSION = "1.0"', 'VERSION = "1.1"', "version")
    s = rep(s, part("pr_ensure_old.txt"), part("pr_ensure_new.txt"), "ensure")
    s = rep(s, part("pr_msg_old.txt"), part("pr_msg_new.txt"), "msg")
    s = rep(s, part("pr_add_old.txt"), part("pr_add_new.txt"), "add")
    s = rep(s, part("pr_act_old.txt"), part("pr_act_new.txt"), "act")
    s = rep(s, part("pr_state_old.txt"), part("pr_state_new.txt"), "state")
    s = rep(s, part("pr_rec_old.txt"), part("pr_rec_new.txt"), "reception")
    s = rep(s, part("pr_js1_old.txt"), part("pr_js1_new.txt"), "js1")
    s = rep(s, part("pr_js2_old.txt").rstrip("\n"), part("pr_js2_new.txt").rstrip("\n"), "js2")
    s = rep(s, part("pr_js3_old.txt"), part("pr_js3_new.txt"), "js3")
    s = rep(s, part("pr_back_old.txt").rstrip("\n"), part("pr_back_new.txt").rstrip("\n"), "back")
    s = rep(s, part("pr_door_old.txt"), part("pr_door_new.txt"), "door")
    s = rep(s, part("pr_slip_old.txt"), part("pr_slip_new.txt"), "slip")
    s = rep(s, "# ------------------------------------------------------------------ the doors\n",
            part("pr_block.txt") + "\n\n# ------------------------------------------------------------------ the doors\n", "block")
    return s


def build_append(name, partname):
    s = open(os.path.join(H, "from", name), encoding="utf-8").read()
    if "S1017" in s:
        sys.exit("%s already carries S1017" % name)
    return s.rstrip("\n") + "\n\n\n" + part(partname)


def build_vs():
    s = open(os.path.join(H, "from", "voucher_scan.py"), encoding="utf-8").read()
    old = "            no = vno(rno) or vno(r.get(\"bill_no\"))           # review: the number PRINTED on the paper wins over the link's\n"
    new = ("            if vt == \"RETURN\":                                  # S1017: a goods return slip (R-nnnn) is not a Marg voucher\n"
           "                continue\n" + old)
    s = rep(s, old, new, "vs")
    return s


if __name__ == "__main__":
    out = os.path.join(H, "to")
    os.makedirs(out, exist_ok=True)
    files = {"purchase_return.py": build_pr(), "voucher_scan.py": build_vs()}
    for name, partname in (("scan_register.py", "sr_block.txt"), ("amir_day.py", "ad_block.txt"), ("purchase_app.py", "pa_block.txt"),
                           ("claude_reader.py", "cr_block.txt")):
        if os.path.exists(os.path.join(P, partname)):
            files[name] = build_append(name, partname)
    for name, s in files.items():
        with open(os.path.join(out, name), "w", encoding="utf-8") as fh:
            fh.write(s)
        print("built", name)
