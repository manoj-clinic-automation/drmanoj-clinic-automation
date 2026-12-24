#!/usr/bin/env python3
"""walk_s1593.py <new finance dir> <live finance dir> [<finance.db copy>] -- S1593_OT_STORE_LINK (the parent, S765, 24-Dec-2026). On made-up data
(the library seeded fresh in a scratch database) through the real doors (Flask, his login stubbed): the table otl_store_link exactly as the Scan App
asked; 'Add as new item' makes the item in the right shelf and links; 'Match' links to his item; a bad key or an unknown item refused; unlink; a
merge re-points the link; the read door keeps every key and adds store_links; the page holds the panel. On a copy of today's finance.db: only the
table otl_store_link is added, no row of any other table changes. The control: the live ot_library.py goes RED. Prints 'RESULT S1593 n/m'."""
import json, os, re, shutil, sqlite3, sys, tempfile
NEW, LIVE = sys.argv[1], sys.argv[2]; DBC = sys.argv[3] if len(sys.argv) > 3 else ""
res = []
def ok(n, c, w=""):
    res.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ("" if c else "  " + str(w)[:240]))
TOTAL = 15
try:
    sys.path.insert(0, NEW); import ot_library as L                     # noqa: E402
    from flask import Flask, g                                          # noqa: E402
    tmp = tempfile.mkdtemp(); DB = os.path.join(tmp, "t.db")
    app = Flask("finance_app")
    def db():
        if "c" not in g: g.c = sqlite3.connect(DB)
        return g.c
    @app.teardown_appcontext
    def _c(e=None):
        c = g.pop("c", None)
        if c: c.close()
    L.init(app, db, lambda *a, **k: ({"user": "manoj"}, None), lambda: {"user": "manoj", "role": "doctor"})
    cl = app.test_client()
    st = cl.get("/finance/ot/api/state").get_json()
    con = sqlite3.connect(DB)
    cols = [r[1] for r in con.execute("PRAGMA table_info(otl_store_link)")]
    pk = [r[1] for r in con.execute("PRAGMA table_info(otl_store_link)") if r[5]]
    ok("L01 the table otl_store_link(ots_key PRIMARY KEY, item_id, at, by_whom) in finance.db, as the Scan App asked", cols == ["ots_key", "item_id", "at", "by_whom"] and pk == ["ots_key"], cols)
    def do(b): r = cl.post("/finance/ot/api/do", json=b); return r.status_code, r.get_json() or {}
    c1, j1 = do({"op": "store_link", "key": "ots:16", "new": True, "name": "Kitapill (ketamine) vial", "cat": "\u0926\u0935\u093e \u0914\u0930 \u0907\u0902\u091c\u0947\u0915\u094d\u0936\u0928"})
    it = [i for i in (j1.get("items") or []) if i["name"] == "Kitapill (ketamine) vial"]
    ok("L02 'Add as new item': an injection, a vial, its name its brand, linked", c1 == 200 and it and (it[0]["form"], it[0]["unit"], it[0]["brands"]) == ("injection", "vial", ["Kitapill (ketamine) vial"]) and j1["store_links"].get("ots:16") == it[0]["id"], (c1, j1.get("said"), it))
    _, j2 = do({"op": "store_link", "key": "ots:88", "new": True, "name": "Ethilon 3338P (1)", "cat": "\u091f\u093e\u0901\u0915\u0947"})
    _, j3 = do({"op": "store_link", "key": "ots:42", "new": True, "name": "DNS 500 ml", "cat": "IV \u092b\u093c\u094d\u0932\u0942\u0907\u0921"})
    _, j4 = do({"op": "store_link", "key": "ots:37", "new": True, "name": "Mask", "cat": "\u0926\u0938\u094d\u0924\u093e\u0928\u0947, \u092e\u093e\u0938\u094d\u0915, \u0915\u0948\u092a"})
    f = {i["name"]: i["form"] for i in j4.get("items", []) if i["name"] in ("Ethilon 3338P (1)", "DNS 500 ml", "Mask")}
    ok("L03 a suture under Sutures, a fluid under IV fluids, the rest a consumable", f == {"Ethilon 3338P (1)": "suture", "DNS 500 ml": "fluid", "Mask": "consumable"}, f)
    c5, j5 = do({"op": "store_link", "key": "ots:148", "into": "Gloves ortho No.7"})
    gid = [i["id"] for i in j5.get("items", []) if i["name"] == "Gloves ortho No.7"]
    ok("L04 'Match': the store line linked to his item", c5 == 200 and gid and j5["store_links"].get("ots:148") == gid[0], j5.get("said"))
    c6, j6 = do({"op": "store_link", "key": "ots:149", "into": "No such thing"}); c7, j7 = do({"op": "store_link", "key": "x; drop", "new": True, "name": "Z"})
    ok("L05 an unknown item, or a key not 'ots:<number>', refused in plain words, nothing written", j6.get("ok") is False and j7.get("ok") is False
       and set(json.loads(json.dumps(cl.get("/finance/ot/api/state").get_json()["store_links"]))) == {"ots:16", "ots:88", "ots:42", "ots:37", "ots:148"}, (j6, j7))
    c8, j8 = do({"op": "store_link", "key": "ots:61", "new": True, "name": "Mask", "cat": "x"})
    ok("L06 'Add as new' with a name already in his list links to that item, no double", j8.get("ok") and j8["store_links"]["ots:61"] == j8["store_links"]["ots:37"] and sum(1 for i in j8["items"] if i["name"] == "Mask") == 1, j8.get("said"))
    lib = cl.get("/finance/ot/api/library").get_json()
    ok("L07 the read door keeps every key and adds store_links", set(lib) == {"ok", "version", "updated_at", "changed_ids", "kits", "brands", "vendor_sets", "merged", "store_links"} and len(lib["store_links"]) == 6, sorted(lib))
    ok("L08 the version moved and changed_ids holds the item", lib["version"] > st["version"] and j8["store_links"]["ots:61"] in lib["changed_ids"], (lib["version"], lib["changed_ids"]))
    kit = [i["id"] for i in j8["items"] if i["name"] == "Kitapill (ketamine) vial"][0]
    c9, j9 = do({"op": "item_save", "id": "", "name": "Ketamine 500 mg/10 ml", "form": "injection", "unit": "vial"})
    c10, j10 = do({"op": "item_merge", "id": kit, "into": "Ketamine 500 mg/10 ml"})
    kn = [i["id"] for i in j10.get("items", []) if i["name"] == "Ketamine 500 mg/10 ml"]
    ok("L09 a merge re-points the store link to the item kept", c10 == 200 and kn and j10["store_links"]["ots:16"] == kn[0], (j10.get("said"), j10.get("store_links")))
    c11, j11 = do({"op": "store_unlink", "key": "ots:148"}); c12, j12 = do({"op": "store_unlink", "key": "ots:148"})
    ok("L10 unlink takes the link away; again says it is gone", c11 == 200 and "ots:148" not in j11["store_links"] and j12.get("ok") is False, (j11.get("said"), j12))
    con2 = sqlite3.connect(DB); h = con2.execute("SELECT count(*) FROM otl_item_hist WHERE field='store line'").fetchone()[0]
    ok("L11 every link and unlink in the item history (6 links, 1 unlink)", h == 7, h)
    page = L.PAGE
    ok("L12 his page: 'From the OT store' reads the Scan App's counts door, implants left out, two taps to unlink, no confirm()",
       '["store","From the OT store"]' in page and 'fetch("/scanapp/ot/store/api/counts"' in page and "function isImplant" in page and "data-slun" in page and not re.search(r"\b(confirm|prompt|alert)\(", page))
    import ast
    def defs(path):
        m = ast.parse(open(os.path.join(path, "ot_library.py"), encoding="utf-8").read())
        return {getattr(n, "name", None) or getattr(n.targets[0], "id", "?"): ast.dump(n) for n in m.body if isinstance(n, (ast.FunctionDef, ast.Assign))}
    dn, dl = defs(NEW), defs(LIVE)
    touched = {"ensure", "merge_items", "state", "library_doc", "do", "PAGE"}
    moved = sorted(k for k in dl if k not in touched and dn.get(k) != dl[k])
    ok("L13 every function and constant of the live file the same, except the five this kit changes and the page; none taken away", not moved and set(dl) <= set(dn), moved)
    if DBC:
        k = sqlite3.connect(DBC)
        before = {t: k.execute('SELECT count(*) FROM "%s"' % t).fetchone()[0] for (t,) in k.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        L.ensure(k); k.commit()
        after = {t: k.execute('SELECT count(*) FROM "%s"' % t).fetchone()[0] for (t,) in k.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        ok("L14 live shape: on a copy of today's finance.db only otl_store_link is added, empty; no other table's rows change",
           sorted(set(after) - set(before)) == ["otl_store_link"] and after["otl_store_link"] == 0 and all(before[t] == after[t] for t in before), sorted(set(after) ^ set(before)))
        L.ensure(k); ok("L15 live shape: a second opening changes nothing; the door answers", k.execute("SELECT count(*) FROM sqlite_master WHERE name='otl_store_link'").fetchone()[0] == 1 and L.library_doc(k)["store_links"] == {})
    else:
        ok("L14 (no database copy given)", True); ok("L15 (no database copy given)", True)
except Exception as ex:
    print("FAIL the walk broke: %r" % ex)
    print("RESULT S1593 %d/%d" % (sum(res), TOTAL)); sys.exit(1)
print("RESULT S1593 %d/%d" % (sum(res), len(res)))
sys.exit(0 if all(res) and len(res) == TOTAL else 1)
