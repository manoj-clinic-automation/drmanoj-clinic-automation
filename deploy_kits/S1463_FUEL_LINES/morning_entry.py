"""morning_entry.py -- S1145_MORNING_ENTRIES (S641, 07-Dec-2026; the S638 plan s1 + mock-up v6 FINAL, his 'Okay' 19:03 06-Dec).

THE STAFF'S "SUBAH KI ENTRY" CARD (Roman Hinglish) AND HIS 7-MORNING STRIP (English).
    Each staff card shows only that person's own morning lines. A line turns green ONLY on the real entry, read by that
    line's own reader -- never a second sum:
        Docterz reports        aaj_kaam's own line rec.docterz_morning (the two night exports)        reception   09:00
        Register (kal ka)      the duty alisha.counter_sheet (clinic_register_day)                    reception   09:30
        X-ray film count       the duty reception.xray_film_count (xf_count, both sizes, today)       reception   09:30
        Scooty / Bike petrol   /root/assetapp/assets.db rm_vfuel, READ ONLY -- or "Kal kuch nahi hua" both        09:30
        Bike meter (aaj ka)    assets.db rm_vreading source 'meter' today -- or "meter skip"          both        09:30
        X-ray photos           the duty alisha.xray_photo                                             reception   11:00
        Blood report baaki     the duty alisha.check_blood (no "nahi" tap)                            reception   11:00
        Service / repair       assets.db rm_job_paper / rm_job, READ ONLY -- or "nahi"                shavez      11:00
        Kal ke procedures      the Scan App's own door /scanapp/procroom/morning/api/open, asked in
                               the person's browser (as Aaj ka kaam asks it)                          shavez      11:00
        Genset diesel (LAST)   assets.db rm_fuel for the genset (rm.genset_asset), READ ONLY -- or "nahi"   both  09:30
    A shared line (scooty, bike, genset) closes for both cards when either answers. "Kal" is the window from the last
    card morning to this one (noon to noon): a Monday asks about Saturday afternoon and Sunday. No card on a Sunday or a
    clinic holiday (finance_app.clinic_holidays). A missed vehicle / genset / repair line stays on the card with its date.
    The card is NOT a gate: nothing here locks a person out of Aaj ka kaam (A-D241).
STORE: NEW table morning_answer (the taps; this file its one writer) and morning_mark (the first moment each line of a
    day was seen done -- the strip's 'late'); every other figure is read from its own table. assets.db opened mode=ro.
ADDRESSES (mounted from aaj_kaam.init's chain -- no finance_app.py edit):
    GET  /finance/subah                  the signed-in staff's card; the owner: a choice of the two cards (?as=reception|shavez)
    GET  /finance/subah/api/card         the card as JSON (the page and, later, the home tile read it)
    POST /finance/subah/api/answer       {line, day, answer: nahi|skip|all}
    POST /finance/subah/api/seen         {line: procroom, day, open: n} -- the browser's read of the Scan App's door
    GET  /finance/subah/strip            his 7 mornings (owner only)
    GET  /finance/subah/day/<yyyy-mm-dd> one morning: what was entered, by whom, when (owner only)
S1463 (S735, 18-Dec-2026; D1526, D1527 -- his words 12:38 and 13:24): from the day in setting morning.fuel_today (laid by the install; without it, all as before)
    * scooty and bike ask "Aaj petrol bhara?": a fill DATED that day answers it, whatever the hour it was entered, or "Nahi". The bike waits for a meter only
      while setting morning.bike_meter is 'on' (its meter does not work).
    * the scooty's km from the tracker mail since its last fill against what Rs 200 of petrol runs (30 km until four fills have taught it): past that, the line
      says so in red and Shavez and Shivani are told once for that fill (morning_push.py).
    * the genset asks nothing: it shows Sukhveer's last Monday reading (assets.db sj_diesel, READ ONLY) with its date. Below 25 % and no diesel entered since: red,
      and everybody is told each morning until a fill is entered or a newer reading is 25 % or more. A Monday with no reading says so.
Switch: setting morning.on ('on' = staff see it); morning.from = the first card day (laid by the install).
"""
import datetime as dt
import html as _h
import json
import os
import re
import sqlite3
import sys

VERSION = "S1463 1.2"
ASSETS_DB = os.environ.get("ASSETS_DB", "/root/assetapp/assets.db")
ON_KEY = "morning.on"
FROM_KEY = "morning.from"
CUT = "12:00"                              # the card's morning ends at noon: 'kal' runs from the last card day's noon to this noon
LOOKBACK = 6                               # card days a missed vehicle / genset / repair line is carried
DAY_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
LOGIN_CARD = {"shivani": "reception", "alisha": "reception", "reception": "reception", "shavez": "shavez"}
CARD_NAME = {"reception": "Reception", "shavez": "Shavez"}
DAYS_HI = ("Somvaar", "Mangalvaar", "Budhvaar", "Guruvaar", "Shukravaar", "Shanivaar", "Ravivaar")
DAYS_EN = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
MON = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")

# key, cards, Hinglish words, English (strip), due, kind, source, the door its "Bhariye / Kholiye" opens, 'nahi' allowed
LINES = (
    dict(key="docterz", cards=("reception",), hi="Docterz reports (kal raat)", en="Docterz", due="09:00", kind="duty",
         duty="rec.docterz_morning", door="/finance/aaj", go="Kholiye", nahi=False),
    dict(key="register", cards=("reception",), hi="Register se Docterz daily collection (kal ka)", en="Register", due="09:30",
         kind="duty", duty="alisha.counter_sheet", door="/finance/clinic/register", go="Bhariye", nahi=False),
    dict(key="film", cards=("reception",), hi="X-ray film count — Fuji machine ki screen se (8×10, 11×14)", en="Film count",
         due="09:30", kind="duty", duty="reception.xray_film_count", door="/finance/slips/film/subah", go="Likhiye", nahi=False),
    dict(key="scooty", cards=("reception", "shavez"), hi="Scooty — kal petrol?", en="Scooty", due="09:30", kind="veh",
         vkey="scooty", door="/scanapp/rm/vehicles/log", go="Haan, bhariye", nahi=True),
    dict(key="bike", cards=("reception", "shavez"), hi="Bike — kal petrol? aaj ka meter", en="Bike", due="09:30", kind="bike",
         vkey="bike", door="/scanapp/rm/vehicles/log", go="Bhariye", nahi=True),
    dict(key="xray", cards=("reception",), hi="X-ray photos — kal ke folder mein", en="X-ray photos", due="11:00", kind="duty",
         duty="alisha.xray_photo", door="/finance/slips/pending?t=xray", go="Kholiye", nahi=False),
    dict(key="blood", cards=("reception",), hi="Blood report baaki — aaj subah tak aani thi", en="Blood reports", due="11:00",
         kind="duty", duty="alisha.check_blood", door="/finance/checks", go="Report baaki kholiye", nahi=False),
    dict(key="repair", cards=("shavez",), hi="Service / repair — genset, scooty, bike", en="Repairs", due="11:00", kind="repair",
         door="/scanapp/desk", go="Parchi scan", nahi=True),
    dict(key="procroom", cards=("shavez",), hi="Kal ke procedures — kit bhariye", en="Procedure kit", due="11:00", kind="fetch",
         fetch="/scanapp/procroom/morning/api/open", door="/scanapp/procroom/morning", go="Kholiye", nahi=False),
    dict(key="genset", cards=("reception", "shavez"), hi="Genset — kal diesel bhara?", en="Genset", due="09:30", kind="genset",
         door="/scanapp/rm/fuel", go="Bhariye", nahi=True),
)
BY_KEY = {ln["key"]: ln for ln in LINES}
CARD_ORDER = {"reception": ("docterz", "register", "film", "scooty", "bike", "xray", "blood", "genset"),
              "shavez": ("scooty", "bike", "repair", "procroom", "genset")}
