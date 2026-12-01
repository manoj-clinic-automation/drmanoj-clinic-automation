"""s1042_refile.py -- kit S1042_CHECK_CARDS (the parent, S588, 01-Dec-2026). The ONE audited step of the kit: his 11-Nov rule ("an ID
one digit off: the name decides") applied to the X-ray photos filed under a neighbouring ID (records.s1042_strict: the file name names
this patient and nobody else, carries one ID -- the one it went to -- one digit off his; the patient it went to keeps a photo for
every film of his). Each move is the doctors' Move (the record moves; the Drive copy keeps its first name), audited in audit_log and
in the audit file. Counts only on stdout -- no patient name, number or ID (F-185).
usage: FINANCE_DB=... FINANCE_DIR=... S1042_AUDIT=... python s1042_refile.py --dry | --apply | --undo"""
import json, os, sqlite3, sys

FIN = os.environ.get("FINANCE_DIR", "/root/finance")
DB = os.environ.get("FINANCE_DB", "/root/finance/finance.db")
AUDIT = os.environ.get("S1042_AUDIT", "/root/finance/logs/xray_refile_S1042.json")
WHO = "s1042 (his 11-Nov rule)"
if FIN not in sys.path:
    sys.path.insert(0, FIN)


def _con():
    con = sqlite3.connect(DB, timeout=30)
    con.row_factory = sqlite3.Row
    return con


def main(argv):
    mode = (argv or ["--dry"])[0]
    import records as R                                  # noqa: PLC0415
    con = _con()
    R.ensure(con)
    con.commit()
    con.isolation_level = None                           # explicit BEGIN IMMEDIATE ... COMMIT below
    if mode == "--undo":
        if not os.path.isfile(AUDIT):
            print("S1042 refile UNDONE: nothing to undo (no audit file)")
            return 0
        with open(AUDIT, encoding="utf-8") as fh:
            a = json.load(fh)
        back = 0
        con.execute("BEGIN IMMEDIATE")
        try:
            for m in a.get("moves", []):
                n = con.execute("UPDATE record_file SET clinic_id=?, note=? WHERE id=? AND kind='xray' AND state='ok' AND clinic_id=?",
                                (m["frm"], m.get("note_was") or "", int(m["fid"]), m["to"])).rowcount
                if n == 1:
                    back += 1
                    con.execute("INSERT INTO audit_log(table_name, row_id, action, before_json, after_json, by_whom, at) "
                                "VALUES (?,?,?,?,?,?,?)", ("record_file", int(m["fid"]), "s1042_xray_move_undo",
                                                           json.dumps({"clinic_id": m["to"]}), json.dumps({"clinic_id": m["frm"]}),
                                                           WHO, R._stamp()))
                    was = m.get("mv_was")
                    if was is None:
                        con.execute("DELETE FROM record_check WHERE key=?", ("mv:%d" % int(m["fid"]),))
                    else:
                        con.execute("UPDATE record_check SET clinic_id=?, answer=?, note=?, answered_by=?, answered_at=? WHERE key=?",
                                    (was.get("clinic_id"), was.get("answer"), was.get("note"), was.get("answered_by"),
                                     was.get("answered_at"), "mv:%d" % int(m["fid"])))
            con.execute("COMMIT")
        except Exception:
            con.execute("ROLLBACK")
            raise
        os.replace(AUDIT, AUDIT + ".undone")
        print("S1042 refile UNDONE: %d of %d photo record(s) put back" % (back, len(a.get("moves", []))))
        return 0
    if os.path.isfile(AUDIT) and mode == "--apply":
        print("S1042 refile: already applied (audit file there)")
        return 0
    moves = R.s1042_strict(con)
    days = len({(m["day"], m["to"]) for m in moves})
    if mode == "--dry":
        print("S1042 refile DRY: %d photo record(s) would move, closing %d X-ray card(s)" % (len(moves), days))
        return 0
    if mode != "--apply":
        print("usage: --dry | --apply | --undo")
        return 2
    done, kept = [], 0
    con.execute("BEGIN IMMEDIATE")
    try:
        for m in moves:
            was = R._rows(con, "SELECT clinic_id, answer, note, answered_by, answered_at FROM record_check WHERE key=?", ("mv:%d" % m["fid"],))
            nw = R._rows(con, "SELECT note FROM record_file WHERE id=?", (m["fid"],))
            before = R.s1025_match(con)
            frm_filed = [k for k in before.src if k[1] == m["frm"] and before.state(*k) == "filed"]
            con.execute("SAVEPOINT s1042")
            if not R.s1042_move(con, m["fid"], m["frm"], m["to"], WHO, "his 11-Nov rule: the name on the photo, the ID one digit off"):
                con.execute("ROLLBACK TO s1042"); con.execute("RELEASE s1042")
                continue
            after = R.s1025_match(con)
            if after.state(m["day"], m["to"]) not in ("filed", "filing") or any(after.state(*k) != "filed" for k in frm_filed):
                con.execute("ROLLBACK TO s1042"); con.execute("RELEASE s1042")      # it would not close his card, or would open the other's
                kept += 1
                continue
            con.execute("RELEASE s1042")
            done.append(dict(m, mv_was=(was[0] if was else None), note_was=(nw[0]["note"] if nw else "")))
        os.makedirs(os.path.dirname(AUDIT), exist_ok=True)   # the audit file BEFORE the commit: an undo always knows every move
        tmp = AUDIT + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump({"kit": "S1042_CHECK_CARDS", "at": R._stamp(), "moves": done}, fh, indent=1)
        os.chmod(tmp, 0o600)
        os.replace(tmp, AUDIT)
        con.execute("COMMIT")
    except Exception:
        con.execute("ROLLBACK")
        if os.path.isfile(AUDIT):
            os.replace(AUDIT, AUDIT + ".rolledback")
        raise
    left = len([i for i in R.check_items(con) if i.get("kind") == "xray_missing" and (i["day"], i["clinic_id"]) in
                {(m["day"], m["to"]) for m in done}])
    print("S1042 refile APPLIED: %d photo record(s) moved, %d X-ray card(s) closed, %d left for a person's tap, still open of those %d" % (
        len(done), len({(m["day"], m["to"]) for m in done}) - left, kept, left))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
