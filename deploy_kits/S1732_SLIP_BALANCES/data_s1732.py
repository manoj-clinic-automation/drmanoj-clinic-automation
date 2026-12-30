"""data_s1732.py <finance.db> -- S1732's one data step (D1760, his 29-Dec 21:09 rulings): slips 1828 (HBK fibre slab, Rs 3,000 - 600) and 1829
(shoulder X-ray, Rs 500) of 29-Dec-2026 marked as his own balances. Run again it changes nothing; a slip that has changed since is left alone and named."""
import sqlite3, sys
sys.path.insert(0, ".")
import slip_balance as SB
c = sqlite3.connect(sys.argv[1], timeout=30); c.row_factory = sqlite3.Row
for no, kind, owed in ((1828, "proc", 240000), (1829, "xray", 50000)):
    r = c.execute("SELECT s.id, i.id AS iid, i.price_p, i.discount_p FROM slip s JOIN slip_item i ON i.slip_id=s.id WHERE s.series='xp' AND s.slip_no=? AND s.day='2026-12-29' "
                  "AND s.state='ok' AND i.kind=?", (no, kind)).fetchall()
    if len(r) != 1 or r[0]["price_p"] - r[0]["discount_p"] != owed:
        print("DATA slip %d: changed since 29-Dec -- left as it is" % no); continue
    if SB.on_slip(c, r[0]["id"]):
        print("DATA slip %d: already a balance" % no); continue
    try:
        x = SB.mark(c, "manoj", r[0]["id"], [r[0]["iid"]], "S1732 data step: his rulings of 29-Dec 21:09")[0]
        print("DATA slip %d: balance %s, open" % (no, SB.rs(x["amount_p"])))
    except Exception as ex:
        print("DATA slip %d: not marked (%s)" % (no, str(ex)[:120]))
print("DATA done")
