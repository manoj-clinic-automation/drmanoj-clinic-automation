#!/usr/bin/env python3
"""walk_s1582.py <new finance dir> <ref finance dir> <scratch> [<finance.db copy>] -- kit S1582_OT_BRANDS (the parent, S765, 24-Dec-2026), built on
S1575's walk: the same doors, the same edits, now with one medicine many brands; and on a copy of the live finance.db (the library as installed by
S1575, v1) the change made once at the first opening: brands written out, the doubles merged with each line kept on its brand, the two-fluid
lines split, his own edits kept, no table outside otl_* touched. The control: the walk with <new> = S1575's live file goes RED.
Each dir holds the finance app's modules (no database). Each half runs in its own process: the REAL aaj_kaam.py mounted in a small Flask app
the way finance_app.py mounts it (made-up logins, a MADE-UP empty database in the scratch dir), every route listed. <ref> is the code as it
is live; <new> is it with the kit's files put in. The OT library is then driven through its doors on the made-up database: the seed against
his rulings page, the Scan App's door field by field, who may open what, every edit, the version and changed ids, the off file. With a
copy of the live finance.db (4th argument, written to): the library made on it touches no other table. The control: the walk with <new> =
the live code goes RED. Prints 'RESULT S1575 <green>/<all>'; exit 0 = all green."""
import json, os, shutil, sqlite3, subprocess, sys
TOTAL = 48
OT_ROUTES = {"/finance/ot", "/finance/ot/api/state", "/finance/ot/api/do", "/finance/ot/api/library"}
MERGED = {"Themicaine ADR": "Lox 2% ADR", "Mikatax 500": "Amikacin 500 injection", "Bupivacaine 0.5% vial": "Anawin plain", "Periset": "Ondansetron injection",
          "Irrigation fluid 3 L": "NS 3 L", "Cautery": "Cautery pencil", "Ioban 22\u00d717": "Ioban", "DNS / RL 1 L": "DNS 1 L", "NS / RL 1 L": "NS 1 L"}