STRIP_ORDER = ("docterz", "register", "film", "genset", "scooty", "bike", "repair", "xray", "blood", "procroom")
CARRY = ("scooty", "bike", "genset", "repair")          # a missed day of these stays on the card with its date (the genset only before S1463's day)
ALL_NAHI = {"reception": ("scooty", "bike", "genset"), "shavez": ("scooty", "bike", "genset", "repair")}
ALL_WORDS = {"reception": "Kal diesel, petrol — kuch nahi hua", "shavez": "Kal diesel, petrol, service — kuch nahi hua"}
# ---- S1463
FUEL_KEY = "morning.fuel_today"            # the first card day of the new questions; absent = the old ones
BIKE_KEY = "morning.bike_meter"            # 'on' once the bike's meter works again
LOW_PCT = 25                               # his figure
KM_200 = 30                                # km on Rs 200 of petrol until LEARN_N fills have been measured
LEARN_N = 4
VEH_HI = {"scooty": "Scooty", "bike": "Bike"}
VEH_HD = {"scooty": "स्कूटी", "bike": "बाइक"}
NEW_ALL_NAHI = {"reception": ("scooty", "bike"), "shavez": ("scooty", "bike", "repair")}
NEW_ALL_WORDS = {"reception": "Aaj petrol nahi bhara — dono", "shavez": "पेट्रोल, सर्विस — कुछ नहीं हुआ"}
DAYS_HD = ("सोमवार", "मंगलवार", "बुधवार", "गुरुवार", "शुक्रवार", "शनिवार", "रविवार")
MON_HD = ("जनवरी", "फ़रवरी", "मार्च", "अप्रैल", "मई", "जून", "जुलाई", "अगस्त", "सितंबर", "अक्टूबर", "नवंबर", "दिसंबर")

ANSWER_SQL = ("CREATE TABLE IF NOT EXISTS morning_answer (id INTEGER PRIMARY KEY, day TEXT NOT NULL, line TEXT NOT NULL, "
              "answer TEXT NOT NULL, by_whom TEXT NOT NULL, at TEXT NOT NULL)")
ANSWER_IDX = "CREATE UNIQUE INDEX IF NOT EXISTS morning_answer_one ON morning_answer(day, line, answer)"
MARK_SQL = ("CREATE TABLE IF NOT EXISTS morning_mark (day TEXT NOT NULL, line TEXT NOT NULL, done_at TEXT NOT NULL, "
            "how TEXT NOT NULL DEFAULT '', PRIMARY KEY (day, line))")


# ============================================================================================ small helpers
def esc(s):
    return _h.escape(str(s if s is not None else ""), quote=True)


def dmw(day):
    """'Tue 08-Dec' (English) from an ISO day."""
    d = dt.date.fromisoformat(day)
    return "%s %02d-%s" % (DAYS_EN[d.weekday()], d.day, MON[d.month - 1])


def dmh(day):
    """'Mangalvaar 08-Dec' (Hinglish) from an ISO day."""
    d = dt.date.fromisoformat(day)
    return "%s %02d-%s" % (DAYS_HI[d.weekday()], d.day, MON[d.month - 1])


def dmd(day):
    """S1463: 'मंगलवार 15 दिसंबर' -- Shavez's lines."""
    d = dt.date.fromisoformat(str(day)[:10])
    return "%s %d %s" % (DAYS_HD[d.weekday()], d.day, MON_HD[d.month - 1])


def hm(ts):
    return str(ts or "")[11:16]


def name_of(login):
    return str(login or "").strip().title() or "?"


def _iso(v):
    v = str(v or "").strip()[:10]
    return v if DAY_RE.match(v) else None


def setting(con, key):
    try:
        r = con.execute("SELECT value FROM setting WHERE key=?", (key,)).fetchone()
    except sqlite3.Error:
        return None
    return (r[0] if r else None)


def holidays(first, upto):
    """The clinic's holidays from the attendance system, through finance_app's own reader; {} when it cannot be read
    (then Sunday alone closes the card -- the same fail-soft as that reader's)."""
    for name in ("finance_app", "__main__"):
        m = sys.modules.get(name)
        f = getattr(m, "clinic_holidays", None) if m is not None else None
        if callable(f):
            try:
                return f(first, dt.date.fromisoformat(upto)) or {}
            except Exception:                                      # noqa: BLE001
                return {}
    return holidays_direct(first, upto)


def holidays_direct(first, upto):
    """Outside the app (the alerts' cron): the same two rows finance_app.clinic_holidays reads, from the same file, read only."""
    out = {}
    p = os.environ.get("FINANCE_ATTENDANCE_DB", "/root/staff_register/staff_register.db")
    try:
        if not os.path.exists(p):
            return out
        ac = sqlite3.connect("file:%s?mode=ro" % p, uri=True, timeout=5)
        try:
            for q in ("SELECT reg_date, COALESCE(note,'') FROM clinic_holiday WHERE reg_date BETWEEN ? AND ?",
                      "SELECT fest_date, COALESCE(name,'') FROM festival_day WHERE clinic_closed=1 AND fest_date BETWEEN ? AND ?"):
                try:
                    for r in ac.execute(q, (first, upto)):
                        out.setdefault(r[0], r[1] or "clinic holiday")
                except sqlite3.Error:
                    pass
        finally:
            ac.close()
    except Exception:                                              # noqa: BLE001
        return {}
    return out


class Days:
    """Which days have a card: not Sunday, not a clinic holiday. One holiday read per request."""

    def __init__(self, today, hol=None):
        self.today = today
        first = (today - dt.timedelta(days=40)).isoformat()
        self.hol = holidays(first, today.isoformat()) if hol is None else hol

    def card(self, d):
        return d.weekday() != 6 and d.isoformat() not in self.hol

    def prev(self, d):
        """The card day before d (at most 14 back)."""
        x = d
        for _ in range(14):
            x -= dt.timedelta(days=1)
            if self.card(x):
                return x
        return d - dt.timedelta(days=1)

    def window(self, d):
        """'Kal' for the card of day d: [the last card day's noon, d's noon)."""
        return "%s %s:00" % (self.prev(d).isoformat(), CUT), "%s %s:00" % (d.isoformat(), CUT)

    def span(self, d):
        """The calendar days 'kal' covers for card d: the last card day to yesterday."""
        p = self.prev(d)
        out, x = [], p
        while x < d:
            out.append(x.isoformat())
            x += dt.timedelta(days=1)
        return out

    def back(self, d, n, floor):
        """Up to n card days before d, not before floor (ISO), newest first."""
        out, x = [], d
        for _ in range(n):
            x = self.prev(x)
            if floor and x.isoformat() < floor:
                break
            out.append(x)
        return out


# ============================================================================================ the readers (all read only)
def assets_con():
    """assets.db, read only; None when it is not there (the vehicle lines then ask for the tap)."""
    if not ASSETS_DB or not os.path.exists(ASSETS_DB):
        return None
    try:
        c = sqlite3.connect("file:%s?mode=ro" % ASSETS_DB, uri=True, timeout=5)
        c.row_factory = sqlite3.Row
        return c
    except sqlite3.Error:
        return None


def _in_window(row_day, row_at, w, span):
    """A fill counts for the card whose window holds the moment it was ENTERED; a back-dated entry (entered on another day
    than its own date) counts by its date."""
    at = str(row_at or "").replace("T", " ")[:19]
    if at[:10] == str(row_day or "") or not row_day:
        return w[0] <= at < w[1]
    return row_day in span


