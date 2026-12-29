"""walk_s1725.py -- S1725_CONSOLE_MISSED_ONLY's proof, run by its installer on the server (the parent, S816, 29-Dec-2026).
READ ONLY: the live console.db, inbox and finance.db are opened read-only by the code's own readers; the follow-up list is
read WITHOUT its live wrapper (call_rules.followup_list, share_write=False), so no store is written.
  python3 walk_s1725.py <overlay_dir>   -- the files in <overlay_dir> are imported before /root/portal's own (an empty
                                           folder = the live files: the control, which must go red).
Proves: the missed-call rows of the Call Console (call_list_page.waiting) and the whole page (calls_console.render) are
EQUAL, character for character, whether the staff builder makes only the missed-call rows (the kit) or everything
(as today), at eight moments of the last three days; and the kit's way is faster. Prints no patient data: counts,
milliseconds and check names only."""
import sys, os, io, json, time, contextlib, datetime as dt
OV = os.path.abspath(sys.argv[1])
PORTAL = os.environ.get("S1725_PORTAL", "/root/portal")
os.chdir(PORTAL)
sys.path[:0] = [OV, PORTAL]
R = []


def ok(n, good, why=""):
    R.append((n, bool(good)))
    print("%s %s%s" % ("PASS" if good else "FAIL", n, (" -- " + why) if why else ""))


with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
    import portal
import calls_console as CC
import calls_staff as CS
import call_list_page as CLP
import call_rules as CRU

_FU = [None, None, None]


def _fu(conn, now, fin_db=None, inbox_path=None):
    """the follow-up list without its stores; one reading per connection and moment, as the live wrapper's own memo serves the page"""
    if _FU[0] is conn and _FU[1] == now:
        return _FU[2]
    d = CRU.followup_list(CC, conn, now, fin_db=fin_db, inbox_path=inbox_path, share_write=False)
    _FU[:] = [conn, now, d]
    return d


CC.followup_list = _fu
ORIG = CS.build_lists
import inspect
ok("W01 build_lists takes need", "need" in inspect.signature(ORIG).parameters)
ok("W02 waiting asks for the missed rows alone", 'need="missed"' in inspect.getsource(CLP.waiting))


def full(*a, **k):
    k["need"] = "all"
    return ORIG(*a, **k)


def conn():
    return CC._H["console_conn"]()


def rows_of(fn, now):
    CS.build_lists = fn
    c = conn()
    try:
        t = time.time()
        rows = CLP.waiting(c, now)
        return json.dumps(rows, default=str, sort_keys=True), len(rows), (time.time() - t) * 1000
    finally:
        c.close()
        CS.build_lists = ORIG


now0 = CC.now_ist().replace(second=0, microsecond=0)
d0 = now0.date()
moments = [now0]
for back, hm in ((0, "11:30"), (0, "13:30"), (0, "17:30"), (1, "12:00"), (1, "18:30"), (2, "10:30"), (2, "19:45")):
    m = dt.datetime.combine(d0 - dt.timedelta(days=back), dt.time(int(hm[:2]), int(hm[3:])))
    if m < now0:
        moments.append(m)
total, t_kit, t_all = 0, 0.0, 0.0
for i, m in enumerate(moments):
    try:
        a, n, ta = rows_of(ORIG, m)            # the kit's way (waiting asks need="missed")
        b, n2, tb = rows_of(full, m)           # everything made, as today
        same = a == b
        total += n
        ok("W03.%d rows equal at %s (%d rows)" % (i, m.strftime("%d-%b %H:%M"), n), same and n == n2, "" if same else "the rows differ")
    except Exception as ex:                    # noqa: BLE001
        ok("W03.%d rows at %s" % (i, m.strftime("%d-%b %H:%M")), False, type(ex).__name__ + ": " + str(ex)[:120])
ok("W04 rows judged across the moments: %d" % total, total >= 1, "no missed-call row anywhere: equality is not proven")
for t_ in (0,):
    try:
        x, y = [], []
        for fn, out in ((full, y), (ORIG, x), (full, y), (ORIG, x)):
            CS.build_lists = fn
            c = conn()
            try:
                with portal.app.test_request_context("/portal/console"):
                    t = time.time()
                    out.append(CC.render(c, {}, now=now0))
                    out.append((time.time() - t) * 1000)
            finally:
                c.close()
                CS.build_lists = ORIG
        t_kit, t_all = min(x[1], x[3]), min(y[1], y[3])
        ok("W05 the whole Call Console page equal (%d bytes)" % len(x[0]), x[0] == y[0] == x[2] == y[2] and len(x[0]) > 50000)
    except Exception as ex:                    # noqa: BLE001
        ok("W05 the whole Call Console page", False, type(ex).__name__ + ": " + str(ex)[:120])
ok("W06 the page faster: %d ms with the kit, %d ms as today" % (t_kit, t_all), t_kit > 0 and t_kit < t_all)
good = sum(1 for _n, g in R if g)
print("RESULT S1725 %d/%d" % (good, len(R)))