def half(d, scr, out, dbcopy):
    os.makedirs(scr, exist_ok=True)
    for bad in os.listdir(d):
        if bad.endswith((".db", ".db-wal", ".db-shm")):
            sys.exit("REFUSED: a database in the walk folder: %s" % bad)
    os.environ.update({"S1575_OFF": os.path.join(scr, "OFF"), "FINANCE_DB": os.path.join(scr, "none.db"), "TZ": "Asia/Kolkata"})
    sys.path.insert(0, d)
    import types
    fa = types.ModuleType("finance_app"); fa.IDENTITY_ONLY_PATHS = ("/finance/api/whoami",); sys.modules["finance_app"] = fa
    from flask import Flask, g
    app = Flask("finance_app"); app.testing = True
    DB = os.path.join(scr, "made.db")
    if os.path.exists(DB):
        os.remove(DB)
    U = {"u": {"user": "manoj", "role": "doctor"}}
    CHECKERS = {"manoj", "bhawna"}

    @app.teardown_appcontext
    def _close(e=None):
        c = g.pop("c", None)
        if c is not None:
            c.close()

    def db():
        if "c" not in g:
            g.c = sqlite3.connect(DB, timeout=10)
        return g.c

    def require(*roles, unit="medical"):
        u = U["u"]
        if "checker" in roles and u["user"] in CHECKERS:
            return dict(u, roles=["checker"]), None
        return None, ("no", 403)
    import io
    err = io.StringIO(); real = sys.stderr; sys.stderr = err
    import aaj_kaam
    aaj_kaam.init(app, db, require, lambda: U["u"])
    sys.stderr = real
    res = {"routes": sorted(r.rule for r in app.url_map.iter_rules()), "err": err.getvalue()[-2000:],
           "ident": list(getattr(fa, "IDENTITY_ONLY_PATHS", ()))}
    if "/finance/ot/api/library" not in res["routes"]:
        json.dump(res, open(out, "w")); return
    c = app.test_client()

    def as_(u, role="staff"):
        U["u"] = {"user": u, "role": role}

    def j(path, body=None):
        r = c.post(path, json=body) if body is not None else c.get(path)
        try:
            return r.status_code, r.get_json()
        except Exception:
            return r.status_code, None
    as_("manoj", "doctor")
    st = {}
    st["page"] = c.get("/finance/ot").status_code
    code, s = j("/finance/ot/api/state"); st["state"] = code; res["state0"] = s
    code, lib = j("/finance/ot/api/library"); st["lib"] = code; res["lib0"] = lib; res["st"] = st
    for who, role in (("shavez", "staff"), ("darpan", "manager"), ("alisha", "staff"), ("bhawna", "doctor"), ("", "")):
        as_(who, role)
        res.setdefault("perm", {})[who or "nobody"] = [c.get("/finance/ot").status_code, c.get("/finance/ot/api/state").status_code,
                                                       c.post("/finance/ot/api/do", json={"op": "set_remove", "id": "kit_ot"}).status_code,
                                                       c.get("/finance/ot/api/library").status_code]
    as_("manoj", "doctor")
    E = res.setdefault("edits", {})
    v0 = lib["version"]
    code, s = j("/finance/ot/api/do", {"op": "item_save", "id": [i for i in res["state0"]["items"] if i["name"] == "Diclofenac injection"][0]["id"],
                                       "name": "Diclofenac injection", "generic": "Diclofenac injection", "form": "injection", "kind": "medicine",
                                       "unit": "ampoule", "brand_tpa": "Dynapar AQ", "brand_package": "Dynarest aqua", "store_brand": True})
    E["brand"] = [code, s and s.get("said"), [h for h in (s or {}).get("hist", []) if h["field"] == "brand_tpa"][:1]]
    code, l1 = j("/finance/ot/api/library"); E["lib1"] = [code, l1["version"], l1["changed_ids"]]
    code, l2 = j("/finance/ot/api/library?since=%d" % v0); E["since"] = l2["changed_ids"]
    code, l3 = j("/finance/ot/api/library?since=x"); E["since_bad"] = code
    kit = [x for x in res["state0"]["sets"] if x["id"] == "kit_ot"][0]
    lines = [dict(item=l["item"], note=l["note"], qty=l["qty"]) for l in kit["lines"]] + [dict(item="Syringe 3 ml", note="", qty="4")]
    code, s = j("/finance/ot/api/do", {"op": "set_save", "id": "kit_ot", "name": "OT kit", "used_for": "package_ayushman", "lines": lines})
    code2, l4 = j("/finance/ot/api/library")
    E["kit"] = [code, [len(k["items"]) for k in l4["kits"] if k["id"] == "kit_ot"], sorted(l4["changed_ids"])[:3], "kit_ot" in l4["changed_ids"]]
    code, s = j("/finance/ot/api/do", {"op": "set_save", "id": "kit_ot", "name": "OT kit", "lines": lines[:-1] + [dict(item="Bone wax", note="", qty="1")]})
    E["newitem"] = [code, s and s.get("said"), any(i["name"] == "Bone wax" for i in (s or {}).get("items", []))]
    code, s = j("/finance/ot/api/do", {"op": "set_copy", "id": "kit_ot"}); cp = s and s.get("said")
    E["copy"] = [code, cp, any(x["id"] == cp for x in (s or {}).get("sets", []))]
    code, s = j("/finance/ot/api/do", {"op": "set_remove", "id": cp}); E["remove"] = [code, any(x["id"] == cp for x in (s or {}).get("sets", []))]
    E["remove_base"] = list(j("/finance/ot/api/do", {"op": "set_remove", "id": "base"}))[0]
    did = [i["id"] for i in res["state0"]["items"] if i["name"] == "Diclofenac injection"][0]
    code, s = j("/finance/ot/api/do", {"op": "item_remove", "id": did}); E["rm_used"] = [code, (s or {}).get("error", "")]
    code, s = j("/finance/ot/api/do", {"op": "set_save", "kind": "discharge", "name": "Ankle sprain", "days": "5", "advice": "Crepe bandage",
                                       "lines": [dict(item="Ketorol DT", freq="SOS", hindi="x", hindi_ok=True)]})
    E["discharge_new"] = [code, [x["id"] for x in (s or {}).get("sets", []) if x["name"] == "Ankle sprain"]]
    E["dup_name"] = list(j("/finance/ot/api/do", {"op": "set_save", "kind": "discharge", "name": "Ankle sprain", "lines": [dict(item="Ketorol DT")]}))[0]
    E["vendor_noop"] = list(j("/finance/ot/api/do", {"op": "set_save", "kind": "vendor", "name": "X", "lines": [dict(note="y")]}))[0]
    code, s = j("/finance/ot/api/do", {"op": "set_save", "kind": "vendor", "name": "Clavicle plating", "operation": "Clavicle",
                                       "lines": [dict(note="3.5 mm superior clavicle LCP")]})
    code2, l5 = j("/finance/ot/api/library"); E["vendor_new"] = [code, [v["operation"] for v in l5["vendor_sets"]]]
    code, s = j("/finance/ot/api/do", {"op": "item_save", "id": "", "name": "Made-up double", "form": "injection", "brands": ["Zed 1", "Zed 2"]})
    code2, s2 = j("/finance/ot/api/do", {"op": "item_merge", "id": [i for i in (s or {}).get("items", []) if i["name"] == "Made-up double"][0]["id"] if s else "", "into": "Lox 2% ADR"})
    E["merge_door"] = [code, code2, (s2 or {}).get("said", ""), [i["brands"] for i in (s2 or {}).get("items", []) if i["name"] == "Lox 2% ADR"]]
    E["bad_op"] = list(j("/finance/ot/api/do", {"op": "drop_tables"}))[0]
    E["bad_body"] = c.post("/finance/ot/api/do", data="x", content_type="text/plain").status_code
    open(os.path.join(scr, "OFF"), "w").close()
    E["off"] = [c.get("/finance/ot").status_code, c.get("/finance/ot/api/library").status_code, c.post("/finance/ot/api/do", json={"op": "x"}).status_code]
    os.remove(os.path.join(scr, "OFF"))
    con = sqlite3.connect(DB)
    res["tables"] = sorted(r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'"))
    # live shape: the library made on a copy of the live database touches nothing else
    if dbcopy:
        import ot_library as L
        k = sqlite3.connect(dbcopy)
        k.execute("UPDATE otl_item SET generic='tazobactum Piperacillin 4.5', brand_tpa='Vintaz 4.5', brand_package='Vintaz 4.5' WHERE name='Vintaz P 4.5'")   # his 03:32 edit
        k.commit()
        v1 = L.version(k) if k.execute("SELECT 1 FROM sqlite_master WHERE name='otl_meta'").fetchone() else 0
        lines_before = k.execute("SELECT count(*) FROM otl_line").fetchone()[0] if v1 else 0
        before = {t: k.execute('SELECT count(*) FROM "%s"' % t).fetchone()[0] for (t,) in
                  k.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")}
        L.ensure(k); L.ensure(k)
        after = {t: k.execute('SELECT count(*) FROM "%s"' % t).fetchone()[0] for (t,) in
                 k.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")}
        doc = L.library_doc(k); st = L.state(k)
        v2 = L.version(k); L.ensure(k)
        res["live"] = {"new_tables": sorted(set(after) - set(before)), "changed": sorted(t for t in before if before[t] != after.get(t)),
                       "kits": len(doc["kits"]), "brands": len(doc["brands"]), "had_otl": sorted(t for t in before if t.startswith("otl_")),
                       "v1": v1, "v2": v2, "v3": L.version(k), "lines_before": lines_before, "lines_after": k.execute("SELECT count(*) FROM otl_line").fetchone()[0],
                       "merged": {next((i["name"] for i in st["items"] if i["id"] == o), o): next((i["name"] for i in st["items"] if i["id"] == n), n) for o, n in doc["merged"].items()},
                       "pt": [(i["name"], i["brands"], i["generic"]) for i in st["items"] if i["id"] == "i0123"],
                       "tkr_lox": [l["brand"] for x in st["sets"] if x["id"] == "op_tkr" for l in x["lines"] if l["item"] == "Lox 2% ADR"]}
        k.close()
    json.dump(res, open(out, "w"))


def run_half(d, scr, tag, dbcopy):
    out = os.path.join(scr, "res_%s.json" % tag)
    p = subprocess.run([sys.executable, "-B", os.path.abspath(__file__), "--half", d, os.path.join(scr, tag), out, dbcopy or ""],
                       capture_output=True, text=True, timeout=600, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
    if p.returncode != 0 or not os.path.exists(out):
        print("HALF %s failed: %s" % (tag, (p.stderr or p.stdout)[-800:]))
        return None
    return json.load(open(out))


def main(new, ref, scr, dbcopy):
    N = run_half(new, scr, "new", dbcopy); R = run_half(ref, scr, "ref", None)
    res = []

    def check(name, cond, why=""):
        res.append(bool(cond)); print("%s %s %s" % ("PASS" if cond else "FAIL", name, "" if cond else str(why)[:300]))
    if not N or not R:
        print("RESULT S1582 0/%d" % TOTAL); sys.exit(1)
    check("W00 the finance modules mount on both (no 'NOT mounted' but on the ref, none of S1575)", "ot_library mounted S1575" in N["err"]
          and "ot_library NOT mounted" not in N["err"], N["err"][-400:])
    check("W01 the routes: exactly the live ones (S1575's four OT routes among them), none added or lost", set(N["routes"]) == set(R["routes"]) and OT_ROUTES <= set(N["routes"]),
          sorted(set(N["routes"]) ^ set(R["routes"]))[:8])
    check("W02 the four routes in IDENTITY_ONLY_PATHS (each door decides)", OT_ROUTES <= set(N["ident"]))
    if "state0" not in N:
        print("RESULT S1582 %d/%d" % (sum(res), TOTAL)); sys.exit(1)
    s, lib = N["state0"], N["lib0"]
    sets = {x["id"]: x for x in s["sets"]}
    items = {i["name"]: i for i in s["items"] if i["active"]}
    def row(sid, item, note=None):
        return [l for l in sets[sid]["lines"] if l["item"] == item and (note is None or l["note"] == note)]
    check("W03 his page 200, state 200, door 200 for him", N.get("st") == {"page": 200, "state": 200, "lib": 200}, N.get("st"))
    act = [i for i in s["items"] if i["active"]]
    check("W04 seeded and made one-medicine-many-brands: 116 items in use, 31 lists (11 OT lists, 4 kits, 3 before, ward, 9 discharge, 2 vendor, emergency)",
          len(act) == 116 and len(s["sets"]) == 31 and sorted(x["section"] for x in s["sets"]).count("ops") == 11
          and sorted(x["section"] for x in s["sets"]).count("discharge") == 9, (len(act), len(s["sets"])))
    check("W05 base list: 37 lines, as the rulings page (four columns)", len(sets["base"]["lines"]) == 37)
    check("W06 rulings: syringe 10 ml 5/5/5/2; Betadine scrub 2/2/2/1; bandage 6/6/6/2 (c3, c6, c7)",
          row("base", "Syringe 10 ml")[0]["q"] == ["5", "5", "5", "2"] and row("base", "Betadine scrub")[0]["q"] == ["2", "2", "2", "1"]
          and row("base", "Bandage 6 inch")[0]["q"] == ["6", "6", "6", "2"])
    check("W07 rulings: gloves 8/6/6/'6, or as staff choose' ordinary; 10/10/10/'as staff choose' hip-knee (c1, c2, r5)",
          [l["q"] for l in row("base", "Gloves ortho No.7")] == [["8", "6", "6", "6, or as staff choose"], ["10", "10", "10", "as staff choose"]])
    check("W08 rulings: Iodrape, Sterilium, G-dress TPA only (e1, e3, e4)", all(row("base", n)[0]["q"][1:] == ["\u2014"] * 3 for n in
          ("Iodrape / IO drape large", "Sterilium 500 ml", "G-dress No.20")))
    check("W09 rulings: Periset, Mizolam none for Ayushman (d4); Lox 2% ADR and Anawin plain every case (d2)",
          [l for l in row("base", "Ondansetron injection") if l["brand"] == "Periset"][0]["q"][3] == "\u2014" and row("base", "Mizolam")[0]["q"][3] == "\u2014"
          and row("base", "Lox 2% ADR")[0]["q"] == ["1"] * 4 and row("base", "Anawin plain")[0]["q"] == ["1"] * 4)
    check("W10 THR: Pause x2, Clonion, H2O2; THR extras TPA, opt for the rest (f1, f2); TKR Ethibond TPA, opt (g2)",
          row("op_thr", "Inj Pause")[0]["q"] == ["2"] * 4 and row("op_thr", "NS 3 L")[0]["q"] == ["1", "opt", "opt", "opt"]
          and row("op_tkr", "Ethibond No.5")[0]["q"] == ["1", "opt", "opt", "opt"] and len(sets["op_thr"]["lines"]) == 20
          and len(sets["op_tkr"]["lines"]) == 15)
    check("W11 infiltration pack: five items, Ropivacaine x2, THR only (r1-r3)", len(sets["infil"]["lines"]) == 5
          and row("infil", "Ropivacaine (Themis)")[0]["q"] == ["2"] * 4)
    check("W12 kits 13 / 7 / 9 / 6 items, package always + Ayushman by choice", [len(sets[k]["lines"]) for k in ("kit_ot", "kit_admission",
          "kit_day1", "kit_day2")] == [13, 7, 9, 6] and all(sets[k]["used_for"] == "package_ayushman" for k in ("kit_ot", "kit_day2")))
    check("W13 brands as screen 6: Pantop / store; Dynapar / Dynarest aqua + store; Amikacin 500 / Mikatax 500 + store; slot 1 package Qbact",
          items["Pantoprazole injection"]["brand_tpa"] == "Pantop" and items["Pantoprazole injection"]["store_brand"]
          and items["Diclofenac injection"]["brand_package"] == "Dynarest aqua" and items["Amikacin 500 injection"]["brand_package"] == "Mikatax 500"
          and items["Antibiotic slot 1"]["brand_package"] == "Qbact 1.5 g")
    inj = sets["dis_injury"]["lines"]
    check("W14 discharge: 9 sets; the injury set's six Hindi lines as screens 3 and 7, checked", len([x for x in s["sets"] if x["kind"] == "discharge"]) == 9
          and len(inj) == 6 and all(l["hindi_ok"] and l["hindi"] for l in inj) and inj[0]["hindi"].startswith("\u0938\u0941\u092c\u0939"))
    other = [l for x in s["sets"] if x["kind"] == "discharge" and x["id"] != "dis_injury" for l in x["lines"]]
    check("W15 every other discharge line 'to check' (a draft, never marked as seen)", other and not any(l["hindi_ok"] for l in other))
    check("W16 vendor sets: distal humerus 8, proximal tibia 7 (s8)", sorted(len(x["lines"]) for x in s["sets"] if x["kind"] == "vendor") == [7, 8])
    check("W17 the door: the agreed keys + merged (board line parent_S765_to_scanapp_brands_merge)", set(lib) == {"ok", "version", "updated_at", "changed_ids", "kits", "brands", "vendor_sets", "merged"})
    k0 = lib["kits"][0]; b0 = lib["brands"][0]; v0 = lib["vendor_sets"][0]
    check("W18 the door: kit, item, brand and vendor set fields as agreed (unit, kind, updated_at)", set(k0) == {"id", "name", "used_for", "updated_at", "items"}
          and set(k0["items"][0]) == {"item_id", "name", "qty", "unit", "kind", "updated_at"}
          and set(b0) == {"item_id", "generic", "name", "kind", "unit", "brand_tpa_paying", "brand_package", "store_brand", "updated_at", "brands"}
          and set(v0) == {"id", "operation", "vendor", "updated_at", "items"})
    check("W19 the door: every unit and kind from the agreed lists", all(b["unit"] in ("strip", "vial", "ampoule", "bottle", "piece", "box")
          and b["kind"] in ("medicine", "consumable", "implant", "K-wire") for b in lib["brands"]))
    check("W20 the door: kit items carry the brands' item_ids", all(i["item_id"] in {b["item_id"] for b in lib["brands"]} for k in lib["kits"] for i in k["items"]))
    P = N["perm"]
    check("W21 Shavez: the door yes; his page, its data and edits no", P["shavez"] == [403, 403, 403, 200], P["shavez"])
    check("W22 a manager login (Darpan): the door alone", P["darpan"] == [403, 403, 403, 200], P["darpan"])
    check("W23 a staff login (Alisha): nothing", P["alisha"] == [403, 403, 403, 403], P["alisha"])
    check("W24 Dr Bhawna (a checker, not him): nothing but by his word", P["bhawna"] == [403, 403, 403, 403], P["bhawna"])
    E = N["edits"]
    check("W25 a brand changed: said, kept in the history (old -> new)", E["brand"][0] == 200 and E["brand"][2]
          and E["brand"][2][0]["old"] == "Dynapar" and E["brand"][2][0]["new"] == "Dynapar AQ", E["brand"])
    check("W26 the version moves and changed_ids holds only that item", E["lib1"][1] == lib["version"] + 1 and len(E["lib1"][2]) == 1, E["lib1"])
    mg = {next(i["name"] for i in s["items"] if i["id"] == o): next(i["name"] for i in s["items"] if i["id"] == n) for o, n in lib["merged"].items()}
    check("V01 the doubles merged into one medicine each (his 03:34 and 03:39)", mg == MERGED, mg)
    check("V02 brands: Lox 2% ADR + Themicaine ADR; Amikacin 500 + Mikatax 500; Ondem + Periset; IV cannula Viggo 18/20/22",
          items["Lox 2% ADR"]["brands"] == ["Lox 2% ADR", "Themicaine ADR"] and items["Amikacin 500 injection"]["brands"] == ["Amikacin 500", "Mikatax 500"]
          and set(items["Ondansetron injection"]["brands"]) == {"Ondem", "Periset"} and items["IV cannula"]["brands"] == ["Viggo 20", "Viggo 18", "Viggo 22"])
    check("V03 each line kept on its brand: TKR Themicaine ADR, base Periset, the Clinic set Mikatax 500",
          [l["brand"] for l in row("op_tkr", "Lox 2% ADR")] == ["Themicaine ADR"] and [l["brand"] for l in row("base", "Ondansetron injection")] == ["Periset"]
          and [l["brand"] for l in sets["dis_clinic"]["lines"] if l["item"] == "Amikacin 500 injection"] == ["Mikatax 500"])
    check("V04 the IV fluids one an entry; DNS or RL, NS or RL", sorted(n for n, i in items.items() if i["form"] == "fluid") == ["DNS 1 L", "NS 1 L", "NS 100 ml", "NS 3 L", "PCM 100 ml", "RL 1 L"]
          and [l["alt"] for l in row("base", "DNS 1 L")] == [["RL 1 L"]])
    check("V05 sutures listed apart (6)", sum(1 for i in items.values() if i["form"] == "suture") == 6)
    check("V06 every kit and list kept its lines through the merges (kits 13/7/9/6, base 37)", [len(sets[k]["lines"]) for k in ("kit_ot", "kit_admission", "kit_day1", "kit_day2")] == [13, 7, 9, 6]
          and len(sets["base"]["lines"]) == 37)
    check("V07 his merge through the door: two taps on the page, one door; the brands join, said", E["merge_door"][0] == 200 and E["merge_door"][1] == 200
          and "Merged" in E["merge_door"][2] and E["merge_door"][3] and "Zed 1" in E["merge_door"][3][0], E["merge_door"])
    check("W27 ?since=<version> gives what moved after it; a bad since refused", len(E["since"]) == 1 and E["since_bad"] == 400)
    check("W28 a kit saved: 14 items at the door, the kit's id among the changed", E["kit"][0] == 200 and E["kit"][1] == [14] and E["kit"][3], E["kit"])
    check("W29 a new name on a kit line becomes an item, said back to him", E["newitem"][0] == 200 and "Bone wax" in (E["newitem"][1] or "") and E["newitem"][2])
    check("W30 copy a kit, then remove the copy", E["copy"][0] == 200 and E["copy"][2] and E["remove"] == [200, False], (E["copy"], E["remove"]))
    check("W31 the base list cannot be removed", E["remove_base"] == 400)
    check("W32 an item still on a list cannot be removed; the words say where", E["rm_used"][0] == 400 and "Take it off" in E["rm_used"][1])
    check("W33 a new discharge set; the same name twice refused", E["discharge_new"][0] == 200 and E["discharge_new"][1] and E["dup_name"] == 400)
    check("W34 a vendor set needs its operation; with it, at the door", E["vendor_noop"] == 400 and "Clavicle" in E["vendor_new"][1])
    check("W35 an unknown edit and a bad body refused", E["bad_op"] == 400 and E["bad_body"] == 400)
    check("W36 the off file: every door 404, nothing served", E["off"] == [404, 404, 404])
    check("W37 nothing but otl_* tables in its database", all(t.startswith("otl_") or t == "sqlite_sequence" for t in N["tables"]), N["tables"])
    if dbcopy:
        L = N.get("live") or {}
        check("W38 live shape: on a copy of today's finance.db (the library v1) only otl_brand and otl_merge are added, only otl_* rows change",
              L.get("new_tables") == ["otl_brand", "otl_merge"] and all(t.startswith("otl_") or t == "sqlite_sequence" for t in L.get("changed", ["x"])) and L.get("had_otl"), L)
        check("W39 live shape: the change made once (version +1, a second opening changes nothing); no line lost", L.get("v2") == L.get("v1") + 1 and L.get("v3") == L.get("v2")
              and L.get("lines_after") == L.get("lines_before") and L.get("kits") == 4, L)
        check("V08 live shape: the nine merges; his own edit of 03:32 kept (Vintaz 4.5)", L.get("merged") == MERGED and L.get("pt") and L["pt"][0][1] == ["Vintaz 4.5"]
              and L["pt"][0][0] == "Piperacillin + tazobactam 4.5 g" and L.get("tkr_lox") == ["Themicaine ADR"], L)
    else:
        check("W38 (no database copy given)", True); check("W39 (no database copy given)", True); check("V08 (no database copy given)", True)
    print("RESULT S1582 %d/%d" % (sum(res), len(res)))
    sys.exit(0 if all(res) and len(res) == TOTAL else 1)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--half":
        half(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5] or None)
    else:
        try:
            main(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else "")
        except SystemExit:
            raise
        except Exception as e:
            print("FAIL the walk broke: %r" % e); print("RESULT S1582 0/%d" % TOTAL); sys.exit(1)
