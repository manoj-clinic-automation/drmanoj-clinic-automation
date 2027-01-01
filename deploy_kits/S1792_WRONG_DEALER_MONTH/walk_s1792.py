#!/usr/bin/env python3
"""walk_s1792.py <finance folder> <a copy of finance.db> -- S1792 on a copy of the real books with papers made up from Marg's own bills. 0 = all green.
The folder as it was before S1792 is the control (red)."""
import os, sys, sqlite3, shutil, tempfile, json, re
R=os.path.abspath(sys.argv[1]); T=tempfile.mkdtemp(); D=T+"/f.db"; shutil.copy(sys.argv[2],D); A=T+"/assets.db"
os.environ["ASSETS_DB"]=A; sys.path.insert(0,R); os.chdir(R); sys.dont_write_bytecode=True
import purchase_app as pa; pa._assets_db=A
import scan_register as S
bad=tot=0
def ck(w,ok,x=""):
    global bad,tot; tot+=1; bad+=not ok; print(("ok   " if ok else "FAIL ")+w+((" -- %s"%(x,)) if not ok else ""))
con=sqlite3.connect(D); con.row_factory=sqlite3.Row
ac=sqlite3.connect(A); ac.execute("CREATE TABLE bills (id INTEGER PRIMARY KEY, stamp_no,vendor,bill_no,bill_date,total_amount,submitted_at,created_at,ocr_status,dup_of,bill_month,lane,status,kind)")
def paper(sid,ven,no,day,amt,scan): ac.execute("INSERT OR REPLACE INTO bills VALUES (?,?,?,?,?,?,?,?,'done',NULL,NULL,NULL,'captured','Pharmacy')",(sid,"B-%04d"%sid,ven,no,day,amt/100,scan,scan)); ac.commit()
for l in con.execute("SELECT l.asset_bill_id s,b.* FROM purchase_scan_link l JOIN purchase_bill b ON b.id=l.bill_id").fetchall():
    paper(l["s"],l["supplier"],l["bill_no"],l["bill_date"],l["amount_p"],str(l["bill_date"])+"T18:00:00")
for t_ in ("purchase_scan_link WHERE bill_id IN (SELECT id FROM purchase_bill WHERE bill_date>='2026-12-28' AND amount_p IN (1064100,352800))", "purchase_bill WHERE bill_date>='2026-12-28' AND amount_p IN (1064100,352800)"):
    con.execute("DELETE FROM "+t_)                           # today's own two cases out of the copy: the walk makes them itself
cols=[r[1] for r in con.execute("PRAGMA table_info(purchase_bill)")]
pat=dict(con.execute("SELECT * FROM purchase_bill WHERE bill_date='2026-12-30' ORDER BY id DESC LIMIT 1").fetchone())
def bill(i,sup,no,day,amt):
    b=dict(pat,id=i,supplier=sup,supplier_norm=pa.supplier_norm(sup) if hasattr(pa,"supplier_norm") else S.sup_norm(sup),bill_no=no,bill_date=day,month=day[:7],amount_p=amt,verdict=None)
    con.execute("INSERT OR REPLACE INTO purchase_bill (%s) VALUES (%s)"%(",".join(cols),",".join("?"*len(cols))),[b[c] for c in cols])
lc=[r[1] for r in con.execute("PRAGMA table_info(purchase_scan_link)")]; lp=dict(con.execute("SELECT * FROM purchase_scan_link ORDER BY asset_bill_id DESC LIMIT 1").fetchone())
def link(s,b):
    x=dict(lp,asset_bill_id=s,bill_id=b); con.execute("INSERT OR REPLACE INTO purchase_scan_link (%s) VALUES (%s)"%(",".join(lc),",".join("?"*len(lc))),[x[c] for c in lc]); con.commit()
def add(i,sup,no,day,amt,ven,pno,pday,scan): bill(i,sup,no,day,amt); paper(i,ven,pno,pday,amt,scan); link(i,i)
add(9001,"SHRADDHA MEDICOSE","920","2027-01-01",1064100,"DEEPAM PHARMA","A000920","2027-01-01","2027-01-01T18:37:00")
add(9002,"MANNAT PHARMA","576","2026-12-30",352800,"MANNAT PHARMA","A000576","2027-01-01","2027-01-01T11:00:00")
add(9003,"KEDAR PHARMACEUTICAL","331","2026-12-30",241700,"KEDAR PHAMACEUTICAL","A000331","2026-12-28","2026-12-29T11:00:00")   # a day out, same month
add(9004,"KEDAR PHARMACEUTICAL","A000313","2026-12-30",740000,"SHIVAAZ FORMULATIONS","A000313","2026-12-30","2026-12-31T11:00:00") # the dealer misread
add(9005,"KEDAR PHARMACEUTICAL","314","2026-12-11",100000,"KEDAR PHARMACEUTICAL","A000314","2026-11-12","2026-12-12T11:00:00")      # day and month swapped
add(9006,"KEDAR PHARMACEUTICAL","315","2026-12-29",110000,"SOME NEW DEALER","A000315","2026-12-29","2026-12-30T11:00:00")           # a name never met
add(9007,"KEDAR PHARMACEUTICAL","316","2026-12-29",120000,"KEDAR PHARMACEUTICAL","A000316","2027-02-05","2026-12-30T11:00:00")       # a date after its scan
st={}
for m in ("2026-10","2026-11","2026-12","2027-01"):
    for x in S.register(con,m)["rows"]: st[x["id"]]=(x["state"],x["whose"],x["note"])
