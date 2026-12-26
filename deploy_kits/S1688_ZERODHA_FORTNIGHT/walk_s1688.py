#!/usr/bin/env python3
"""walk_s1688.py -- kit S1688_ZERODHA_FORTNIGHT (the parent, S800, 26-Dec-2026). usage: walk_s1688.py <dir with packs.py>
On a made-up finance.db (the shelf's own tables from ensure()), made-up heads in the two Zerodha fortnightly layouts (the words of
the real papers, made-up names and codes) and a made-up quarterly head: identify_text names the holder in both layouts, the kind
(funds -> statement of account, securities -> retention) and the period, and flags the fortnight; the quarterly statement of account
and retention statement identify as before (no flag); the shelf's pass (_process_once, its text reader stubbed) files the fortnightly
papers into the right slots as 'filed -- the broker's fortnightly statement', reads no bank line, and still places a quarterly paper;
the quarter's cell is NOT satisfied by a fortnightly paper and IS by the quarterly one; unplaced() no longer lists them. No network,
no clinic data. The control: the live 04102dc2 must go RED. Prints PASS/FAIL lines and 'RESULT S1688 k/N'."""
import importlib.util, os, shutil, sqlite3, sys, tempfile
RES = []


def check(name, cond, why=""):
    RES.append(bool(cond)); print("%s %s %s" % ("PASS" if cond else "FAIL", name, ("-- " + str(why)[:240]) if not cond else ""))


FUNDS = """ AB1234
 RAMESH KUMAR SHARMA                                   Zerodha Broking Limited
 #153/154, 4th Cross, JP Nagar 4th Phase, Dollars Colony,
 PAN: XXXXX0000X                                       Bengaluru-560078, Karnataka, India
 CIN: U65100KA2018PLC000000
 UCC: AB1234
 Company Phone: 080 0000 0000
 Website: www.zerodha.com
 From Date: 2026-12-14                                 SEBI REGN.No.: INZ000000000
 To Date: 2026-12-19
 Statement of Accounts of Funds for the period from 2026-12-14 to 2026-12-19:
Statement of Account reflecting Clear Balance as on the last date of statement:
 Transaction  Settlement Date  Clearing  Segment  Type  Settlement No  Bill/Chq No.  Transaction
 NA NA NA NA NA NA NA NA NA NA NA 0.00
"""
SEC = """ Statement of accounts of Securities
 Zerodha Broking Limited
 #153/154, 4th Cross, JP Nagar 4th Phase, Dollars Colony,
 CD5678                                                Bengaluru-560078, Karnataka, India
 CIN: U65100KA2018PLC000000
 SUNITA SHARMA                                         Company Phone: 080 0000 0000
 Website: www.zerodha.com
 SEBI REGN.No.: INZ000000000
 PAN: XXXXX0000X
 UCC: CD5678                                           Compliance Officer Details: Someone
 From Date: 2026-12-14
 To Date: 2026-12-19
 Statement of Accounts of Securities/Commodities for the period from 2026-12-14 to 2026-12-19:
 NA NA NA NA NA NA NA NA
"""
QUARTER = """ AB1234
 RAMESH KUMAR SHARMA                                   Zerodha Broking Limited
 #153/154, 4th Cross, JP Nagar 4th Phase, Dollars Colony,
 From Date: 2026-07-01
 To Date: 2026-09-30
 Date        Voc. No    Particulars                       Cost Center    Debit    Credit    Balance
 NA
"""
RETENTION = """ AB1234
 RAMESH KUMAR SHARMA                                   Zerodha Broking Limited
 Retention Statement as on 30-Sep-2026
 Retention statement of securities
"""


