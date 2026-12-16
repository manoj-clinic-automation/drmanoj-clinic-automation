import os,shutil,subprocess,sys
"""Offline only: 25 mutants of the new files, each red in walk_s1413.py. usage: mutate_s1413.py <finance dir with the new files> <finance.db copy> <assets.db copy> <DUTY_MAP.json>"""
LAY,DB,AS,MAP=[os.path.abspath(x) for x in sys.argv[1:5]]; HERE=os.path.dirname(os.path.abspath(__file__)); TMP=__import__("tempfile").mkdtemp()
M=[("porders.py","AND COALESCE(b.amount_p,0)>=0 AND \"\n                           + pa.EFF_BILL","AND \"\n                           + pa.EFF_BILL"),
("porders.py","b.bill_date>=? AND COALESCE(b.amount_p,0)>=0 AND \"\n","b.bill_date>=? AND COALESCE(b.amount_p,0)>0 AND \"\n"),
("order_sheet.py","COALESCE(b.amount_p,0)>=0 AND ",""),
("order_due_book.py"," AND COALESCE(b.amount_p,0) >= 0 ",""),
("purchase_app.py","WHERE COALESCE(b.amount_p,0)>=0 AND \" + EFF_BILL).fetchall()      # S1413","WHERE \" + EFF_BILL).fetchall()      # S1413"),
("scan_register.py","whose.startswith(\"Return\") or _s1413_ret(x)","whose.startswith(\"Return\")"),
("porders_s454.py","x.get(\"stage\") != \"paper\" or","False or"),
("porders_s454.py","    if not m.get(\"assets_ok\", True):\n        return []\n    rno","    rno"),
("porders_s454.py","rno=rno.get(int(x[\"own_id\"])) if x.get(\"own_id\") else None","rno=None"),
("porders_s454.py","    n_cr = _s1413_n(con) ","    n_cr = 0 "),
("porders_s454.py","out[\"credit\"] = len(credit_lines(con))","out[\"credit\"] = 0"),
("strength_check.py","if l[\"order_id\"] == oid or l[\"scan_id\"] == sid:","if True:"),
("strength_check.py","(sn=? AND day<=? AND day>=?)","(sn=? AND 0 AND day<=? AND day>=?)"),
("strength_check.py","(sn=? AND day<=? AND day>=?)","(sn=? AND day<=date(?,'+5 day') AND day>=?)"),
("strength_check.py","(sn=? AND day<=? AND day>=?)","((sn=? OR sn='W OTHER DEALER') AND day<=? AND day>=?)"),
("strength_check.py","why.startswith((\"not supplied\", \"not needed now\")) and","1 and"),
("strength_check.py"," and str(l[\"drop_day\"] or \"\")[:10] >= late:",":"),
("strength_check.py","in (None, sid):","in (sid,):"),
("strength_check.py","str(l[\"arrived_day\"] or \"\")[:10] >= late and _paper_of(con, sn, l[\"bill_no\"]) in (None, sid):","str(l[\"arrived_day\"] or \"\")[:10] >= late:"),
("strength_check.py","        out[\"withdrawn\"] = recheck_a(con, fams)\n",""),
("strength_check.py","if not scanned.get(fk) or (","if ("),
("strength_check.py","AND c.want_return_at IS NULL AND c.returned_at IS NULL",""),
("strength_check.py","title_hi=\"%s: box Darpan ko dikhaiye\" % nm","title_hi=\"Dhyan dijiye: %s\" % nm"),
("pharm_alert.py","done_how='withdrawn' WHERE alert_id=? AND done_at IS NULL","done_how='withdrawn' WHERE alert_id=?"),
("scan_register.py","        return \"Next: the dealer's credit note. Also under Returns.\"","        pass"),
]
for i,(f,a,b) in enumerate(M,1):
    d=TMP+'/lay/'; shutil.rmtree(d,ignore_errors=True); shutil.copytree(LAY,d,symlinks=True)
    s=open(d+f,encoding='utf-8').read(); assert s.count(a)>=1,(i,f,a); open(d+f,'w',encoding='utf-8').write(s.replace(a,b,1))
    r=subprocess.run([sys.executable,'-B',HERE+'/walk_s1413.py',d,DB,AS,MAP],capture_output=True,text=True).stdout
    print('m%d'%i,f,[l.split()[1] for l in r.splitlines() if l.startswith('RED')],flush=True)