flag=sorted(i for i,v in st.items() if v[0]=="wrong_entry")
ck("only the wrong dealer and the wrong month are flagged, over %d bills"%len(st),flag==[9001,9002],flag)
ck("both are Amir's",all(st[i][1].startswith("Amir") for i in (9001,9002)),[st[9001],st[9002]])
print("     ",st[9001][2]); print("     ",st[9002][2])
for i in (9003,9004,9005,9006,9007): ck("bill %d stays a match"%i,st[i][0] in ("verified","has_scan"),st[i])
fx={f["bill_id"]:f for f in S.s738_fixes(con)}
ck("Amir's list carries the dealer and the date",fx.get(9001,{}).get("paper")=="DEEPAM PHARMA" and fx.get(9002,{}).get("paper")=="2027-01-01",{k:v.get("kind") for k,v in fx.items()})
if 9001 in fx:
    import amir_page as P, amir_day as AD
    class C: s740_no=set()
    h="".join(str(P._fix_job(con,C(),fx[i]).__dict__ if hasattr(P._fix_job(con,C(),fx[i]),"__dict__") else P._fix_job(con,C(),fx[i])) for i in (9001,9002))
    ck("his page says it","DEEPAM PHARMA कीजिए" in h and re.search(r"(01-01|1 जन|01-Jan|1-Jan)[^']*कीजिए",h) is not None,h)
    c=AD._s738_card([fx[9001],fx[9002]]); ck("the older card says it","dealer DEEPAM PHARMA kijiye" in c and "bill ki tareekh" in c,c[:900])
    n=S.s749_month_open(con,"2026-12"); ck("the month is held until it is right",n["amir"]>=1,n)
    for m in ("2026-12","2027-01"):
        r=S.register(con,m); g=S._s749_groups(con,r,S.Ctx(con)); ids=[x["id"] for x in g["amir"]]
        ck("row 2 of %s holds it"%m,(9002 if m=="2026-12" else 9001) in ids,ids)
    h=S.s749_steps_html(con,"2026-12","/finance/purchase") if hasattr(S,"s749_steps_html") else ""
    S.s738_sync(con,list(fx.values()),"2027-01-01T20:00:00")
    # he corrects both; the next export comes in
    S._s738_newest_billwise=lambda c:"2027-01-02T18:00:00"
    con.execute("DELETE FROM purchase_scan_link WHERE asset_bill_id IN (9001,9002)"); con.execute("DELETE FROM purchase_bill WHERE id IN (9001,9002)")
    bill(9101,"DEEPAM PHARMA","920","2027-01-01",1064100); link(9001,9101)
    S.s738_sync(con,S.s738_fixes(con),"2027-01-02T18:05:00")
    q=lambda i:con.execute("SELECT settled_at,gone_at FROM s738_fix WHERE bill_id=?",(i,)).fetchone()
    ck("the dealer is proved by his export",bool(q(9001)[0]),tuple(q(9001))); ck("the other one is not proved by it",not q(9002)[0],tuple(q(9002)))
    bill(9102,"MANNAT PHARMA","576","2027-01-01",352800); link(9002,9102); add(9001,"SHRADDHA MEDICOSE","920","2027-01-01",1064100,"DEEPAM PHARMA","A000920","2027-01-01","2027-01-01T18:37:00")
    con.execute("DELETE FROM purchase_bill WHERE id=9101"); con.commit()
    ok,msg=S.s749_confirm_put(con,"owner",9001,"entry_ok"); ck("Marg is right: the owner's word stands",ok and 9001 not in {f["bill_id"] for f in S.s738_fixes(con)},msg)
    ok,msg=S.s749_confirm_put(con,"owner",9001,"entry_undo"); ck("and is undone",ok and 9001 in {f["bill_id"] for f in S.s738_fixes(con)},msg)
print("RESULT %d/%d"%(tot-bad,tot)); sys.exit(1 if bad else 0)