class Assets:
    """The Scan App's vehicle, genset and repair rows, read only, each at most once per request."""

    def __init__(self):
        self.con = assets_con()
        self.err = None if self.con is not None else "assets.db not readable"
        self._veh = None
        self._gen = None

    def close(self):
        if self.con is not None:
            self.con.close()

    def vehicle(self, vkey):
        if self.con is None:
            return None
        if self._veh is None:
            try:
                self._veh = {r["vkey"]: r for r in self.con.execute("SELECT id, vkey, name FROM rm_vehicle WHERE active=1")}
            except sqlite3.Error as ex:
                self.err, self._veh = str(ex), {}
        return self._veh.get(vkey)

    def fills(self, vkey, w, span):
        v = self.vehicle(vkey)
        if v is None:
            return []
        try:
            rows = self.con.execute("SELECT day, rupees, litres, by_whom, at FROM rm_vfuel WHERE vehicle_id=? AND voided_at='' "
                                    "AND (at >= ? OR day >= ?) ORDER BY at", (v["id"], w[0], span[0] if span else w[0][:10])).fetchall()
        except sqlite3.Error as ex:
            self.err = str(ex)
            return []
        return [r for r in rows if _in_window(r["day"], r["at"], w, span)]

    def meter(self, vkey, day):
        v = self.vehicle(vkey)
        if v is None:
            return None
        try:
            return self.con.execute("SELECT meter, by_whom, at FROM rm_vreading WHERE vehicle_id=? AND day=? AND source='meter' "
                                    "AND voided_at='' ORDER BY id DESC LIMIT 1", (v["id"], day)).fetchone()
        except sqlite3.Error as ex:
            self.err = str(ex)
            return None

    def genset(self):
        if self.con is None:
            return None
        if self._gen is None:
            try:
                r = self.con.execute("SELECT value FROM settings WHERE key='rm.genset_asset'").fetchone()
                aid = int(str(r[0]).strip()) if r and str(r[0] or "").strip().isdigit() else 0
                a = self.con.execute("SELECT id, created_at FROM assets WHERE id=?", (aid,)).fetchone() if aid else None
                self._gen = (a["id"], a["created_at"] or "") if a else ()
            except (sqlite3.Error, ValueError) as ex:
                self.err, self._gen = str(ex), ()
        return self._gen or None

    def diesel(self, w, span):
        g = self.genset()
        if not g:
            return []
        try:
            rows = self.con.execute("SELECT day, litres, rupees, tank_before, tank_after, by_whom, at FROM rm_fuel WHERE asset_id=? "
                                    "AND asset_created_at=? AND voided_at='' AND (at >= ? OR day >= ?) ORDER BY at",
                                    (g[0], g[1], w[0], span[0] if span else w[0][:10])).fetchall()
        except sqlite3.Error as ex:
            self.err = str(ex)
            return []
        return [r for r in rows if _in_window(r["day"], r["at"], w, span)]

    def fills_on(self, vkey, day):
        """S1463: the fills DATED that day, whatever the hour they were entered."""
        v = self.vehicle(vkey)
        if v is None:
            return []
        try:
            return self.con.execute("SELECT day, rupees, litres, by_whom, at FROM rm_vfuel WHERE vehicle_id=? AND voided_at='' AND day=? ORDER BY at",
                                    (v["id"], day)).fetchall()
        except sqlite3.Error as ex:
            self.err = str(ex)
            return []

    def petrol(self, vkey):
        """S1463: {day, rupees, km, limit, per, due} since the vehicle's last fill, by the tracker's km; None with no fill or no tracker."""
        v = self.vehicle(vkey)
        if v is None:
            return None
        try:
            f = [(r[0], float(r[1] or 0)) for r in self.con.execute("SELECT day, SUM(rupees) FROM rm_vfuel WHERE vehicle_id=? AND voided_at='' GROUP BY day ORDER BY day",
                                                                   (v["id"],))]
            km = {r[0]: float(r[1] or 0) for r in self.con.execute("SELECT day, MAX(km) FROM rm_vreading WHERE vehicle_id=? AND source='tracker' AND voided_at='' "
                                                                  "AND km IS NOT NULL GROUP BY day", (v["id"],))}
        except sqlite3.Error as ex:
            self.err = str(ex)
            return None
        f = [x for x in f if x[1] > 0]
        if not f or not km:
            return None
        runs = []
        for (d0, r0), (d1, _r1) in zip(f, f[1:]):
            a, b = dt.date.fromisoformat(d0), dt.date.fromisoformat(d1)
            days = [(a + dt.timedelta(days=i)).isoformat() for i in range(1, (b - a).days + 1)]
            have = [x for x in days if x in km]
            if len(days) - len(have) <= 1 and have:            # a run with two or more days of no tracker mail teaches nothing
                runs.append(sum(km[x] for x in have) / r0 * 200.0)
        per = float(KM_200)
        if len(runs) >= LEARN_N:
            last = sorted(runs[-8:])
            per = min(60.0, max(20.0, 0.9 * last[len(last) // 2]))
        day, rupees = f[-1]
        ran, limit = sum(k for d, k in km.items() if d > day), per * rupees / 200.0
        return dict(day=day, rupees=rupees, km=ran, limit=limit, per=per, runs=len(runs), due=ran >= limit)

    def tank(self, day):
        """S1463: (the last reading on or before the day, the last diesel entered after it) -- rows or None. Raises sqlite3.Error."""
        if self.con is None:
            raise sqlite3.OperationalError(self.err or "assets.db not readable")
        rd = self.con.execute("SELECT day, pct, by_whom, at FROM sj_diesel WHERE voided_at='' AND day<=? ORDER BY day DESC, id DESC LIMIT 1", (day,)).fetchone()
        g = self.genset()
        fl = None
        if g and rd is not None:
            fl = self.con.execute("SELECT day, litres, rupees, by_whom, at FROM rm_fuel WHERE asset_id=? AND asset_created_at=? AND voided_at='' AND day<=? "
                                  "AND (day > ? OR (day = ? AND replace(COALESCE(at,''),'T',' ') > ?)) ORDER BY day DESC, at DESC LIMIT 1",
                                  (g[0], g[1], day, rd["day"], rd["day"], str(rd["at"] or "").replace("T", " "))).fetchone()
        return rd, fl

    def repairs(self, w):
        """R&M papers joined to a job (the desk makes the job at its Save) and jobs made, inside the window."""
        if self.con is None:
            return []
        try:
            return self.con.execute(
                "SELECT j.title AS title, p.added_by AS by_whom, p.added_at AS at FROM rm_job_paper p JOIN rm_job j ON j.id = p.job_id "
                "WHERE p.voided_at='' AND j.voided_at='' AND p.added_at >= ? AND p.added_at < ? "
                "UNION SELECT j.title, j.made_by, j.made_at FROM rm_job j WHERE j.voided_at='' AND j.made_at >= ? AND j.made_at < ? "
                "ORDER BY 3", (w[0], w[1], w[0], w[1])).fetchall()
        except sqlite3.Error as ex:
            self.err = str(ex)
            return []


def answers(con, days):
    """{(day, line): {answer: (by, at)}} for the given days."""
    out = {}
    if not days:
        return out
    try:
        q = "SELECT day, line, answer, by_whom, at FROM morning_answer WHERE day IN (%s)" % ",".join("?" * len(days))
        for r in con.execute(q, list(days)):
            out.setdefault((r[0], r[1]), {})[r[2]] = (r[3], r[4])
    except sqlite3.Error:
        pass                                                   # no tap ever made: the table is not there yet
    return out


def marks(con, first, last):
    out = {}
    try:
        for r in con.execute("SELECT day, line, done_at, how FROM morning_mark WHERE day BETWEEN ? AND ?", (first, last)):
            out[(r[0], r[1])] = (r[2], r[3])
    except sqlite3.Error:
        pass
    return out


def rs(v):
    try:
        f = float(v)
    except (TypeError, ValueError):
        return "Rs ?"
    return "Rs %s" % ("{:,.0f}".format(f) if f == int(f) else "{:,.2f}".format(f))


def num(v):
    try:
        f = float(v)
    except (TypeError, ValueError):
        return "?"
    return "{:,.0f}".format(f) if f == int(f) else "%g" % f


# ============================================================================================ one line, one day
class Morning:
    """One request's reading of the morning lines. `rd` is aaj_kaam's Reader (its duty readers), opened lazily."""

    def __init__(self, db_path, con, now=None, hol=None):
        self.p = db_path
        self.con = con
        self.now = now or dt.datetime.now().replace(microsecond=0)
        self.today = self.now.date()
        self.days = Days(self.today, hol)
        self.floor = _iso(setting(con, FROM_KEY)) or self.today.isoformat()
        self.on = str(setting(con, ON_KEY) or "").strip().lower() == "on"
        self.assets = Assets()
        self.fuel_from = _iso(setting(con, FUEL_KEY))              # S1463
        self.bike_meter = str(setting(con, BIKE_KEY) or "").strip().lower() == "on"
        self._rd = None
        self._ak = sys.modules.get("aaj_kaam")

    def close(self):
        self.assets.close()
        if self._rd is not None:
            self._rd.close()

    def reader(self):
        if self._rd is None:
            ak = self._ak
            if ak is None:
                import aaj_kaam as ak                           # noqa: PLC0415
                self._ak = ak
            self._rd = ak.Reader(self.p, self.now)
        return self._rd

    def new(self, day):
        """S1463: does this card day ask the new questions?"""
        return bool(self.fuel_from) and str(day) >= self.fuel_from

    def _genset_new(self, day, out):
        """S1463: nothing is asked. The last reading with its date; red only when it is below LOW_PCT and no diesel was entered after it."""
        d = dt.date.fromisoformat(day)
        try:
            rd, fl = self.assets.tank(day)
        except sqlite3.Error as ex:
            out["err"] = str(ex)
            return out
        mon = (d - dt.timedelta(days=d.weekday())).isoformat()
        due = day > mon or day < self.today.isoformat() or self.now.strftime("%H:%M") >= CUT      # this Monday's reading is due by its noon
        out["at"] = day + " 09:00:00"
        out["how"] = "reading"
        if rd is None:
            out.update(done=True, line_hi="Genset: diesel ki reading abhi tak nahi aayi", line_hd="जनरेटर: डीज़ल की रीडिंग अभी तक नहीं आई", en="no reading yet")
            return out
        pct, who, n = int(rd["pct"]), name_of(rd["by_whom"]), rd["day"]
        out["pct"], out["read_day"], out["who"] = pct, n, rd["by_whom"]
        hi, hd, en = "%d%% (%s)" % (pct, dmh(n)), "%d%% (%s)" % (pct, dmd(n)), "%d%% on %s (%s)" % (pct, dmw(n), who)
        if pct < LOW_PCT and fl is None:
            out.update(done=False, red=True, line_hi="Genset: diesel %s — %d%% se kam, aaj bharwaiye" % (hi, LOW_PCT),
                       line_hd="जनरेटर: डीज़ल %s — %d%% से कम, आज भरवाइए" % (hd, LOW_PCT), en=en + ", below %d%%, not filled yet" % LOW_PCT)
        elif pct < LOW_PCT:
            out.update(done=True, line_hi="Genset: diesel bhar diya, %s L (%s)" % (num(fl["litres"]), dmh(fl["day"])),
                       line_hd="जनरेटर: डीज़ल भर दिया, %s L (%s)" % (num(fl["litres"]), dmd(fl["day"])),
                       en="filled %s L %s (%s); the reading was %s" % (num(fl["litres"]), dmw(fl["day"]), name_of(fl["by_whom"]), en))
        elif n < mon and due:
            out.update(done=True, line_hi="Genset: is Somvaar ki diesel reading nahi aayi — pichhli %s" % hi,
                       line_hd="जनरेटर: इस सोमवार की डीज़ल रीडिंग नहीं आई — पिछली %s" % hd, en="no reading this Monday; the last %s" % en)
        else:
            out.update(done=True, line_hi="Genset: diesel %s" % hi, line_hd="जनरेटर: डीज़ल %s" % hd, en=en)
        out["words"] = "reading: %s" % who
        return out

    def applies(self, key, day):
        """Does the line exist on this day's card? The Docterz line not when 'kal' was not a working day (Monday)."""
        d = dt.date.fromisoformat(day)
        if not self.days.card(d):
            return False
        if key == "docterz":
            y = d - dt.timedelta(days=1)
            return self.days.card(y)
        return True

    def duty(self, ln):
        """Today only: the duty's own reader through aaj_kaam (floor, holds and all). (done, n, since, door, err)."""
        try:
            rd = self.reader()
            st = self._ak.line_state(rd, {"id": ln["duty"], "when": "first", "own": False})
        except Exception as ex:                                # noqa: BLE001 -- the line shows it could not be read
            return None, 0, None, ln["door"], str(ex)[:160]
        if st.get("err") or st.get("kind") != "job":
            return None, 0, None, st.get("door") or ln["door"], st.get("err") or "not readable"
        n = 0
        if st["due"]:
            try:
                it = self.reader().item(ln["duty"])
                n = int((it or {}).get("n") or 0)
            except Exception:                                  # noqa: BLE001
                n = 0
        return (not st["due"]), n, st.get("since"), st.get("door") or ln["door"], None

    def state(self, key, day, ans):
        """How one line of one day stands: dict(done, how, words, n, since, door, err, fetch)."""
        ln = BY_KEY[key]
        d = dt.date.fromisoformat(day)
        a = ans.get((day, key), {})
        out = dict(key=key, day=day, done=False, how="", words="", n=0, since=None, door=ln["door"], err=None, fetch=None,
                   who=None, at=None)
        if ln["kind"] == "duty":
            if day != self.today.isoformat():
                out["err"] = "past"                            # a duty is read for today only; a past day is the mark's
                return out
            done, n, since, door, err = self.duty(ln)
            out.update(done=bool(done), n=n, since=since, door=door or ln["door"], err=err, how="entry" if done else "")
            if done:
                out["words"], out["who"], out["at"] = self._duty_words(key, day)
            return out
        if ln["kind"] == "fetch":
            out["fetch"] = ln["fetch"]
            m = marks(self.con, day, day).get((day, key))
            if m:
                out.update(done=True, how="entry", at=m[0], words="Kit bhar di gayi · %s" % hm(m[0]))
            return out
        w, span = self.days.window(d), self.days.span(d)
        if ln["kind"] in ("veh", "bike"):
            new = self.new(day)                                    # S1463: "aaj petrol bhara?" -- by the fill's own date
            rows = self.assets.fills_on(ln["vkey"], day) if new else self.assets.fills(ln["vkey"], w, span)
            if rows:
                r = rows[-1]
                out.update(done=True, how="entry", who=r["by_whom"], at=r["at"],
                           words="%s · %s · %s" % (rs(sum(float(x["rupees"] or 0) for x in rows)), hm(r["at"]), name_of(r["by_whom"])))
            elif "nahi" in a:
                out.update(done=True, how="nahi", who=a["nahi"][0], at=a["nahi"][1],
                           words="%s · %s · %s" % ("Aaj nahi bhara" if new else "Kal kuch nahi hua", hm(a["nahi"][1]), name_of(a["nahi"][0])))
            if new:
                nm, hd = VEH_HI[key], VEH_HD[key]
                out["line_hi"], out["line_hd"] = "%s — aaj petrol bhara?" % nm, "%s — आज पेट्रोल भरा?" % hd
                if key == "scooty" and day == self.today.isoformat() and not rows:
                    p = self.assets.petrol(key)
                    if p and p["due"]:
                        out["petrol_due"] = p
                        out["line_hi"] = "Scooty %d km chal chuki — petrol bharwaiye. Aaj petrol bhara?" % round(p["km"])
                        out["line_hd"] = "स्कूटी %d km चल चुकी — पेट्रोल भरवाइए। आज पेट्रोल भरा?" % round(p["km"])
                        out["red"] = not out["done"]
            if new and ln["kind"] == "bike" and not self.bike_meter:
                out["petrol"], out["meter"] = out["done"], True     # the meter does not work: nobody is asked for it
            elif ln["kind"] == "bike":
                mt = self.assets.meter(ln["vkey"], day)
                petrol_ok = out["done"]
                if mt is not None:
                    meter_ok, mw = True, "meter %s (%s)" % (num(mt["meter"]), name_of(mt["by_whom"]))
                    out["at"] = max(str(out["at"] or ""), str(mt["at"] or "")) or None
                elif "skip" in a:
                    meter_ok, mw = True, "meter skip"
                    out["at"] = max(str(out["at"] or ""), str(a["skip"][1] or "")) or None
                elif day != self.today.isoformat():
                    meter_ok, mw = True, ""                    # a past day's meter cannot be typed now: only its petrol is asked
                else:
                    meter_ok, mw = False, "meter baaki"
                out["petrol"], out["meter"] = petrol_ok, meter_ok
                out["done"] = petrol_ok and meter_ok
                out["words"] = " · ".join(x for x in ((out["words"] if petrol_ok else "petrol baaki"), mw) if x)
                if out["done"] and out["how"] != "nahi":
                    out["how"] = "entry"
            if self.assets.err and not out["done"]:
                out["err"] = self.assets.err
            return out
        if ln["kind"] == "genset" and self.new(day):
            return self._genset_new(day, out)
        if ln["kind"] == "genset":
            rows = self.assets.diesel(w, span)
            if rows:
                r = rows[-1]
                out.update(done=True, how="entry", who=r["by_whom"], at=r["at"],
                           words="%s L · %s · %s" % (num(sum(float(x["litres"] or 0) for x in rows)), hm(r["at"]), name_of(r["by_whom"])))
            elif "nahi" in a:
                out.update(done=True, how="nahi", who=a["nahi"][0], at=a["nahi"][1],
                           words="Kal kuch nahi hua · %s · %s" % (hm(a["nahi"][1]), name_of(a["nahi"][0])))
            if self.assets.err and not out["done"]:
                out["err"] = self.assets.err
            return out
        if ln["kind"] == "repair":
            rows = self.assets.repairs(w)
            if rows:
                r = rows[-1]
                out.update(done=True, how="entry", who=r["by_whom"], at=r["at"],
                           words="%d parchi · %s" % (len(rows), hm(r["at"])))
            elif "nahi" in a:
                out.update(done=True, how="nahi", who=a["nahi"][0], at=a["nahi"][1],
                           words="Kal kuch nahi hua · %s · %s" % (hm(a["nahi"][1]), name_of(a["nahi"][0])))
            if self.assets.err and not out["done"]:
                out["err"] = self.assets.err
            return out
        return out

    def _duty_words(self, key, day):
        """The green line's small words: what was entered, when, by whom -- from the entry's own row."""
        try:
            if key == "film":
                rows = self.con.execute("SELECT size, remaining, saved_at, saved_by FROM xf_count c WHERE day=? AND void=0 AND "
                                        "id=(SELECT MAX(q.id) FROM xf_count q WHERE q.size=c.size AND q.day=c.day) ORDER BY size DESC",
                                        (day,)).fetchall()
                if rows:
                    at = max(str(r[2] or "") for r in rows)
                    return ("%s · %s · %s" % (" · ".join("%s %s" % (str(r[0]).replace("x", "×"), r[1]) for r in rows), hm(at),
                                              name_of(rows[0][3])), rows[0][3], at)
            if key == "register":
                y = self.days.prev(dt.date.fromisoformat(day)).isoformat()
                r = self.con.execute("SELECT entered_by, entered_at FROM clinic_register_day WHERE business_date=?", (y,)).fetchone()
                if r:
                    return "%s · %s" % (hm(r[1]), name_of(r[0])), r[0], r[1]
            if key == "docterz":
                y = (dt.date.fromisoformat(day) - dt.timedelta(days=1)).isoformat()
                r = self.con.execute("SELECT MAX(taken_at) FROM docterz_export WHERE business_date=? AND status='current' AND "
                                     "kind IN ('consultation','followup')", (y,)).fetchone()
                if r and r[0]:
                    return "Server par aa gayi · %s" % hm(r[0]), None, r[0]
        except sqlite3.Error:
            pass
        return "Kuch baaki nahi", None, None

    # ------------------------------------------------------------------------------------ one card
    def card(self, who):
        """The card of 'reception' or 'shavez' for today: today's lines + missed earlier lines (carried), and the marks."""
        today = self.today.isoformat()
        out = dict(who=who, name=CARD_NAME[who], day=today, day_hi=dmh(today), day_en=dmw(today), on=self.on,
                   open=self.days.card(self.today) and today >= self.floor, lines=[], done=0, total=0,
                   all_words=(NEW_ALL_WORDS if self.new(today) else ALL_WORDS)[who], all_keys=list((NEW_ALL_NAHI if self.new(today) else ALL_NAHI)[who]))
        if not out["open"]:
            out["why"] = ("Aaj chhutti — koi subah ki entry nahi." if not self.days.card(self.today)
                          else "Subah ki entry %s se shuru hogi." % dmh(self.floor))
            return out
        back = [x.isoformat() for x in self.days.back(self.today, LOOKBACK, self.floor)]
        ans = answers(self.con, [today] + back)
        mk = marks(self.con, back[-1] if back else today, today)
        for key in CARD_ORDER[who]:
            if not self.applies(key, today):
                continue
            s = self.state(key, today, ans)
            s.update(self._dress(key, today, s, mk))
            out["lines"].append(s)
        late_done = []
        for d in back:                                        # a missed day of a carried line stays, with its date
            for key in CARD_ORDER[who]:
                if key == "genset" and self.new(today):
                    continue                                  # S1463: the genset line is today's reading; no past day of it is asked
                if key in CARRY and self.applies(key, d):
                    s = self.state(key, d, ans)
                    if not s["done"]:
                        s.update(self._dress(key, d, s, mk))
                        out["lines"].append(s)
                    else:
                        late_done.append(s)                   # done since: its mark (late or on time) is written too
        out["total"] = len(out["lines"])
        out["done"] = sum(1 for s in out["lines"] if s["done"])
        self.mark([s for s in out["lines"] if s["done"]] + late_done, mk)
        if who == "shavez":                                   # S1463: his new lines in Devanagari
            for s in out["lines"]:
                if s.get("line_hd"):
                    s["hi"] = s["line_hd"] + ((" — %s" % dmd(s["day"])) if s["carried"] else "")
                    s["hd"] = True
                    if s.get("how") == "nahi":
                        s["words"] = s["words"].replace("Aaj nahi bhara", "आज नहीं भरा")
        return out

    def _dress(self, key, day, s, mk):
        ln = BY_KEY[key]
        late = (not s["done"]) and (day < self.today.isoformat() or self.now.strftime("%H:%M") >= ln["due"])
        back = None
        m = mk.get((day, key))
        if m and not s["done"] and not s.get("err"):
            back = "Pehle ✓ tha (%s) — phir baaki: naya kaam aaya%s." % (hm(m[0]), (" (%d)" % s["n"]) if s.get("n") else "")
        if s.get("line_hi"):                                  # S1463
            past = day != self.today.isoformat()
            return dict(hi=s["line_hi"].replace(" aaj ", " ") + " — %s" % dmh(day) if past else s["line_hi"], due=ln["due"], late=late or bool(s.get("red")),
                        go="Diesel bhara, likhiye" if ln["kind"] == "genset" else "Haan, likhiye", nahi=ln["kind"] in ("veh", "bike"), kind=ln["kind"],
                        back=None if ln["kind"] == "genset" else back, carried=past)
        return dict(hi=ln["hi"] if day == self.today.isoformat() else "%s — %s" % (ln["hi"].replace("kal ", "").replace("Kal ", ""), dmh(day)),
                    due=ln["due"], late=late, go=ln["go"], nahi=ln["nahi"], kind=ln["kind"], back=back,
                    carried=day != self.today.isoformat())

    def mark(self, done_states, known=None):
        """The first moment each line of a day was seen done -- written once, never moved (the strip's 'late'). Through a short
        connection of its own (never the app's shared one); only pairs not already marked; a busy database costs only the word."""
        if known is None and done_states:
            ds = sorted(s["day"] for s in done_states)
            known = marks(self.con, ds[0], ds[-1])
        rows = [(s["day"], s["key"], str(s.get("at") or self.now.isoformat(sep=" ")).replace("T", " ")[:19], s.get("how") or "")
                for s in done_states if s.get("done") and (s["day"], s["key"]) not in (known or {})]
        if not rows or not self.p:
            return
        c = None
        try:
            c = sqlite3.connect(self.p, timeout=3)
            c.execute(MARK_SQL)
            c.executemany("INSERT OR IGNORE INTO morning_mark (day, line, done_at, how) VALUES (?,?,?,?)", rows)
            c.commit()
        except sqlite3.Error:
            if c is not None:
                try:
                    c.rollback()
                except sqlite3.Error:
                    pass
        finally:
            if c is not None:
                c.close()

    # ------------------------------------------------------------------------------------ his strip and his day
    def strip_days(self, n=7):
        out, x = [], self.today
        for _ in range(n):
            out.append(x)
            x -= dt.timedelta(days=1)
        return list(reversed(out))

    def cell(self, key, d, live, mk):
        """'ok' | 'late' | 'miss' | 'na' | 'open' (today, not yet due) | 'due' (today, past due) for the strip."""
        day = d.isoformat()
        if day < self.floor or not self.applies(key, day):
            return "na", None
        m = mk.get((day, key))
        due = BY_KEY[key]["due"]
        if m:
            late = m[0][:10] > day or (m[0][:10] == day and m[0][11:16] > due)
            return ("late" if late else "ok"), m[0]
        if day < self.today.isoformat() and BY_KEY[key]["kind"] in ("veh", "bike", "genset", "repair"):
            s = self.state(key, day, answers(self.con, [day]))       # a real entry no page saw that day still counts
            if s["done"]:
                at = str(s.get("at") or "")
                self.mark([s], mk)
                late = at[:10] > day or (at[:10] == day and at[11:16] > due)
                return ("late" if late else "ok"), at or None
        if day == self.today.isoformat():
            s = live.get(key)
            if s and s["done"]:
                at = str(s.get("at") or self.now.isoformat(sep=" "))
                return ("late" if at[11:16] > due or at[:10] > day else "ok"), at
            return ("due" if self.now.strftime("%H:%M") >= due else "open"), None
        return "miss", None

    def live_today(self):
        """Every line's state for today (both cards), and the marks written -- his views read the same readers."""
        today = self.today.isoformat()
        out = {}
        if not (self.days.card(self.today) and today >= self.floor):
            return out
        ans = answers(self.con, [today])
        for key in STRIP_ORDER:
            if self.applies(key, today):
                out[key] = self.state(key, today, ans)
        self.mark([s for s in out.values() if s["done"]])
        return out

    def day_detail(self, day):
        """One morning in English: each line, its state, what was entered, by whom, when."""
        d = dt.date.fromisoformat(day)
        live = self.live_today() if day == self.today.isoformat() else {}
        mk = marks(self.con, day, day)
        ans = answers(self.con, [day])
        w, span = self.days.window(d), self.days.span(d)
        rows = []
        for key in STRIP_ORDER:
            st, at = self.cell(key, d, live, mk)
            rows.append(dict(key=key, en=BY_KEY[key]["en"], state=st, at=at, what=self._what(key, day, w, span, ans, mk, live)))
        return rows

    def _what(self, key, day, w, span, ans, mk, live):
        a = ans.get((day, key), {})
        nahi = ("nothing (%s %s)" % (name_of(a["nahi"][0]), hm(a["nahi"][1]))) if "nahi" in a else ""
        try:
            if key == "film":
                rows = self.con.execute("SELECT size, remaining, saved_at, saved_by FROM xf_count c WHERE day=? AND void=0 AND "
                                        "id=(SELECT MAX(q.id) FROM xf_count q WHERE q.size=c.size AND q.day=c.day) ORDER BY size DESC",
                                        (day,)).fetchall()
                if rows:
                    return "%s (%s %s)" % (" · ".join("%s %s" % (str(r[0]).replace("x", "×"), r[1]) for r in rows), name_of(rows[0][3]),
                                           hm(max(str(r[2] or "") for r in rows)))
                return ""
            if key == "register":
                y = self.days.prev(dt.date.fromisoformat(day)).isoformat()
                r = self.con.execute("SELECT entered_by, entered_at FROM clinic_register_day WHERE business_date=?", (y,)).fetchone()
                return ("%s entered by %s %s" % (dmw(y), name_of(r[0]), "%s %s" % (dmw(str(r[1])[:10])[4:], hm(r[1])) if _iso(r[1]) else "")) if r else ""
            if key == "docterz":
                y = (dt.date.fromisoformat(day) - dt.timedelta(days=1)).isoformat()
                r = self.con.execute("SELECT kind, MAX(taken_at) FROM docterz_export WHERE business_date=? AND status='current' AND "
                                     "kind IN ('consultation','followup') GROUP BY kind", (y,)).fetchall()
                return " · ".join("%s %s" % (k, hm(t)) for k, t in r)
            if key == "genset" and self.new(day):                # S1463
                o = self._genset_new(day, dict(done=False))
                return o.get("en") or ""
            if key in ("scooty", "bike"):
                rows = self.assets.fills_on(key, day) if self.new(day) else self.assets.fills(key, w, span)
                if key == "scooty" and self.new(day) and day == self.today.isoformat() and not rows:
                    p = self.assets.petrol(key)
                    if p and p["due"]:
                        nahi = ((nahi + " · ") if nahi else "") + "%d km since Rs %s on %s, petrol needed" % (round(p["km"]), num(p["rupees"]), dmw(p["day"]))
                parts = ["%s (%s %s)" % (rs(r["rupees"]), name_of(r["by_whom"]), hm(r["at"])) for r in rows] or ([nahi] if nahi else [])
                if key == "bike":
                    mt = self.assets.meter("bike", day)
                    if self.new(day) and not self.bike_meter:
                        pass                                       # S1463: not asked
                    elif mt is not None:
                        parts.append("meter %s (%s)" % (num(mt["meter"]), name_of(mt["by_whom"])))
                    elif "skip" in a:
                        parts.append("meter skipped")
                return " · ".join(parts)
            if key == "genset":
                rows = self.assets.diesel(w, span)
                if rows:
                    return " · ".join("%s L %s, tank %s%% → %s%% (%s %s)" % (num(r["litres"]), rs(r["rupees"]),
                                                                            "?" if r["tank_before"] is None else r["tank_before"],
                                                                            "?" if r["tank_after"] is None else r["tank_after"],
                                                                            name_of(r["by_whom"]), hm(r["at"])) for r in rows)
                return nahi
            if key == "repair":
                rows = self.assets.repairs(w)
                return (" · ".join("%s (%s)" % (r["title"] or "paper", hm(r["at"])) for r in rows)) or nahi
            if key in live:
                s = live[key]
                return s["words"] if s["done"] else ("%d left" % s["n"] if s.get("n") else "")
        except sqlite3.Error:
            return ""
        return ""


# ============================================================================================ writing a tap
def db_path_of(con):
    try:
        return con.execute("PRAGMA database_list").fetchone()[2] or ""
    except Exception:                                          # noqa: BLE001
        return ""


def answer(con, day, keys, ans, login, now):
    """Write the taps (the caller has checked them against the person's card) through a short connection of its own. Returns
    the rows written; raises sqlite3.Error after a rollback when the database cannot take them."""
    at = now.isoformat(sep=" ")[:19]
    c = sqlite3.connect(db_path_of(con), timeout=5)
    try:
        c.execute(ANSWER_SQL)
        c.execute(ANSWER_IDX)
        n = 0
        for k in keys:
            n += c.execute("INSERT OR IGNORE INTO morning_answer (day, line, answer, by_whom, at) VALUES (?,?,?,?,?)",
                           (day, k, ans, login, at)).rowcount
        c.commit()
        return n
    except sqlite3.Error:
        c.rollback()
        raise
    finally:
        c.close()


# ============================================================================================ the pages
CSS = ("<style>body{font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;margin:0;background:#f4f6f8;color:#1b2430}"
       ".wrap{max-width:560px;margin:0 auto;padding:12px}.hd{background:#0B5F5F;color:#fff;border-radius:12px;padding:12px 14px;margin-bottom:10px}"
       ".hd b{font-size:18px}.hd .s{opacity:.85;font-size:14px;margin-top:2px}.all{display:block;width:100%;padding:12px;border:0;border-radius:10px;"
       "background:#e8f3f3;color:#0B5F5F;font-weight:600;font-size:15px;margin-bottom:10px}.ln{background:#fff;border-radius:10px;padding:10px 12px;"
       "margin-bottom:8px;display:flex;gap:10px;align-items:flex-start;border-left:5px solid #c9d2da}.ln.ok{border-left-color:#2e8b57}"
       ".ln.late{border-left-color:#d64545}.ic{font-size:18px;width:22px;text-align:center}.ok .ic{color:#2e8b57}.late .ic{color:#d64545}"
       ".t{font-weight:600}.w{font-size:13px;color:#56636f;margin-top:3px}.btns{margin-top:6px;display:flex;gap:6px;flex-wrap:wrap}"
       ".btns a,.btns button{font-size:14px;padding:7px 10px;border-radius:8px;border:1px solid #0B5F5F;background:#fff;color:#0B5F5F;"
       "text-decoration:none;cursor:pointer}.btns a.p{background:#0B5F5F;color:#fff}.due{font-size:12px;color:#56636f;margin-left:auto;white-space:nowrap}"
       ".late .due{color:#d64545;font-weight:600}.note{font-size:13px;color:#8a5a00;margin-top:3px}.msg{padding:14px;background:#fff;border-radius:10px}"
       "table{border-collapse:collapse;width:100%;background:#fff;border-radius:10px;overflow:hidden}th,td{padding:7px 6px;border-bottom:1px solid #e3e8ec;"
       "font-size:14px;text-align:center}td:first-child,th:first-child{text-align:left}td a{text-decoration:none;color:inherit;display:block}"
       ".c-ok{color:#2e8b57}.c-late{color:#b7791f;font-weight:600}.c-miss,.c-due{color:#d64545;font-weight:600}.c-na,.c-open{color:#9aa5ae}"
       ".top a{color:#0B5F5F}</style>")
PAGE_HEAD = ("<!doctype html><html><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
             "<title>@@T@@</title>" + CSS + "</head><body><div class=wrap>")


def head(title):
    return PAGE_HEAD.replace("@@T@@", esc(title))
PAGE_FOOT = "</div></body></html>"
ICON = {True: "✓", False: "○"}


def render_card(c, view_as=False):
    """The staff card, server-drawn; the taps and the Scan App's procedure door through a small script."""
    h = [head("Subah ki entry")]
    if view_as:
        h.append("<p class=top style='margin:0 0 8px'><a href='/finance/subah'>‹ Both cards</a> · %s's card (your view, no taps)</p>"
                 % esc(c["name"]))
    h.append("<div class=hd><b>Subah ki entry</b><div class=s>%s · %s</div>" % (esc(c["name"]), esc(c["day_hi"])))
    if c["open"]:
        h.append("<div class=s id=cnt>%d of %d ho gaye</div>" % (c["done"], c["total"]))
    h.append("</div>")
    if not c["open"]:
        h.append("<div class=msg>%s</div>%s" % (esc(c.get("why")), PAGE_FOOT))
        return "".join(h)
    if not c["on"] and not view_as:
        h.append("<div class=msg>Subah ki entry abhi band hai.</div>%s" % PAGE_FOOT)
        return "".join(h)
    open_all = [k for k in c["all_keys"] if any(s["key"] == k and not s["done"] and not s["carried"] for s in c["lines"])]
    if open_all and not view_as:
        h.append("<button class=all data-all='%s' data-day='%s'>%s</button>" % (esc(",".join(open_all)), esc(c["day"]), esc(c["all_words"])))
    for s in c["lines"]:
        cls = "ok" if s["done"] else ("late" if s["late"] else "")
        icon = "✓" if s["done"] else ("!" if s["late"] else "○")
        h.append("<div class='ln %s' data-key='%s' data-day='%s'%s><div class=ic>%s</div><div style='flex:1'><div class=t>%s</div>"
                 % (cls, esc(s["key"]), esc(s["day"]), (" data-fetch='%s'" % esc(s["fetch"])) if s.get("fetch") and not s["done"] else "",
                    icon, esc(s["hi"])))
        if s["done"]:
            h.append("<div class=w>%s</div>" % esc(s["words"]))
        else:
            bits = []
            if s.get("words") and s["kind"] == "bike":
                bits.append(s["words"])
            if s.get("n") and s["key"] in ("xray", "blood"):      # S1150: a count only where it counts things ('1 baaki' on the film line was a flag)
                bits.append("%d baaki" % s["n"])
            if s.get("since") and s["since"] < s["day"]:
                bits.append("%s se" % dmh(s["since"]))
            if s.get("err") and s["err"] != "past":
                bits.append("abhi padh nahi paaye — %s" % s["err"][:80])
            if bits:
                h.append("<div class=w>%s</div>" % esc(" · ".join(bits)))
            if s.get("back"):
                h.append("<div class=note>%s</div>" % esc(s["back"]))
            if not view_as:
                hd = bool(s.get("hd"))                         # S1463
                go = {"Haan, likhiye": "हाँ, लिखिए", "Diesel bhara, likhiye": "डीज़ल भरा, लिखिए"}.get(s["go"], s["go"]) if hd else s["go"]
                b = ["<a class=p href='%s'>%s</a>" % (esc(s["door"]), esc(go))]
                if s["kind"] == "bike":
                    if not s.get("petrol"):
                        b.append("<button data-ans=nahi>%s</button>" % (("नहीं" if hd else "Nahi") if s.get("line_hi") else "Kal petrol nahi"))
                    if not s.get("meter") and not s["carried"]:
                        b.append("<button data-ans=skip>Meter skip</button>")
                elif s["nahi"]:
                    b.append("<button data-ans=nahi>%s</button>" % (("नहीं" if hd else "Nahi") if s.get("line_hi") else "Kal kuch nahi hua"))
                h.append("<div class=btns>%s</div>" % "".join(b))
        h.append("</div><div class=due>%s</div></div>" % ("" if s["done"] else esc("%s tak" % s["due"] if not s["carried"] else dmh(s["day"])[-6:])))
    if not view_as:
        h.append(SCRIPT)
    h.append(PAGE_FOOT)
    return "".join(h)


SCRIPT = """<script>(function(){
function post(u,b){return fetch(u,{method:'POST',headers:{'Content-Type':'application/json'},credentials:'same-origin',body:JSON.stringify(b)}).then(function(r){return r.json();});}
function done(j,el){if(j&&j.ok){location.reload();}else{(el||document.body).insertAdjacentHTML('beforeend','<div class=note>'+((j&&j.message)||'Save nahi hua. Dobara kijiye.')+'</div>');}}
document.addEventListener('click',function(e){var t=e.target;
 if(t.dataset&&t.dataset.all){t.disabled=true;post('/finance/subah/api/answer',{day:t.dataset.day,line:'all',answer:'nahi'}).then(function(j){done(j,t.parentNode);},function(){done(null,t.parentNode);});return;}
 if(t.dataset&&t.dataset.ans){var ln=t.closest('.ln');t.disabled=true;post('/finance/subah/api/answer',{day:ln.dataset.day,line:ln.dataset.key,answer:t.dataset.ans}).then(function(j){done(j,ln);},function(){done(null,ln);});}});
Array.prototype.forEach.call(document.querySelectorAll('.ln[data-fetch]'),function(ln){
 fetch(ln.dataset.fetch,{credentials:'same-origin'}).then(function(r){return r.ok?r.json():null;}).then(function(j){
  if(!j||typeof j.open!=='number'){return;}
  if(j.open===0){post('/finance/subah/api/seen',{day:ln.dataset.day,line:ln.dataset.key,open:0}).then(function(k){if(k&&k.ok){location.reload();}});}
  else{var w=document.createElement('div');w.className='w';w.textContent=j.open+' baaki';ln.querySelector('.t').after(w);}
 }).catch(function(){});});
})();</script>"""

CELL = {"ok": "✓", "late": "late", "miss": "✗", "na": "—", "open": "·", "due": "✗"}


def after_days(day, at):
    """S1361: how many days after its own morning a line was filled (0 = the same day)."""
    try:
        return max(0, (dt.date.fromisoformat(str(at)[:10]) - dt.date.fromisoformat(str(day)[:10])).days)
    except (TypeError, ValueError):
        return 0


def filled_late(con, today, back=7, recent=2):
    """S1361 (the owner, 15-Dec-2026 11:12): who answered mornings of an EARLIER day in the last `recent` days, for his console.
    -> [(name, n, first morning, last morning, filled day, from, to)]"""
    t = dt.date.fromisoformat(str(today)[:10])
    lo, since = (t - dt.timedelta(days=back + 7)).isoformat(), (t - dt.timedelta(days=recent - 1)).isoformat()
    out = {}
    for day, _ln, who, at in con.execute("SELECT day, line, by_whom, at FROM morning_answer WHERE answer='nahi' AND day >= ? AND substr(at,1,10) >= ? "
                                         "AND substr(at,1,10) > day ORDER BY at", (lo, since)):
        out.setdefault((str(at)[:10], who), []).append((str(day), hm(at)))
    return [(name_of(w), len(v), min(x[0] for x in v), max(x[0] for x in v), f, min(x[1] for x in v), max(x[1] for x in v)) for (f, w), v in sorted(out.items(), reverse=True)]


def render_strip(m):
    days = m.strip_days(7)
    live = m.live_today()
    mk = marks(m.con, days[0].isoformat(), days[-1].isoformat())
    h = [head("Morning entries"), "<p class=top style='margin:0 0 8px'><a href='/finance/subah'>‹ The two cards</a></p>",
         "<div class=hd><b>Morning entries — last 7 mornings</b><div class=s>✓ on time · late = done after its time · +3d = filled 3 days later · ✗ missed · — no line that day. "
         "A cell opens the day.</div></div><table><tr><th></th>"]
    for d in days:
        h.append("<th><a href='/finance/subah/day/%s'>%s<br>%02d</a></th>" % (d.isoformat(), DAYS_EN[d.weekday()], d.day))
    h.append("</tr>")
    for key in STRIP_ORDER:
        h.append("<tr><td>%s</td>" % esc(BY_KEY[key]["en"]))
        for d in days:
            st, _at = m.cell(key, d, live, mk)
            _n = after_days(d.isoformat(), _at) if st == "late" else 0    # S1361: filled after its own day
            h.append("<td class=c-%s><a href='/finance/subah/day/%s'>%s</a></td>" % ("miss" if _n else st, d.isoformat(), ("+%dd" % _n) if _n else CELL[st]))
        h.append("</tr>")
    h.append("</table><p class=w>Starts %s. A line is late when it was first seen done after its time (Docterz 09:00 · register, film, "
             "vehicles, genset 09:30 · photos, blood, repairs, procedure kit 11:00).</p>" % esc(dmw(m.floor)))
    h.append(PAGE_FOOT)
    return "".join(h)


def render_day(m, day):
    rows = m.day_detail(day)
    word = {"ok": "on time", "late": "late", "miss": "missed", "na": "—", "open": "not yet due", "due": "open, past its time"}
    ok = sum(1 for r in rows if r["state"] in ("ok", "late"))
    tot = sum(1 for r in rows if r["state"] != "na")
    h = [head("Morning entries"), "<p class=top style='margin:0 0 8px'><a href='/finance/subah/strip'>‹ Last 7 mornings</a></p>",
         "<div class=hd><b>Morning entries %s — %d of %d ✓</b></div><table><tr><th>Line</th><th>State</th><th>What was entered</th></tr>"
         % (esc(dmw(day)), ok, tot)]
    for r in rows:
        h.append("<tr><td>%s</td><td class=c-%s>%s%s</td><td style='text-align:left'>%s</td></tr>"
                 % (esc(r["en"]), "miss" if after_days(day, r["at"]) else r["state"],
                    ("filled late — %s" % esc(dmw(str(r["at"])[:10]))) if after_days(day, r["at"]) else esc(word[r["state"]]),
                    (" " + esc(hm(r["at"]))) if r["at"] else "", esc(r["what"])))
    h.append("</table>" + PAGE_FOOT)
    return "".join(h)


def render_owner_home(m):
    h = [head("Morning entries"), "<div class=hd><b>Morning entries</b><div class=s>%s · staff see it: %s</div></div>"
         % (esc(dmw(m.today.isoformat())), "on" if m.on else "OFF")]
    h.append("<div class=msg><p><a href='/finance/subah/strip'>Last 7 mornings ›</a></p><p><a href='/finance/subah?as=reception'>Reception's card ›</a></p>"
             "<p><a href='/finance/subah?as=shavez'>Shavez's card ›</a></p></div>" + PAGE_FOOT)
    return "".join(h)


# ============================================================================================ mount
def init(app, db_getter, require_fn, current_user_fn):
    """Mount only; touches no database at mount (F-303)."""
    from flask import Response, jsonify, request                    # noqa: PLC0415

    def _db_path():
        try:
            for r in db_getter().execute("PRAGMA database_list").fetchall():
                if r[1] == "main":
                    return r[2] or ""
        except Exception:                                          # noqa: BLE001
            pass
        return ""

    def _who():
        u = current_user_fn() or {}
        login = str(u.get("user") or "").strip().lower()
        if login in LOGIN_CARD:                                  # a staff login is a staff login, whatever else it holds
            return login, False
        owner, _err = require_fn("checker", unit="packs")
        return login, bool(owner)

    def _html(s, code=200):
        r = Response(s, status=code, mimetype="text/html")
        r.headers["Cache-Control"] = "no-store"
        return r

    def _m():
        return Morning(_db_path(), db_getter())

    def _card_for(login, owner):
        if owner:
            as_ = str(request.args.get("as") or "").strip().lower()
            return (as_ if as_ in CARD_ORDER else None), True
        return LOGIN_CARD.get(login), False

    def s1145_page():
        login, owner = _who()
        if not login:
            return _html("Pehle login kijiye.", 401)
        who, view_as = _card_for(login, owner)
        m = _m()
        try:
            if owner and who is None:
                return _html(render_owner_home(m))
            if who is None:
                return _html(head("Subah ki entry") + "<div class=msg>Aapke liye koi subah ki entry nahi hai.</div>" + PAGE_FOOT)
            return _html(render_card(m.card(who), view_as=view_as))
        finally:
            m.close()

    def s1145_card_api():
        login, owner = _who()
        if not login:
            return jsonify(ok=False, error="not_signed_in"), 401
        who, _v = _card_for(login, owner)
        if who is None:
            return jsonify(ok=True, card=None)
        m = _m()
        try:
            c = m.card(who)
        finally:
            m.close()
        keep = ("key", "day", "done", "hi", "due", "late", "carried", "n", "words", "fetch")
        c["lines"] = [{k: s.get(k) for k in keep} for s in c["lines"]]
        r = jsonify(ok=True, card=c, version=VERSION)
        r.headers["Cache-Control"] = "no-store"
        return r

    def _body():
        b = request.get_json(silent=True) if request.is_json else None
        return b if isinstance(b, dict) else None

    def s1145_answer():
        login, owner = _who()
        if not login:
            return jsonify(ok=False, error="not_signed_in", message="Pehle login kijiye."), 401
        who = LOGIN_CARD.get(login)
        if owner or who is None:
            return jsonify(ok=False, error="not_your_card", message="Yeh card aapka nahi hai."), 403
        b = _body()
        if b is None:
            return jsonify(ok=False, error="bad_request", message="Save nahi hua. Dobara kijiye."), 400
        day, line, ans = _iso(b.get("day")), str(b.get("line") or ""), str(b.get("answer") or "")
        m = _m()
        try:
            if not m.on:
                return jsonify(ok=False, error="off", message="Subah ki entry abhi band hai."), 403
            c = m.card(who)
            shown = {(s["key"], s["day"]): s for s in c["lines"]}
            if line == "all" and ans == "nahi":
                keys = [k for k in ALL_NAHI[who] if (k, day) in shown and not shown[(k, day)]["done"]]
                pairs = []
                for k in keys:
                    s = shown[(k, day)]
                    if s["kind"] == "bike":
                        if not s.get("petrol"):
                            pairs.append((k, "nahi"))
                        if not s.get("meter"):
                            pairs.append((k, "skip"))
                    else:
                        pairs.append((k, "nahi"))
                if not pairs:
                    return jsonify(ok=False, error="nothing_open", message="Sab pehle se ho gaya hai."), 400
                n = 0
                try:
                    for k, a in pairs:
                        n += answer(m.con, day, [k], a, login, m.now)
                except sqlite3.Error:
                    return jsonify(ok=False, error="busy", message="Save nahi hua. Thodi der mein dobara kijiye."), 503
                return jsonify(ok=True, written=n)
            s = shown.get((line, day))
            if s is None:
                return jsonify(ok=False, error="not_on_card", message="Yeh line aapke card par nahi hai."), 400
            ok_ans = ("nahi", "skip") if s["kind"] == "bike" else (("nahi",) if s["nahi"] else ())
            if ans not in ok_ans or (ans == "skip" and s.get("carried")):
                return jsonify(ok=False, error="no_tap", message="Is line par yeh tap nahi hota."), 400
            if s["done"]:
                return jsonify(ok=False, error="already_done", message="Yeh line pehle se ho gayi hai."), 400
            try:
                n = answer(m.con, day, [line], ans, login, m.now)
            except sqlite3.Error:
                return jsonify(ok=False, error="busy", message="Save nahi hua. Thodi der mein dobara kijiye."), 503
            return jsonify(ok=True, written=n)
        finally:
            m.close()

    def s1145_seen():
        """The person's browser read the Scan App's procedure door and found nothing open: the line's mark (strip only)."""
        login, owner = _who()
        if owner or LOGIN_CARD.get(login) != "shavez":           # the line is on Shavez's card only
            return jsonify(ok=False, error="not_permitted"), 403
        b = _body() or {}
        day, line = _iso(b.get("day")), str(b.get("line") or "")
        if line != "procroom" or b.get("open") != 0 or day is None:
            return jsonify(ok=False, error="bad_request"), 400
        m = _m()
        try:
            if day != m.today.isoformat() or not m.applies(line, day):
                return jsonify(ok=False, error="bad_day"), 400
            m.mark([dict(day=day, key=line, done=True, how="seen", at=m.now.isoformat(sep=" "))])
            return jsonify(ok=True)
        finally:
            m.close()

    def s1145_strip():
        login, owner = _who()
        if not owner:
            return _html("Owner only.", 403)
        m = _m()
        try:
            return _html(render_strip(m))
        finally:
            m.close()

    def s1145_day(day):
        login, owner = _who()
        if not owner:
            return _html("Owner only.", 403)
        try:
            dt.date.fromisoformat(str(day))
        except ValueError:
            return _html("No such day.", 404)
        m = _m()
        try:
            return _html(render_day(m, day))
        finally:
            m.close()

    app.add_url_rule("/finance/subah", "s1145_page", s1145_page)
    app.add_url_rule("/finance/subah/api/card", "s1145_card_api", s1145_card_api)
    app.add_url_rule("/finance/subah/api/answer", "s1145_answer", s1145_answer, methods=["POST"])
    app.add_url_rule("/finance/subah/api/seen", "s1145_seen", s1145_seen, methods=["POST"])
    def s1150_owner_api():
        """S1150: his Vehicles tile's small line -- today's scooty, bike, genset as the card reads them. Owner only."""
        login, owner = _who()
        if not owner:
            return jsonify(ok=False, error="owner_only"), 403
        m = _m()
        try:
            live = m.live_today()
            hm_ = m.now.strftime("%H:%M")
            lines = {k: dict(done=bool(s["done"]), late=(not s["done"]) and hm_ >= BY_KEY[k]["due"]) for k, s in live.items()}
            r = jsonify(ok=True, open=bool(live), lines=lines, done=sum(1 for s in live.values() if s["done"]), total=len(live))
            r.headers["Cache-Control"] = "no-store"
            return r
        finally:
            m.close()

    app.add_url_rule("/finance/subah/strip", "s1145_strip", s1145_strip)
    app.add_url_rule("/finance/subah/api/owner", "s1150_owner_api", s1150_owner_api)
    app.add_url_rule("/finance/subah/day/<day>", "s1145_day", s1145_day)


if __name__ == "__main__":
    raise SystemExit("morning_entry.py is mounted through aaj_kaam.init (S1145)")