def main(d):
    scr = tempfile.mkdtemp(prefix="s1688walk_")
    try:
        db = os.path.join(scr, "f.db")
        os.environ["FINANCE_DB"] = db
        sys.path.insert(0, d)
        s = importlib.util.spec_from_file_location("packs_s1688", os.path.join(d, "packs.py")); P = importlib.util.module_from_spec(s); s.loader.exec_module(P)
        con = sqlite3.connect(db); con.row_factory = sqlite3.Row
        con.execute("CREATE TABLE IF NOT EXISTS setting (key TEXT PRIMARY KEY, value TEXT NOT NULL, note TEXT)")
        P.ensure(con); con.commit()
        # the made-up holders take the two Zerodha slot pairs
        con.execute("UPDATE stmt_slot SET ident_words='RAMESH KUMAR SHARMA' WHERE key IN ('zerodha_acct_manoj','zerodha_ret_manoj','zerodha_txn_manoj')")
        con.execute("UPDATE stmt_slot SET ident_words='SUNITA SHARMA' WHERE key IN ('zerodha_acct_bhawna','zerodha_ret_bhawna','zerodha_txn_bhawna')")
        con.commit()
        i1, i2, i3, i4 = P.identify_text(FUNDS), P.identify_text(SEC), P.identify_text(QUARTER), P.identify_text(RETENTION)
        check("Z01 the funds paper: ZERODHA, holder from the line beside the broker's name, kind statement of account, the period 14..19-Dec, fortnight",
              i1["bank"] == "ZERODHA" and i1["holder"] == "RAMESH KUMAR SHARMA" and i1["sbi_type"] == "z_account" and (i1["period_from"], i1["period_to"]) == ("2026-12-14", "2026-12-19") and i1.get("fortnight") is True, i1)
        check("Z02 the securities paper: the holder read beside 'Company Phone' (the layout the shelf could not read), kind retention, the period, fortnight",
              i2["bank"] == "ZERODHA" and i2["holder"] == "SUNITA SHARMA" and i2["sbi_type"] == "z_retention" and (i2["period_from"], i2["period_to"]) == ("2026-12-14", "2026-12-19") and i2.get("fortnight") is True, i2)
        check("Z03 the quarterly statement of account and the retention statement identify as before, not fortnightly",
              i3["sbi_type"] == "z_account" and not i3.get("fortnight") and (i3["period_from"], i3["period_to"]) == ("2026-07-01", "2026-09-30")
              and i4["sbi_type"] == "z_retention" and not i4.get("fortnight") and i4["period_to"] == "2026-09-30", (i3, i4))
        s1, how1 = P.place(con, i1); s2, how2 = P.place(con, i2); s3, how3 = P.place(con, i3)
        check("Z04 place(): the funds paper -> the statement-of-account slot of its holder, the securities paper -> the retention slot of hers, the quarterly -> his account slot",
              s1 and s1["key"] == "zerodha_acct_manoj" and s2 and s2["key"] == "zerodha_ret_bhawna" and s3 and s3["key"] == "zerodha_acct_manoj", (how1, s1 and s1["key"], how2, s2 and s2["key"], how3))
        # the shelf's pass with its text reader stubbed
        texts = {}
        for i, (nm, txt) in enumerate((("2026-12-21_AB1234-funds.pdf", FUNDS), ("2026-12-21_CD5678-securities.pdf", SEC), ("q3_account.pdf", QUARTER)), 1):
            lp = os.path.join(scr, "f%d.pdf" % i); open(lp, "w").write("x"); texts[lp] = txt
            con.execute("INSERT INTO stmt_file (drive_id, name, mtime, size, folder, subfolder, local_path, fetched_at) VALUES (?,?,?,?,?,?,?,?)",
                        ("d%d" % i, nm, "2026-12-22T02:23:17", 100, "bank", "2026", lp, "2026-12-22T09:15:07"))
        con.commit()
        P._file_text = lambda lp: (texts.get(lp, ""), False)
        reads = []
        real_read = P.read_file
        P.read_file = lambda con_, f, slot: (reads.append(f["name"]) or ("read", "read (stub)"))
        out = P._process_once(con)
        rows = {r["name"]: dict(r) for r in con.execute("SELECT f.*, s.key skey FROM stmt_file f LEFT JOIN stmt_slot s ON s.id=f.slot_id")}
        fr, sr, qr = rows["2026-12-21_AB1234-funds.pdf"], rows["2026-12-21_CD5678-securities.pdf"], rows["q3_account.pdf"]
        check("Z05 the shelf's pass: both fortnightly papers placed (3 placed, 0 unplaced), each 'filed -- the broker's fortnightly statement', holder label set, no bank line read from them",
              out["placed"] == 3 and out["unplaced"] == 0 and fr["skey"] == "zerodha_acct_manoj" and sr["skey"] == "zerodha_ret_bhawna"
              and fr["read_status"] == "read" and "fortnightly" in (fr["matched_status"] or "") and "fortnightly" in (sr["matched_status"] or "")
              and fr["holder"] == "Dr Manoj Agarwal (Zerodha statement of account)" and reads == ["q3_account.pdf"], (out, fr.get("matched_status"), sr.get("skey"), reads))
        check("Z06 the quarterly paper still goes its old way (read_file called for it, not for the fortnightly ones)", qr["skey"] == "zerodha_acct_manoj" and reads == ["q3_account.pdf"], (qr.get("skey"), reads))
        check("Z07 unplaced() lists none of the three", P.unplaced(con) == [], P.unplaced(con))
        # the quarter's cell: the fortnightly paper does not satisfy it; the quarterly one does
        P.read_file = real_read
        con.execute("UPDATE stmt_file SET matched_status=?, read_status='read' WHERE name='q3_account.pdf'", ("filed -- the broker's statement (no bank lines are read from it)",))
        con.commit()
        c_dec = {c["slot"] if "slot" in c else c.get("key"): c for c in P.cells(con, "2026-12")}
        c_sep = {c["slot"] if "slot" in c else c.get("key"): c for c in P.cells(con, "2026-09")}
        acct_dec = next((c for k, c in c_dec.items() if k == "zerodha_acct_manoj"), None) or {}
        acct_sep = next((c for k, c in c_sep.items() if k == "zerodha_acct_manoj"), None) or {}
        f_dec = acct_dec.get("file") or acct_dec.get("files") or acct_dec.get("name")
        f_sep = acct_sep.get("file") or acct_sep.get("files") or acct_sep.get("name")
        check("Z08 the quarter cells: October-December's statement-of-account cell is NOT filled by the 19-Dec fortnightly paper; July-September's IS filled by the quarterly one",
              not f_dec and f_sep, (acct_dec, acct_sep))
        con.close()
    except Exception as ex:                                                # noqa: BLE001
        check("Z99 the walk stopped: %s" % type(ex).__name__, False, repr(ex)[:200])
    finally:
        shutil.rmtree(scr, ignore_errors=True)
    k = sum(RES); print("RESULT S1688 %d/%d" % (k, len(RES)))
    return 0 if k == len(RES) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
