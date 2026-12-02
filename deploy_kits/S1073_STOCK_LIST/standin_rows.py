# Stand-in /finance/stockcheck/api/rows answer in the live shape (the spine is out of reach in the VM): twelve made-up items, one per state.
import json, sys
def row(item, state, core, marg, gap, arrived=0, **kw):
    t = lambda v: "" if v is None else "%d:%d" % (v // 10, v % 10)
    r = dict(approx=False, arrived=arrived, arrived_t=t(arrived) if arrived else "", base_at="2026-11-26T14:40:47", base_day="2026-11-26",
             base_kind="darpan", consumable=state == "consumable", core=core, core_t=t(core), evening=False, flags="", forms=[], gap=gap,
             gap_t="" if gap is None else ("+" if gap > 0 else "−") + t(abs(gap)), item=item, key=item, late=[], lines=[], marg=marg,
             marg_t=t(marg), named=None, ortho=False, pack=10, pieces=False, shelf=core, state=state, words="")
    r.update(kw); return r
R = [row("WALK AGREE A", "agree", 50, 50, 0), row("WALK ZERO B", "agree", 0, 0, 0), row("WALK LOOK C", "look", 15, 20, -5),
     row("WALK WAIT D", "waiting", 13, 10, 3), row("WALK WAIT E", "waiting", 10, 10, 0), row("WALK BEHIND F", "marg_behind", 10, -4, None),
     row("WALK ARRIVED G", "agree", 30, 10, 0, arrived=20, lines=[dict(vendor="WALK DEALER", stamp="B-0001", at="2026-12-01T10:00", qty=20)]),
     row("WALK NOSHELF H", "no_shelf", None, 30, None), row("WALK NOSHELF I", "no_shelf", None, 0, None), row("WALK CONS J", "consumable", 5, 5, 0),
     row("WALK LOOK K", "look", 2, 6, -4, ortho=True), row("WALK ZERO L", "agree", 0, 0, 0)]
look = [r for r in R if r["state"] in ("look", "waiting") and r["gap"] not in (None, 0)]
tot = dict(items=len(R), look=len(look), arrived=sum(1 for r in R if r["arrived"]), noshelf=sum(1 for r in R if r["state"] == "no_shelf"),
           agree=sum(1 for r in R if r["gap"] == 0 and r["state"] in ("agree", "waiting")),
           agree_in_stock=sum(1 for r in R if r["gap"] == 0 and r["state"] in ("agree", "waiting") and r["marg"] > 0),
           behind=sum(1 for r in R if r["state"] == "marg_behind"), consumable=sum(1 for r in R if r["state"] == "consumable"), late=0, counts=0, count_only=0)
J = dict(ok=True, at="2026-12-02T10:39:18", cached=False, rows=R, counts=[], older_counts=0, next_list=[], next_day="Sat 05-12", asks=[], count_only=[],
         reports=dict(built_at="02-12-2026 10:39 IST", closing_as_on="01-12-2026", closing_at="02-12-2026 07:06 IST", closing_printed="01-12-2026",
                      kind_word="printed the next day", purchase_to="01-12-2026"), totals=tot, evening_hour=17, bill_over_tap=True, version="1.9",
         record=dict(built_at="2026-12-02T10:39:03", n_rows=len(R), took_s=3.1, version="1.3", rebuilding=False))
d = json.load(open(sys.argv[1])); d["/finance/stockcheck/api/rows"] = json.dumps(J); json.dump(d, open(sys.argv[1], "w"))
print("stand-in rows", len(R), tot)
