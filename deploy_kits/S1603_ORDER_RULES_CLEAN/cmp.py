"""cmp.py OLD.json NEW.json [N] [ALLOW_ITEMS_FILE] -- every answer equal, or the differences named. Lists of lines (dicts with 'item') and
the stored lines (JSON text) compare by medicine; ALLOW_ITEMS_FILE (one name a line): differences on those medicines' lines, and the totals
of a vendor that carries one, are counted apart as ALLOWED (the S1603 pack families)."""
import json, sys
a, b = (json.load(open(p, encoding="utf-8")) for p in sys.argv[1:3])
N = int(sys.argv[3]) if len(sys.argv) > 3 else 40
ALLOW = set()
if len(sys.argv) > 4:
    ALLOW = {x.strip().upper() for x in open(sys.argv[4], encoding="utf-8") if x.strip()}
KNOWN = ("/on_order_none/", "/owner_state/settings/order.engine_source", "/owner_state/settings/order.in_transit_days",
         "/owner_state/settings/order.on_order_days", "/owner_state/settings/order.families", "/owner_state/version",
         "/inputs_note/families", "/inputs_note_kept/families", "/plan/inputs/families", "/plan_due/inputs/families", "/owner_state/model/inputs/families")


def norm(x):
    if isinstance(x, str) and x[:1] == "[" and x.endswith("]"):
        try:
            v = json.loads(x)
            if isinstance(v, list):
                return norm(v)
        except ValueError:
            return x
    if isinstance(x, list) and x and all(isinstance(e, dict) and "item" in e for e in x):
        d = {}
        for e in x:
            k = str(e["item"])
            while k in d:
                k += "+"
            d["@" + k] = norm(e)
        return d
    if isinstance(x, dict):
        return {k: norm(v) for k, v in x.items()}
    if isinstance(x, list):
        return [norm(v) for v in x]
    return x


a, b = norm(a), norm(b)
diffs = []


def walk(x, y, path):
    if type(x) != type(y):
        diffs.append((path, repr(x)[:150], repr(y)[:150]))
        return
    if isinstance(x, dict):
        for k in sorted(set(x) | set(y)):
            if k not in x or k not in y:
                diffs.append((path + "/" + k, repr(x.get(k, "<absent>"))[:150], repr(y.get(k, "<absent>"))[:150]))
            else:
                walk(x[k], y[k], path + "/" + k)
    elif isinstance(x, list):
        if len(x) != len(y):
            diffs.append((path + "#len", len(x), len(y)))
        for i, (p, q) in enumerate(zip(x, y)):
            walk(p, q, "%s[%d]" % (path, i))
    elif x != y:
        diffs.append((path, repr(x)[:150], repr(y)[:150]))


walk(a, b, "")


def allowed(path):
    if any(path.startswith(k) for k in KNOWN):
        return "known"
    up = path.upper()
    if any(("/@" + m + "/") in up + "/" or up.endswith("/@" + m) for m in ALLOW):
        return "family"
    return ""


fam_pre = set()
for d in diffs:
    if allowed(d[0]) == "family":
        cut = d[0].upper().find("/@")
        pre = d[0][:cut] if cut > 0 else d[0]
        for s in ("/lines", "/optional"):
            if pre.endswith(s):
                pre = pre[: -len(s)]
        fam_pre.add(pre)
    if d[0].startswith("/rows_after_") or d[0].startswith("/edits"):
        pass


def follows(path):
    """A vendor's (or a stored row's) total, the K-C shadow's value and the nightly's FAMILY_ORDER count follow the family lines."""
    if path in ("/family_order#len", "/kc_compute/value_p") or path.startswith("/family_order["):
        return True
    if path == "/kc_compute/interim_n" and fam_pre:                     # 27-Dec: two packs in one line -> one interim line fewer
        return True
    for suf in ("/total_p", "/optional_p", "/held", "/lines#len"):
        if path.endswith(suf) and path[: -len(suf)] in fam_pre:
            return True
    return False


for i, d in enumerate(diffs):
    if not allowed(d[0]) and follows(d[0]):
        diffs[i] = ("~" + d[0],) + tuple(d[1:])
ok_follow = [d for d in diffs if d[0].startswith("~")]
diffs = [d for d in diffs if not d[0].startswith("~")]
ok_known = [d for d in diffs if allowed(d[0]) == "known"]
ok_fam = [d for d in diffs if allowed(d[0]) == "family"]
rest = [d for d in diffs if not allowed(d[0])]
print("CMP %s: %d known (retired settings, the basis-less on-the-way), %d on family lines, %d following them (totals), %d OTHER"
      % (sys.argv[2].split("/")[-1], len(ok_known), len(ok_fam), len(ok_follow), len(rest)))
for d in rest[:N]:
    print("  OTHER", d)
if "-v" in sys.argv:
    for d in ok_fam[:N]:
        print("  FAM", d)
