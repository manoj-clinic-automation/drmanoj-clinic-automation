"""lastday_s1419.py <finance.db> -- read only: the last clinic day before today and how many had a procedure (counts only)."""
import datetime as dt, sqlite3, sys
t = (dt.datetime.utcnow() + dt.timedelta(minutes=330)).date().isoformat()
c = sqlite3.connect("file:%s?mode=ro" % sys.argv[1], uri=True)
d = c.execute("SELECT MAX(substr(visit_date,1,10)) FROM patient_visit WHERE substr(visit_date,1,10)<?", (t,)).fetchone()[0]
n = c.execute("SELECT COUNT(DISTINCT clinic_id) FROM patient_visit WHERE substr(visit_date,1,10)=? AND UPPER(TRIM(COALESCE(had_procedure,''))) IN ('Y','YES','TRUE','1')", (d,)).fetchone()[0]
print("%s: %d with a procedure" % (d, n))
