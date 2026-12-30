#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# =============================================================================
#  order_owner.py  ·  v1.0  ·  kit S1705_OWNER_ORDER_CLEAN  ·  Sanjeevni session 811  ·  29-Dec-2026  (plan v2.1 step 5, file 2; D1735)
#  The owner's mock-up FINAL (his "ok" 12:13 29-Dec): https://claude.ai/artifact/DhD6ViNUeWZ1c22kX187Kd -- build plan S808_KIT_D_PLAN.
#
#  HIS SECTION OF THE PURCHASE ORDERS PAGE: "1 · System medicine order -- dated dd-mm-yyyy", written clean in one file.
#    * The day's list by dealer: a heading and a table per dealer -- Medicine · Marg stock · Lasts · Order (− qty +) · Why · ×.
#      Marg stock = the figure the list was made on (the stock of record: the shelf where counted, else Marg), with "Marg dd-mm", the shelf's
#      count day, a scanned bill not yet in Marg ("Marg entry pending"), an old pack of the same medicine (med_names.family: it sells out by
#      itself, never ordered) and the other strength of the same name beside it (never joined -- kit A's rule).
#    * The day's road in ONE line: no Marg sheet (his OK or Darpan's sends the list to reception) · after the OK (sent so far x of n
#      dealers; take the OK back while nothing is ordered) · a Marg-sheet day (his sheet decides; this list is compared) · on hold (a
#      read-only preview, made on a throw-away copy of the database -- the hold stays, nothing is sent).
#    * Right column: old medicines (Darpan decides) · goes once · names to confirm (one medicine, two packs? his Yes / No) · after the OK.
#    * Folded below the list: "Today's order -- how it came together" (order_sheetcheck's view: came-by, the last match, held items with
#      Release, Close today's system list).
#  Doors (the owner only): GET /finance/porders/api/today (+ /count, /items, /healthz) · POST /finance/porders/api/today/act ·
#  GET /finance/porders/today/sheet · GET + POST /finance/porders/api/today/s1033(/act) · GET /finance/porders/system-preview -> this
#  section (/finance/porders/flow#today). Every edit goes through order_today.act (S997's audited doors, the road's OK and undo) --
#  this file writes nothing of its own. No dialog anywhere: every lasting tap is two taps.
#  Mounted by order_today.init (order_flow's S1005 block calls it); order_today.OWNER_HTML is this file's OWNER_HTML.
#  Fail-soft: a fault here leaves the rest of his page as it was. No phone number, no patient detail is read or printed here.
# =============================================================================
import json
import os
import re
import shutil
import sqlite3
import sys
import tempfile
import threading
import time

KIT = "S1705_OWNER_ORDER_CLEAN"
VERSION = "1.0"
P = "/finance/porders/api/today"
PREVIEW_ROUTE = "/finance/porders/system-preview"
SECTION_URL = "/finance/porders/flow#today"
PREVIEW_SECONDS = 600                                           # a held day's preview is made again after this, or when the list changes


def log(where, e):
    try:
        print("S1705 %s: %r" % (where, e), file=sys.stderr)
    except Exception:                                            # noqa: BLE001
        pass


def _OT():
    import order_today                                           # noqa: PLC0415 -- beside this file
    return order_today


def _MN():
    import med_names                                             # noqa: PLC0415 -- beside this file
    return med_names


def _has(con, t):
    return bool(con.execute("SELECT 1 FROM sqlite_master WHERE type IN ('table','view') AND name=?", (t,)).fetchone())


def _ddmm(iso):
    s = str(iso or "")[:10]
    return "%s-%s" % (s[8:10], s[5:7]) if len(s) == 10 else ""


def _st(units, pack):
    """Marg's way: strips:tablets for a pack of more than one (236 of 10 -> '23:6'), the plain count otherwise; '' when not known."""
    try:
        u = int(round(float(units)))
        pk = int(pack or 1)
    except (TypeError, ValueError):
        return ""
    if pk > 1:
        return ("%d:%d" % (u // pk, u % pk)) if u >= 0 else str(u)
    return str(u)


# ------------------------------------------------------------------ what each line carries beside the engine's own figure
def _record(con):
    """{name_norm: the stock of record's row} (read only; {} when the table is absent)."""
    out = {}
    if not _has(con, "stock_of_record"):
        return out
    nm = _MN().nm
    rf = con.row_factory
    try:
        con.row_factory = sqlite3.Row
        for r in con.execute("SELECT item, pack, marg_units, shelf_units, base_day, waiting_units, waiting_json FROM stock_of_record"):
            if r["item"]:
                out[nm(r["item"])] = dict(r)
    finally:
        con.row_factory = rf
    return out


def _strength_key(name):
    """A name with every word that holds a number put as '#': two names with the same key and different numbers are two strengths
    (POWERGESIC 100 PATCH / 200 PATCH) -- shown side by side, never one medicine."""
    MN = _MN()
    ws = MN.core(name)
    if not any(re.search(r"\d", w) for w in ws) or not any(not re.search(r"\d", w) for w in ws):
        return None
    return tuple("#" if re.search(r"\d", w) else w for w in ws)


def _pairs(rec):
    by = {}
    for k, r in rec.items():
        sk = _strength_key(r["item"])
        if sk:
            by.setdefault(sk, []).append(r)
    return by


def _line_extra(con, l, rec, pairs, fams, on_list, marg_day):
    MN = _MN()
    unit = "strips" if l.get("unit") == "strip" else "pcs"
    item = l.get("item") or ""
    r = rec.get(MN.nm(item)) or {}
    pack = int(r.get("pack") or 1)
    x = dict(fig=l.get("shelf") or "", unit=unit, marg_day=marg_day, counted="", pending=[], old=[], pair=[])
    if r.get("base_day"):
        x["counted"] = _ddmm(r["base_day"])
    try:
        for w in json.loads(r.get("waiting_json") or "[]"):
            u = float(w.get("units") or 0)
            if u > 0:
                x["pending"].append(dict(fig=_st(u, w.get("pack") or pack), vendor=_OT()._or()._short(w.get("vendor") or ""), day=_ddmm(w.get("at"))))
    except (TypeError, ValueError):
        pass
    f = MN.family(con, item, fams)
    members = {MN.nm(m) for m in f.get("members") or []}
    if f.get("retired") and MN.nm(f.get("current") or "") == MN.nm(item):
        for m in f["retired"]:
            mr = rec.get(MN.nm(m)) or {}
            u = (f.get("shelf_by_member") or {}).get(m)
            if u is None:
                u = (f.get("units_by_member") or {}).get(m)
            x["old"].append(dict(item=m, fig=_st(u, (f.get("packs") or {}).get(m) or mr.get("pack") or 1), pack=(f.get("packs") or {}).get(m)))
    sk = _strength_key(item)
    if sk:
        for o in pairs.get(sk, []):
            on = MN.nm(o["item"])
            if on == MN.nm(item) or on in members or on in on_list:
                continue
            u = o["shelf_units"] if o.get("shelf_units") is not None else o.get("marg_units")
            pk = int(o.get("pack") or 1)
            x["pair"].append(dict(item=o["item"], fig=_st(max(0.0, float(u or 0)), pk), unit=("strips" if pk > 1 else "pcs")))
    return x


def _names(con):
    """Kit A's family questions still open (one medicine, two packs?) -- answered through porders' own door (S628)."""
    try:
        MN = _MN()
        out = []
        for q in MN.questions(con):
            try:
                w = json.loads(q.get("why") or "{}")
            except (TypeError, ValueError):
                w = {}
            if q.get("kind") == "marg" and w.get("how") == MN.FAMILY_HOW:
                out.append(dict(id=int(q["id"]), text=MN.question_text(q, True)))
        return out
    except Exception as e:                                       # noqa: BLE001
        log("names", e)
        return []


def _sent(con, day, since_hm):
    """Dealers whose order message (reception's WhatsApp, supplier_msg) was queued since the OK and has gone -- read only."""
    if not _has(con, "supplier_msg") or not since_hm:
        return 0
    r = con.execute("SELECT COUNT(DISTINCT vendor_norm) FROM supplier_msg WHERE kind='order' AND status='sent' AND substr(sent_at,1,10)=? "
                    "AND queued_at>=?", (day, "%sT%s" % (day, since_hm))).fetchone()
    return int(r[0] or 0) if r else 0


def state_of(p):
    """One word for the section's state: off · held · closed · none · ok · final · system · sheet · beside."""
    if not p.get("on"):
        return "off"
    if p.get("preview"):
        return "held"
    if p.get("closed"):
        return "skip" if p.get("skip") else "closed"             # S1754: "no order today" -- the list waits for the next ordering day
    if not p.get("list_exists"):
        return "none"
    road = p.get("road") or {}
    if road.get("mode") == "ok":
        return "ok"
    if p.get("final"):
        return "final"
    if road.get("mode") == "system":
        return "system"
    if p.get("s1084") or p.get("cmp"):
        return "sheet"
    return "beside"


def enrich(con, p):
    """The owner's payload (order_today.payload) + what his section draws beside it. Reads only."""
    try:
        rec = _record(con)
        pairs = _pairs(rec)
        try:
            fams = _MN().families(con)
        except Exception as e:                                   # noqa: BLE001
            log("families", e)
            fams = {}
        sh = p.get("shelf") or {}
        marg_day = sh.get("sales_through") or sh.get("upto") or ""
        nm = _MN().nm
        on_list = {nm(l.get("item")) for b in p.get("suppliers") or [] for l in (b.get("lines") or []) + (b.get("optional") or [])}
        for b in p.get("suppliers") or []:
            for l in (b.get("lines") or []) + (b.get("optional") or []):
                try:
                    l["stock"] = _line_extra(con, l, rec, pairs, fams, on_list, marg_day)
                except Exception as e:                           # noqa: BLE001
                    log("line %s" % l.get("item"), e)
                    l["stock"] = dict(fig=l.get("shelf") or "", unit=("strips" if l.get("unit") == "strip" else "pcs"), marg_day=marg_day,
                                      counted="", pending=[], old=[], pair=[])
        p["names"] = _names(con)
        road = p.get("road") or {}
        p["sent"] = _sent(con, p.get("day") or "", (road.get("ok") or {}).get("at") if road.get("mode") == "ok" else "")
    except Exception as e:                                       # noqa: BLE001
        log("enrich", e)
    p["state"] = state_of(p)
    p["owner_kit"] = KIT
    return p


# ------------------------------------------------------------------ a held day: the system's own list, read only, from a copy
def _main_path(con):
    for r in con.execute("PRAGMA database_list"):
        if r[1] == "main" and r[2]:
            return r[2]
    return None


def copy_on(con):
    """(copy_con, tmpdir): a copy of the live database by SQLite's backup, with sysorder.on 1 (and the pushes 0) in the copy only."""
    src = _main_path(con)
    if not src:
        raise RuntimeError("no database file")
    tmp = tempfile.mkdtemp(prefix="s1705_")
    d = None
    try:
        os.chmod(tmp, 0o700)
        s = sqlite3.connect("file:%s?mode=ro" % src, uri=True, timeout=30)
        d = sqlite3.connect(os.path.join(tmp, "copy.db"))
        try:
            s.backup(d)
        finally:
            s.close()
        d.execute("UPDATE setting SET value='1' WHERE key='sysorder.on'")
        d.execute("UPDATE setting SET value='0' WHERE key='sysorder.push'")
        d.commit()
        return d, tmp
    except Exception:
        if d is not None:
            try:
                d.close()
            except sqlite3.Error:
                pass
        shutil.rmtree(tmp, ignore_errors=True)
        raise


def _drop(d, tmp):
    if d is not None:
        try:
            d.close()
        except sqlite3.Error:
            pass
    if tmp:
        shutil.rmtree(tmp, ignore_errors=True)


def held(con):
    """The system order is held: its switch is 0 (D1240) -- his section shows the list as a read-only preview."""
    try:
        return _OT().setting(con, "sysorder.on") == "0"
    except Exception:                                            # noqa: BLE001
        return False


_PV = dict(key=None, at=0.0, view=None)
_PV_LOCK = threading.Lock()


def _pv_key(con):
    d = _OT()._or()._today().isoformat()
    r = con.execute("SELECT COUNT(*), MAX(prepared_at) FROM order_proposal WHERE day=?", (d,)).fetchone()
    return (d, r[0], r[1])


def preview(con, who):
    """The held day's view: order_today's own reader run on a throw-away copy with the switch on there -- the live database is only read."""
    k = _pv_key(con)
    with _PV_LOCK:
        if _PV["view"] is not None and _PV["key"] == k and time.monotonic() - _PV["at"] < PREVIEW_SECONDS:
            return json.loads(json.dumps(_PV["view"]))
    d, tmp = copy_on(con)
    try:
        d.row_factory = None
        p = _OT().payload(d, "owner", who)
        p["preview"] = True
        p["can_edit"] = False
        p.pop("road", None)
        v = enrich(d, p)
    finally:
        _drop(d, tmp)
    with _PV_LOCK:
        _PV.update(key=k, at=time.monotonic(), view=json.loads(json.dumps(v)))
    return v


def view(con, who):
    """What his section draws, every state: order_today's reader (or, held, its preview) + the section's extras."""
    OT = _OT()
    if not OT.on(con) and held(con):
        return preview(con, who)
    return enrich(con, OT.payload(con, "owner", who))


def sheet(con, who):
    """The printed order sheet; on a held day the copy's, with a line saying it is a preview."""
    OT = _OT()
    if OT.on(con) or not held(con):
        return OT.sheet_html(con, "owner", who)
    d, tmp = copy_on(con)
    try:
        d.row_factory = sqlite3.Row
        h = OT.sheet_html(d, "owner", who)
    finally:
        _drop(d, tmp)
    b = ("<div style='font:14px/1.45 system-ui,sans-serif;background:#fff4d6;border:1px solid #f0c987;color:#4a3500;border-radius:8px;"
         "padding:10px 12px;margin:10px auto;max-width:900px'><b>Preview — the system's own order for today.</b> The system order is on "
         "hold: nothing here has been sent, and Darpan and reception do not see it.</div>")
    i = h.find("<div class='pg'>")
    return (h[:i] + b + h[i:]) if i >= 0 else (b + h)


def items(con, q):
    """The add search (order_today.items) with each hit's stock of record beside it."""
    res = _OT().items(con, q)
    try:
        rec = _record(con)
        nm = _MN().nm
        for h in res.get("hits") or []:
            r = rec.get(nm(h.get("item"))) or {}
            if r:
                u = r["shelf_units"] if r.get("shelf_units") is not None else r.get("marg_units")
                h["stock"] = _st(max(0.0, float(u or 0)), r.get("pack") or 1)
                h["stock_unit"] = "strips" if int(r.get("pack") or 1) > 1 else "pcs"
    except Exception as e:                                       # noqa: BLE001
        log("items", e)
    return res


# ------------------------------------------------------------------ the doors
def init(app, auth):
    """Mount his doors. auth = porders._auth -> (u, con, kind, err); the owner only."""
    from flask import Blueprint, Response, jsonify, redirect, request   # noqa: PLC0415
    bp = Blueprint("order_owner_s1705", __name__)

    def _gate():
        u, con, kind, err = auth()
        if err:
            return None, None, err
        if kind != "owner":
            return None, None, (jsonify(ok=False, error="owner_only"), 403)
        return u, con, None

    def _who(u):
        return str(u.get("user") or u.get("login") or "").lower()

    def _rowed(con, fn, *a):
        rf = con.row_factory
        con.row_factory = sqlite3.Row
        try:
            return fn(con, *a)
        finally:
            con.row_factory = rf

    @bp.route(P)
    def s1705_today():
        u, con, err = _gate()
        if err:
            return err
        try:
            return jsonify(**_rowed(con, view, _who(u)))
        except Exception as e:                                    # noqa: BLE001
            log("view", e)
            try:
                con.rollback()
            except sqlite3.Error:
                pass
            return jsonify(ok=False, error="unavailable"), 503

    @bp.route(P + "/count")
    def s1705_count():
        u, con, err = _gate()
        if err:
            return err
        try:
            return jsonify(**_OT().count(con))
        except Exception as e:                                    # noqa: BLE001
            log("count", e)
            return jsonify(ok=False, show=False), 503

    @bp.route(P + "/items")
    def s1705_items():
        u, con, err = _gate()
        if err:
            return err
        return jsonify(**_rowed(con, items, request.args.get("q") or ""))

    @bp.route(P + "/act", methods=["POST"])
    def s1705_act():
        u, con, err = _gate()
        if err:
            return err
        b = request.get_json(silent=True) or {}
        try:
            res, code = _OT().act(con, "owner", _who(u), b)
        except Exception as e:                                    # noqa: BLE001
            log("act", e)
            try:
                con.rollback()
            except sqlite3.Error:
                pass
            return jsonify(ok=False, error="unavailable", message="Not done just now -- try again in a moment."), 503
        if code != 200:
            return jsonify(**res), code
        try:
            return jsonify(**dict(_rowed(con, view, _who(u)), done=res))
        except Exception as e:                                    # noqa: BLE001
            log("act view", e)
            return jsonify(ok=True, done=res, reload=True)

    @bp.route(P + "/healthz")
    def s1705_healthz():
        return jsonify(ok=True, module="order_owner", kit=KIT, version=VERSION)

    @bp.route("/finance/porders/today/sheet")
    def s1705_sheet():
        u, con, err = _gate()
        if err:
            return err
        try:
            return Response(_rowed(con, sheet, _who(u)), mimetype="text/html", headers={"Cache-Control": "no-store"})
        except Exception as e:                                    # noqa: BLE001
            log("sheet", e)
            return Response("<p>The order sheet is not available just now.</p>", status=503, mimetype="text/html")

    def _sc_view(con):
        import order_sheetcheck                                   # noqa: PLC0415
        return _rowed(con, order_sheetcheck.owner_view)

    @bp.route(P + "/s1033")
    def s1705_sc_view():
        u, con, err = _gate()
        if err:
            return err
        try:
            return jsonify(**_sc_view(con))
        except Exception as e:                                    # noqa: BLE001
            log("s1033 view", e)
            try:
                con.rollback()
            except sqlite3.Error:
                pass
            return jsonify(ok=False, error="unavailable"), 503

    @bp.route(P + "/s1033/act", methods=["POST"])
    def s1705_sc_act():
        u, con, err = _gate()
        if err:
            return err
        b = request.get_json(silent=True) or {}
        import order_sheetcheck                                   # noqa: PLC0415
        try:
            res, code = _rowed(con, order_sheetcheck.act, "owner", _who(u), b)
        except Exception as e:                                    # noqa: BLE001
            log("s1033 act", e)
            try:
                con.rollback()
            except sqlite3.Error:
                pass
            return jsonify(ok=False, error="unavailable", message="Not done just now -- try again in a moment."), 503
        if code != 200:
            return jsonify(**res), code
        try:
            return jsonify(**dict(_sc_view(con), done=res))
        except Exception:                                         # noqa: BLE001
            return jsonify(ok=True, done=res)

    def s1705_preview():
        u, con, kind, err = auth()
        if err:
            return err
        if kind != "owner":
            return Response("<p>For the owner only.</p>", status=403, mimetype="text/html")
        return redirect(SECTION_URL, code=302)

    app.register_blueprint(bp)
    if "s1565_preview" in app.view_functions:                      # the old preview page, if anything still mounted it: this section
        app.view_functions["s1565_preview"] = s1705_preview
    if PREVIEW_ROUTE not in {r.rule for r in app.url_map.iter_rules()}:
        app.add_url_rule(PREVIEW_ROUTE, "s1705_preview", s1705_preview)
    return True


# ------------------------------------------------------------------ his section on the page (order_flow puts it under the top bar)
OWNER_HTML = r'''<div id="today"></div><div id="s1005" style="margin:10px 0 14px;font-size:13.5px;line-height:1.4"><div style="color:#4A5057;padding:8px 0">System medicine order — loading…</div></div>
<style>
#s1005{color:#1F2328}
#s1005 .sh{display:flex;flex-wrap:wrap;align-items:center;gap:10px;border-bottom:2px solid #0F5F5F;padding-bottom:6px}
#s1005 .nb{display:inline-flex;width:24px;height:24px;border-radius:12px;background:#0F5F5F;color:#fff;font-weight:700;font-size:13px;align-items:center;justify-content:center}
#s1005 .st{font-size:18px;font-weight:700}
#s1005 .mu{color:#4A5057;font-size:12px}
#s1005 .rt{margin-left:auto;display:flex;flex-wrap:wrap;align-items:center;gap:8px}
#s1005 .chipst{font-weight:600;border-radius:16px;padding:6px 10px;font-size:12.5px}
#s1005 .c-am{color:#8A4B0A;background:#FCE3C4}#s1005 .c-ok{color:#2E6B3A;background:#E5F2E8}#s1005 .c-bl{color:#1F4F86;background:#E6EEF8}
#s1005 .c-ye{color:#4A3500;background:#FFF4D6;border:1px solid #F0C987}#s1005 .c-gr{color:#4A5057;background:#EEF0F2}
#s1005 .road{display:flex;align-items:flex-start;gap:8px;border-radius:8px;padding:8px 12px;font-size:13.5px;margin-top:10px}
#s1005 .road b{white-space:nowrap}
#s1005 .r-bl{background:#E6EEF8;color:#1F4F86}#s1005 .r-ok{background:#E5F2E8;color:#2E6B3A}#s1005 .r-ye{background:#FFF4D6;border:1px solid #F0C987;color:#4A3500}#s1005 .r-gr{background:#EEF0F2;color:#4A5057}
#s1005 .chips{display:flex;flex-wrap:wrap;align-items:center;gap:8px;font-size:12.5px;margin:10px 0}
#s1005 .chip{border-radius:14px;padding:4px 10px}
#s1005 .cw{background:#fff;border:1px solid #D7DBDF}#s1005 .cb{background:#E6EEF8;color:#1F4F86}#s1005 .cg{background:#F1F4F8;color:#1F4F86}
#s1005 .co{background:#FBF1E4;color:#6E4318;font-weight:600;text-decoration:none}
#s1005 .lg{margin-left:auto;color:#4A5057}
#s1005 .bp{display:inline-flex;align-items:center;gap:6px;min-height:40px;padding:0 16px;border:0;border-radius:20px;background:#0F5F5F;color:#fff;font:inherit;font-weight:700;cursor:pointer}
#s1005 .bp.arm{background:#B06A12}#s1005 .bp[disabled]{opacity:.55;cursor:default}
#s1005 .bw{display:inline-flex;align-items:center;gap:6px;min-height:38px;padding:0 14px;border:1px solid #C9CDD1;border-radius:19px;background:#fff;color:#1F2328;font:inherit;font-weight:600;font-size:13px;text-decoration:none;cursor:pointer}
#s1005 .bw.arm{background:#F6E2C1;border-color:#B06A12}
#s1005 .flt{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin:0 0 10px}
#s1005 .fc{min-height:32px;padding:0 12px;border:1px solid #C9CDD1;border-radius:16px;background:#fff;font:inherit;font-size:12.5px;cursor:pointer;color:#1F2328}
#s1005 .fc.on{background:#0F5F5F;border-color:#0F5F5F;color:#fff}
#s1005 .fq{margin-left:auto;min-height:32px;padding:0 10px;border:1px solid #C9CDD1;border-radius:8px;font:inherit;font-size:12.5px;width:230px;max-width:100%;box-sizing:border-box}
#s1005 .grid{display:grid;grid-template-columns:minmax(0,3fr) minmax(0,1fr);gap:12px;align-items:start}
@media(max-width:900px){#s1005 .grid{grid-template-columns:minmax(0,1fr)}#s1005 .fq{margin-left:0;width:100%}#s1005 .lg{margin-left:0}}
#s1005 .left{display:flex;flex-direction:column;gap:8px;min-width:0}
#s1005 .dl{background:#fff;border:1px solid #D7DBDF;border-radius:10px;overflow:hidden}
#s1005 .dh{padding:7px 10px;background:#EEF4F4;font-weight:700;font-size:13.5px;display:flex;flex-wrap:wrap;align-items:center;gap:6px}
#s1005 .dh .mu{font-weight:400}
#s1005 .tw{overflow-x:auto}
#s1005 table{width:100%;border-collapse:collapse;background:#fff}
#s1005 .t{min-width:720px;table-layout:fixed}
#s1005,#s1005 .grid>*,#s1005 .left,#s1005 .left>*,#s1005 .dl,#s1005 .side,#s1005 .side>*,#s1005 details.fd{min-width:0;max-width:100%}
#s1005 .st{overflow-wrap:anywhere}
#s1005 th{font-weight:600;text-align:left;font-size:11.5px;color:#4A5057;padding:7px 10px;border-bottom:1px solid #D7DBDF;text-transform:uppercase;letter-spacing:.03em}
#s1005 td{padding:8px 10px;border-bottom:1px solid #EEF0F2;vertical-align:top;font-size:13.5px}
#s1005 tbody tr:last-child td{border-bottom:0}
#s1005 .sb{width:32px;height:32px;border:1px solid #C9CDD1;border-radius:8px;background:#fff;font:inherit;font-size:16px;padding:0;cursor:pointer}
#s1005 .xb{width:30px;height:30px;border:0;border-radius:7px;background:transparent;color:#9A2A1E;font-size:16px;padding:0;cursor:pointer}
#s1005 .xb:hover{background:#FBEAE8}#s1005 .xb.arm{background:#F6C7C1;width:auto;padding:0 8px;font-size:12px;font-weight:700}
#s1005 .tag{display:inline-block;font-size:11px;font-weight:700;border-radius:5px;padding:1px 6px;margin-left:4px;white-space:nowrap}
#s1005 .t-old{color:#6E4318;background:#FBF1E4}#s1005 .t-qty{color:#1F4F86;background:#E6EEF8}#s1005 .t-added{color:#2E6B3A;background:#E5F2E8}
#s1005 .t-opt{color:#1F4F86;background:#E6EEF8}#s1005 .t-stale{color:#8A4B0A;background:#FCE3C4}#s1005 .t-int{color:#1F4F86;background:#E6EEF8}
#s1005 .t-fam{color:#6E4318;background:#FBF1E4}#s1005 .t-str{color:#1F4F86;background:#F1F4F8}
#s1005 tr.opt,#s1005 tr.pair{background:#F7F9FC;color:#4A5057}#s1005 tr.fam{background:#FBF8EE}
#s1005 .red{color:#9A2A1E}#s1005 .amb{color:#8A4B0A}
#s1005 .side{display:flex;flex-direction:column;gap:10px}
#s1005 .box{background:#fff;border:1px solid #D7DBDF;border-radius:10px;padding:10px 12px;display:flex;flex-direction:column;gap:6px;font-size:13px}
#s1005 .box.am{border:2px solid #D98A2B}
#s1005 .add{display:inline-flex;align-items:center;gap:5px;min-height:34px;padding:0 12px;border:1px dashed #0F5F5F;border-radius:17px;background:#fff;color:#0F5F5F;font:inherit;font-size:13px;font-weight:600;cursor:pointer}
#s1005 .hit{padding:6px 8px;border-bottom:1px solid #EEF0F2;cursor:pointer}#s1005 .hit:hover{background:#EEF4F4}
#s1005 .msg{color:#9A2A1E;font-size:12.5px;font-weight:600;margin-top:6px}
#s1005 details.fd{background:#fff;border:1px solid #D7DBDF;border-radius:10px;overflow:hidden}
#s1005 details.fd>summary{padding:9px 12px;display:flex;flex-wrap:wrap;align-items:center;gap:8px;background:#EEF4F4;cursor:pointer;list-style:none}
#s1005 details.fd>summary::-webkit-details-marker{display:none}
#s1005 .fdb{padding:10px 12px;display:flex;flex-direction:column;gap:8px;font-size:13px}
#s1005 .tile{background:#F6F5F1;border-radius:8px;padding:6px 10px}
#s1005 .tiles{display:flex;flex-wrap:wrap;gap:8px}
#s1005 .bar{height:10px;background:#EEF0F2;border-radius:5px;overflow:hidden}#s1005 .bar i{display:block;height:100%;background:#5DA9E9}
#s1005 .ro .sb,#s1005 .ro .xb{display:none}
</style>
<script>
(function(){
var U="/finance/porders/api/today", J=null, S=null, ARM=null, ADD=null, QT=null, MSG="", F="all", FQ="", OPENL=false;
var root=document.getElementById("s1005");
function E(s){return String(s==null?"":s).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;").replace(/'/g,"&#39;");}
function A(o){return E(JSON.stringify(o));}
function get(u){return fetch(u+(u.indexOf("?")<0?"?":"&")+"_="+Date.now(),{credentials:"same-origin",cache:"no-store"}).then(function(r){return r.json().then(function(j){return [r,j];});});}
function load(){get(U).then(function(x){if(x[0].status===403){J=null;root.innerHTML="";return;} if(!x[0].ok||!x[1].ok)throw 0; J=x[1]; R(); loadS();})
 .catch(function(){J=null; root.innerHTML='<div class="mu" style="padding:8px 0">System medicine order — not readable just now.</div>';});}
function loadS(){get(U+"/s1033").then(function(x){S=(x[0].ok&&x[1].ok)?x[1]:null; var t=document.getElementById("s1705how"); if(t)t.outerHTML=how();}).catch(function(){S=null;});}
function post(u,b,after){MSG=""; return fetch(u,{method:"POST",credentials:"same-origin",headers:{"Content-Type":"application/json"},body:JSON.stringify(b)})
 .then(function(r){return r.json().then(function(j){return [r,j];});})
 .then(function(x){if(x[0].ok&&x[1].ok){after(x[1]);}else{MSG=(x[1]&&x[1].message)||"Not done";} R(); if(!x[0].ok)load();})
 .catch(function(){MSG="Not done just now"; load();});}
function act(b){post(U+"/act",b,function(j){if(j.reload){load();}else{J=j;} loadS();});}
function scAct(b){post(U+"/s1033/act",b,function(j){S=j; if(b.do==="close"||b.do==="reopen"||b.do==="release")load();});}
/* two taps for every lasting tap: the first arms the button for 4 seconds, the second does it -- no dialog */
window.s1005two=function(b,body,sc){
 if(b.dataset.busy)return;
 if(ARM!==b){if(ARM&&ARM.isConnected){ARM.innerHTML=ARM.dataset.t;ARM.classList.remove("arm");}
  b.dataset.t=b.dataset.t||b.innerHTML; b.innerHTML=b.dataset.lab||"Tap again"; b.classList.add("arm"); ARM=b;
  setTimeout(function(){if(ARM===b){b.innerHTML=b.dataset.t;b.classList.remove("arm");ARM=null;}},4000); return;}
 ARM=null; b.dataset.busy="1"; var o=JSON.parse(body); if(sc)scAct(o); else act(o);};
window.s1005do=function(body){act(JSON.parse(body));};
window.s1705sc=function(body){scAct(JSON.parse(body));};
window.s1705name=function(id,yes,b){if(b.dataset.busy)return; b.dataset.busy="1";
 fetch("/finance/porders/api/s454/name_answer",{method:"POST",credentials:"same-origin",headers:{"Content-Type":"application/json"},body:JSON.stringify({id:id,yes:yes})})
 .then(function(r){return r.json();}).then(function(){load();}).catch(function(){MSG="Not done just now"; R();});};
window.s1005add=function(){ADD=ADD===null?"":null; R(); if(ADD!==null){var i=document.getElementById("s1005q"); if(i)i.focus();}};
window.s1005type=function(v){ADD=v; clearTimeout(QT); QT=setTimeout(find,250);};
window.s1005f=function(f){F=f; R();};
window.s1005find=function(v){FQ=v; var t=document.getElementById("s1705list"); if(t&&J)t.innerHTML=dealers(J);};
window.s1705open=function(d){OPENL=d.open;};
function find(){var q=(ADD||"").trim(), h=document.getElementById("s1005hits"); if(!h)return; if(q.length<3){h.innerHTML="";return;}
 get(U+"/items?q="+encodeURIComponent(q)).then(function(x){var j=x[1]; if(!j.ok)throw 0;
  h.innerHTML=j.hits.length?j.hits.map(function(x){return '<div class="hit" onclick=\'s1005do('+A(JSON.stringify({do:"add",item:x.item,supplier_norm:x.supplier_norm}))+')\'><b>'+E(x.item)+'</b> <span class="mu">'+E(x.packing)+(x.stock!=null?' · Marg stock '+E(x.stock)+' '+E(x.stock_unit):'')+' · '+(x.supplier?E(x.supplier)+' · order '+x.qty:'dealer not known')+'</span></div>';}).join(""):'<div class="mu">No medicine of that name</div>';})
 .catch(function(){h.innerHTML='<div class="mu">The search is not available just now</div>';});}
function tg(c,t){return '<span class="tag '+c+'">'+E(t)+'</span>';}
function isChg(l){return (l.tags||[]).some(function(t){return t.t==="qty"||t.t==="added";});}
function isOld(l){return (l.tags||[]).some(function(t){return t.t==="old";});}
function isLow(l){return l.days_left!=null&&l.days_left<=3;}
function match(b,l,opt){var q=(FQ||"").trim().toLowerCase();
 if(q&&String(l.item||"").toLowerCase().indexOf(q)<0&&String(b.vendor||"").toLowerCase().indexOf(q)<0&&String(b.display||"").toLowerCase().indexOf(q)<0)return false;
 if(F==="changed")return !opt&&!l.ro&&isChg(l);
 if(F==="low")return !opt&&!l.ro&&isLow(l);
 if(F==="old")return !opt&&!l.ro&&isOld(l);
 if(F==="opt")return opt||!!l.optional;
 return true;}
function lasts(l){if(l.days_left==null)return "";return l.days_left===0?'<b class="red">out</b>':(l.days_left<=3?'<b class="amb">~'+l.days_left+' d</b>':'~'+l.days_left+' d');}
function stock(l){var s=l.stock||{fig:l.shelf,unit:l.unit==="strip"?"strips":"pcs",pending:[],old:[]};
 var zero=(String(s.fig).replace(/[:0]/g,"")==="");
 var h='<b'+(zero?' class="red"':'')+'>'+E(s.fig===""?"—":s.fig)+(s.fig!==""&&s.unit==="strips"?' strips':(s.fig!==""&&!zero?' pcs':''))+'</b>';
 var sub=[]; if(s.marg_day)sub.push("Marg "+E(s.marg_day)); if(s.counted)sub.push("shelf counted "+E(s.counted));
 (s.pending||[]).forEach(function(p){sub.push('<b class="amb">+ '+E(p.fig)+' '+E(s.unit)+(p.vendor?' on '+E(p.vendor)+'\'s bill':'')+(p.day?' of '+E(p.day):'')+', Marg entry pending</b>');});
 (s.old||[]).forEach(function(o){sub.push('<b>incl. old pack '+E(o.item)+' '+E(o.fig)+'</b>'+(o.pack?' (pack of '+E(o.pack)+')':'')+' — sells out by itself, never ordered');});
 return h+(sub.length?'<div class="mu">'+sub.join(" · ")+'</div>':'');}
function tags(l){var h=(l.tags||[]).map(function(t){return tg("t-"+t.t,t.text);}).join("");
 if(l.kind==="interim")h+=tg("t-int","in-between");
 var s=l.stock||{}; if(s.old&&s.old.length)h+=tg("t-fam","pack family"); if(s.pair&&s.pair.length)h+=tg("t-str","strength — the other is not joined");
 return h;}
function lineRow(b,l,can){can=can&&!l.ro; var k={supplier_norm:b.supplier_norm,item:l.item,kind:l.kind};
 var nm=l.optional?'<label style="display:inline-flex;align-items:center;gap:6px"><input type="checkbox" checked '+(can?'':'disabled ')+'style="width:16px;height:16px" onchange=\'s1005do('+A(JSON.stringify({do:"tick",on:false,supplier_norm:b.supplier_norm,item:l.item}))+')\'><b>'+E(l.item)+'</b></label>':'<b>'+E(l.item)+'</b>';
 var q=can?'<button type="button" class="sb" aria-label="Less" onclick=\'s1005do('+A(JSON.stringify(Object.assign({do:"qty",dir:-1},k)))+')\'>−</button> <b style="display:inline-block;min-width:28px;text-align:center">'+l.qty+'</b> <button type="button" class="sb" aria-label="More" onclick=\'s1005do('+A(JSON.stringify(Object.assign({do:"qty",dir:1},k)))+')\'>+</button>':'<b>'+l.qty+'</b>';
 var x=can?'<button type="button" class="xb" aria-label="Remove" data-lab="Remove?" onclick=\'s1005two(this,'+A(JSON.stringify(Object.assign({do:"remove"},k)))+')\'>×</button>':'';
 var s=l.stock||{}, fam=s.old&&s.old.length;
 var h='<tr'+(l.optional?' class="opt"':(fam?' class="fam"':''))+(l.ro?' style="opacity:.55"':'')+'><td>'+nm+' <span class="mu">'+E(l.packing)+'</span>'+tags(l)+'</td><td>'+stock(l)+'</td><td>'+lasts(l)+'</td><td style="white-space:nowrap">'+q+' <span class="mu">'+E(s.unit||"")+'</span></td><td class="mu">'+E(l.why||"")+'</td><td>'+x+'</td></tr>';
 (s.pair||[]).forEach(function(p){h+='<tr class="pair"><td style="padding-left:28px"><b>'+E(p.item)+'</b>'+tg("t-str","the other strength, not joined")+'</td><td><b>'+E(p.fig)+(p.unit==="strips"?' strips':' pcs')+'</b>'+(s.marg_day?'<div class="mu">Marg '+E(s.marg_day)+'</div>':'')+'</td><td></td><td class="mu">not on today\'s list — its own figures</td><td class="mu">two strengths are never one medicine</td><td></td></tr>';});
 return h;}
function optRow(b,l,can){can=can&&!b.held; var s=l.stock||{};
 return '<tr class="opt"><td><label style="display:inline-flex;align-items:center;gap:6px"><input type="checkbox" '+(can?'':'disabled ')+'style="width:16px;height:16px" onchange=\'s1005do('+A(JSON.stringify({do:"tick",on:true,supplier_norm:b.supplier_norm,item:l.item}))+')\'><b>'+E(l.item)+'</b></label> <span class="mu">'+E(l.packing)+'</span>'+tg("t-opt","optional · not ticked")+'</td><td>'+stock(l)+'</td><td>'+lasts(l)+'</td><td><span class="mu">'+l.qty+' '+E(s.unit||"")+' if ticked</span></td><td class="mu">'+E(l.why||"")+'</td><td></td></tr>';}
function changed(c){if(!c)return "";var p=[];if(c.darpan)p.push("Darpan changed "+c.darpan);if(c.owner)p.push("you "+c.owner);return p.join(" · ");}
function dealer(b,can){var rows="";
 b.lines.forEach(function(l){if(match(b,l,false))rows+=lineRow(b,l,can);});
 b.optional.forEach(function(l){if(match(b,l,true))rows+=optRow(b,l,can);});
 if(!rows)return "";
 var sub=b.n+" medicine"+(b.n===1?"":"s")+(b.n_ticked?" · "+b.n_ticked+" optional ticked":"")+(b.n_opt?" · "+b.n_opt+" optional":"")+(b.kinds.indexOf("interim")>=0?" · in-between order":"")+(changed(b.changed)?" · "+changed(b.changed):"");
 return '<div class="dl"><div class="dh">'+E(b.vendor)+' <span class="mu">· '+E(sub)+'</span>'+
  (b.held?tg("t-stale","held — not counted"+(b.reason?" · "+b.reason:"")):"")+
  (b.stale?tg("t-stale","not on the newest list ("+(J.relist_at||"")+")")+(can?' <button type="button" class="bw" style="min-height:28px;font-size:12px" data-lab="Tap again to drop" onclick=\'s1005two(this,'+A(JSON.stringify({do:"drop",supplier_norm:b.supplier_norm}))+')\'>Drop its old lines today</button>':''):'')+
  '</div><div class="tw"><table class="t"><thead><tr><th scope="col" style="width:30%">Medicine</th><th scope="col" style="width:24%">Marg stock</th><th scope="col" style="width:8%">Lasts</th><th scope="col" style="width:14%">Order</th><th scope="col" style="width:20%">Why</th><th scope="col" style="width:4%"></th></tr></thead><tbody>'+rows+'</tbody></table></div></div>';}
function dealers(j){var can=j.can_edit, h="";
 j.suppliers.forEach(function(b){h+=dealer(b,can);});
 return h||'<div class="mu" style="padding:10px 0">No line matches.</div>';}
function counts(j){var c={changed:0,low:0,old:0,rows:0,opt:0};
 j.suppliers.forEach(function(b){c.rows+=b.lines.length+b.optional.length; c.opt+=b.optional.length; b.lines.forEach(function(l){if(l.optional)c.opt++; if(l.ro)return; if(isChg(l))c.changed++; if(isLow(l))c.low++; if(isOld(l))c.old++;});});
 return c;}
function fchip(f,lab,n){return '<button type="button" class="fc'+(F===f?' on':'')+'" onclick="s1005f(\''+f+'\')">'+lab+' <b>'+n+'</b></button>';}
function legend(j){var s=j.shelf||{}; if(!s)return "";
 var t="Marg stock = Marg's closing to "+(s.sales_through||s.upto||"?");
 if(s.bills&&s.bills.length)t+=" + "+s.bills.length+" scanned bill"+(s.bills.length===1?"":"s")+" not yet in Marg ("+s.bills.map(function(b){return b.vendor+" "+b.date;}).join(" · ")+")";
 return t+" + the shelf where counted";}
function road(j){var r=j.road||{}, st=j.state, t="", c="r-bl";
 if(st==="held"){c="r-ye"; t="reception orders from Darpan's Marg sheet, as now. This list is the system's own order for today, for your eyes — nothing here has been sent, and Darpan and reception do not see it. The list below is read-only (no − / +, no OK) until the switch.";}
 else if(st==="system"){t="no Marg sheet from Darpan today — his OK or yours sends this list to reception; until then nothing goes to any dealer."+(r.pending>0?" First "+r.pending+" decision"+(r.pending===1?"":"s")+" on Darpan's tab.":"");}
 else if(st==="ok"){var o=r.ok||{}; c="r-ok"; t="OK given "+(o.at||"")+" by "+(o.by_label||"")+" — the list is with reception; her “WhatsApp sab ko bhejo” sends every dealer's message. Sent so far: "+(j.sent||0)+" of "+(o.n_suppliers||j.n_suppliers||0)+" dealers."+(r.sheet_after?" A Marg sheet came at "+r.sheet_after+", after the OK — it is not ordered; to order from it instead, take the OK back while nothing is ordered.":"");}
 else if(st==="sheet"){t=j.s1084?"Darpan's Marg sheet came "+(j.s1084.sheet_at||"")+" — not OK yet. The cross-check is on his tab; reception orders from his sheet once it is OK'd. This list runs beside it and is compared.":"Darpan's Marg sheet came today — the cross-check is on his tab; reception orders from his sheet. This list runs beside it and is compared; no OK is needed here.";}
 else if(st==="final"){var f=j.final||{}; c="r-ok"; t="Made final "+(f.hm||"")+" by "+(f.by_label||"")+(f.source==="system"?"":" — reception orders from Darpan's Marg sheet; this list was compared.");}
 else if(st==="skip"){var k=j.skip||{}; c="r-gr"; t="no order today — said by "+(k.by||"")+" at "+(k.at||"")+". The "+(k.n||0)+" medicine"+(k.n===1?"":"s")+" on the list wait for the next ordering day; nobody is reminded.";}
 else if(st==="closed"){c="r-gr"; t="today's system list is closed ("+(j.closed&&j.closed.by==="auto"?"Darpan's Marg sheet made final":"by you")+" "+(j.closed?j.closed.at:"")+") — the record is kept.";}
 else if(st==="none"){c="r-gr"; t="no system list today"+(j.made_at?"":" yet")+".";}
 else {t="Darpan's Marg sheet decides what reception orders; this list runs beside it and is compared. Darpan or you can change it.";}
 return '<div class="road '+c+'"><b>Today\'s road:</b><span>'+E(t)+'</span></div>';}
function okBtn(j){var r=j.road||{};
 if(j.state==="sheet"&&j.s1084)return '<button type="button" class="bp" data-lab="Tap again to send to reception" onclick=\'s1005two(this,'+A(JSON.stringify({do:"final"}))+')\'>✓ OK — Darpan\'s order ('+E(j.s1084.sheet_at)+') to reception</button>';
 if(!j.can_edit)return "";
 var no=j.state==="system"&&j.one?'<button type="button" class="bw" data-lab="Tap again — no order today" onclick=\'s1005two(this,'+A(JSON.stringify({do:"skip"}))+')\'>No order today</button>':"";
 if(j.state==="system"){if(r.pending)return no+ '<button type="button" class="bp" disabled>✓ OK — '+(r.pending>0?r.pending+' decision'+(r.pending===1?'':'s')+' first':'decisions not readable')+'</button>';
  return no+'<button type="button" class="bp" data-lab="Tap again to send to reception" onclick=\'s1005two(this,'+A(JSON.stringify({do:"final"}))+')\'>✓ OK — send to reception</button>';}
 if(j.state==="beside"||j.state==="sheet")return '<button type="button" class="bp" data-lab="Tap again to make final" onclick=\'s1005two(this,'+A(JSON.stringify({do:"final"}))+')\'>✓ Make final</button>';
 return "";}
function chip(j){var st=j.state;
 if(st==="held")return '<span class="chipst c-ye">Preview only — the system order is on hold</span>';
 if(st==="system")return '<span class="chipst c-am">Not OK yet — nothing has gone to any dealer</span>';
 if(st==="sheet")return '<span class="chipst c-bl">'+(j.s1084?'Darpan\'s Marg sheet '+E(j.s1084.sheet_at)+' — not OK yet':'Darpan\'s Marg sheet decides today')+'</span>';
 if(st==="beside")return '<span class="chipst c-am">Not final — Darpan or you</span>';
 return "";}
function cmpFold(c){if(!c)return "";var L=function(a,f){return a.map(function(r){return '<div>'+E(r.item)+' <span class="mu">'+E(r.supplier||"")+' · '+E(f(r))+'</span></div>';}).join("")||'<div class="mu">none</div>';};
 return '<details class="fd"><summary><b>Side by side with Darpan\'s Marg sheet</b><span class="mu">both '+c.both.length+' · only his sheet '+c.only_sheet.length+' · only the system '+c.only_system.length+(c.at?' · compared '+E(c.at):'')+'</span><span class="mu" style="margin-left:auto">▸ open</span></summary><div class="fdb" style="display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr))">'+
 '<div><b>Both</b>'+L(c.both,function(r){return "sheet "+r.sheet+" · system "+r.system;})+'</div><div><b>Only his sheet</b>'+L(c.only_sheet,function(r){return r.sheet;})+'</div><div><b>Only the system</b>'+L(c.only_system,function(r){return r.system;})+'</div></div></details>';}
function how(){var s=S; if(!s||!s.on)return '<div id="s1705how"></div>';
 var c=s.counts||{}, m=s.match||[], hd=s.held||[], sum=[];
 if(s.rows&&s.rows.length)sum.push((c.ordered||0)+" ordered");
 if(hd.length)sum.push("held items "+hd.length+" (Out of stock)");
 if(m.length)sum.push("last Marg-sheet match "+E(m[0].ddmm)+": "+m[0].x+" of "+m[0].y+(m[0].pct!=null?" · "+m[0].pct+"%":""));
 var h='<details class="fd" id="s1705how"><summary><b>Today\'s order — how it came together</b><span class="mu">'+sum.join(" · ")+'</span><span class="mu" style="margin-left:auto">▸ open</span></summary><div class="fdb">';
 if(s.note)h+='<div class="mu">'+E(s.note)+'</div>';
 if(s.rows&&s.rows.length){h+='<div class="tiles"><span class="tile"><b>'+(c.ordered||0)+'</b> ordered today</span><span class="tile"><b>'+(c.both||0)+'</b> in both lists</span><span class="tile"><b>'+(c.darpan_only||0)+'</b> Darpan only</span><span class="tile"><b>'+(c.ticked||0)+'</b> system, ticked</span><span class="tile"><b>'+(c.left||0)+'</b> system, left out</span></div>';
  h+='<div class="tw"><table class="t"><thead><tr><th>Medicine</th><th>Dealer</th><th>Qty</th><th>Came by</th><th>Status</th></tr></thead><tbody>'+s.rows.map(function(r){var tick=r.xid?'<input type="checkbox" '+(r.ticked?'checked ':'')+(r.status.indexOf("Sent")===0||r.status.indexOf("WhatsApp")===0?'disabled ':'')+'style="margin-right:6px" onchange=\'s1705sc('+A(JSON.stringify({do:"tick",id:r.xid,on:!r.ticked}))+')\'>':'';
   return '<tr><td>'+tick+E(r.item)+'</td><td>'+E(r.vendor)+'</td><td>'+E(r.qty)+'</td><td>'+r.came.map(function(x){return tg("t-opt",x[1]);}).join("")+'</td><td>'+E(r.status)+'</td></tr>';}).join("")+'</tbody></table></div>';}
 if(m.length){var t=m[0]; h+='<div><b>How far the system\'s list matches Darpan\'s order — '+E(t.ddmm)+': '+t.x+' of '+t.y+(t.pct!=null?' · '+t.pct+'%':'')+'</b>'+(t.edge?' <span class="mu">(month edge — not scored)</span>':'')+'</div><div class="bar"><i style="width:'+(t.pct||0)+'%"></i></div>';
  h+='<div class="mu">'+m.map(function(d){return E(d.ddmm)+' · '+d.x+'/'+d.y+(d.pct!=null?' · '+d.pct+'%':'')+(d.edge?' · edge':'');}).join(" &nbsp; ")+'</div>';
  var sc=s.score||{}; if(sc.y)h+='<div class="mu">Scored over '+sc.days+' sheet days (month edges and braces left out): '+sc.x+' of '+sc.y+' · '+Math.round(100*sc.x/sc.y)+'%.</div>';}
 if(hd.length){h+='<div><b>Held items (Out of stock) — yours only</b></div><div class="tw"><table class="t"><thead><tr><th>Medicine</th><th>Held since</th><th>Darpan ordered it since</th><th></th></tr></thead><tbody>'+
  hd.map(function(x){return '<tr><td><b>'+E(x.item)+'</b>'+(x.vendor?' <span class="mu">'+E(x.vendor)+'</span>':'')+'</td><td>'+E(x.since)+(x.status==="stop"?' <span class="mu">(you stopped it)</span>':'')+'</td><td>'+(x.n_since?x.n_since+' time'+(x.n_since===1?'':'s'):'—')+'</td><td><button type="button" class="bw" style="min-height:30px" data-lab="Tap again to release" onclick=\'s1005two(this,'+A(JSON.stringify({do:"release",id:x.id}))+',1)\'>Release</button>'+(x.opens?' <span class="mu">opens by itself '+E(x.opens)+'</span>':'')+'</td></tr>';}).join("")+'</tbody></table></div>';}
 if(s.closed)h+='<div class="mu">Today\'s system list is closed ('+(s.closed.by==="auto"?'Darpan\'s Marg sheet made final':'by you')+' '+E(s.closed.at)+') — the record is kept.</div>'+(s.can_reopen?'<div><button type="button" class="bw" data-lab="Tap again to open it" onclick=\'s1005two(this,'+A(JSON.stringify({do:"reopen"}))+',1)\'>Open it again</button></div>':'');
 else if(s.can_close)h+='<div><button type="button" class="bw" data-lab="Tap again to close today\'s list" onclick=\'s1005two(this,'+A(JSON.stringify({do:"close"}))+',1)\'>✕ Close today\'s system list</button> <span class="mu">for a day nobody uses it — it leaves every screen at once; the record is kept</span></div>';
 return h+'</div></details>';}
/* S1754: the medicines that are a person's call -- never ordered by themselves; Darpan's OK waits for the answers, his does not */
function askBox(j){var a=j.asks||[], can=j.can_edit&&j.state==="system", open=a.filter(function(x){return !x.answer;}).length; if(!a.length)return "";
 var bt=function(o,c,t){return '<button type="button" class="'+c+'" style="min-height:30px;font-size:12.5px" onclick=\'s1005do('+A(JSON.stringify(o))+')\'>'+t+'</button>';};
 return '<div class="box'+(open?' am':'')+'"><div style="font-weight:700">Ask first ('+open+(open===a.length?'':' of '+a.length)+')</div>'+a.map(function(x){var b={do:"ask",item:x.item};
  var q=can&&x.answer!=="no"?bt(Object.assign({act:"qty",dir:-1},b),"sb","−")+' <b>'+x.qty+'</b> '+bt(Object.assign({act:"qty",dir:1},b),"sb","+")+' <span class="mu">'+E(x.unit)+'</span>':'<b>'+x.qty+'</b> <span class="mu">'+E(x.unit)+'</span>';
  var w=x.answer?'<span class="tag '+(x.answer==="yes"?"t-added":"t-opt")+'">'+(x.answer==="yes"?"Order":"Not now")+' · '+E(x.by)+' '+E(x.at)+'</span>'+(can?bt(Object.assign({act:"undo"},b),"bw","Undo"):''):(can?bt(Object.assign({act:"yes"},b),"bp","Order")+bt(Object.assign({act:"no"},b),"bw","Not now"):'');
  return '<div style="margin-top:6px"><b>'+E(x.item)+'</b> <span class="mu">'+E(x.vendor)+'</span><br><span class="mu">'+E(x.text)+'</span><div style="display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin-top:3px">'+q+w+'</div></div>';}).join("")+
  '<div class="mu" style="margin-top:6px">Sold too rarely to order by itself. Unanswered, it stays out of the order.</div></div>';}
function side(j){var h=askBox(j),o=j.old||{n:0,rows:[]};
 h+='<div id="s1005old" class="box'+(o.n?' am':'')+'"><div style="font-weight:700">Old medicines — Darpan decides ('+o.n+')</div>';
 h+=o.rows.length?o.rows.map(function(r){return '<div><b>'+E(r.item)+' · '+E(r.qty)+'</b>'+(r.short?tg("t-stale","short"):"")+'<br><span class="mu">'+E(r.vendor)+(r.day?' · '+E(r.day):'')+(r.age!=null?' · '+r.age+' d':'')+(r.note?' · '+E(r.note):'')+'</span></div>';}).join(""):'<div class="mu">None today.</div>';
 h+='<div class="mu">He decides these on his tab (Add to the order · Out of stock · Not needed).</div></div>';
 var c=j.covered||[];
 h+='<div class="box"><div style="font-weight:700;color:#2E6B3A">Goes once — old line already on today\'s list</div>'+(c.length?c.map(function(x){return '<div><b>'+E(x.item)+'</b> · '+E(x.vendor)+' · '+E(x.qty)+(x.old_qty!=null&&String(x.old_qty)!==String(x.qty)?' (old line was '+E(x.old_qty)+')':'')+'</div>';}).join(""):'<div class="mu">None today.</div>')+'</div>';
 var n=j.names||[];
 if(n.length){h+='<div class="box"><div style="font-weight:700">Names to confirm ('+n.length+')</div>'+n.map(function(q){return '<div>'+E(q.text)+'</div><div style="display:flex;gap:6px"><button type="button" class="bp" style="min-height:30px;font-size:12.5px" onclick="s1705name('+q.id+',1,this)">Yes, one medicine</button><button type="button" class="bw" style="min-height:30px;font-size:12.5px" onclick="s1705name('+q.id+',0,this)">No</button></div>';}).join("")+'<div class="mu">Amir sees the same question on his morning card.</div></div>';}
 h+='<div class="box"><div style="font-weight:700">After the OK</div><div class="mu">'+(j.state==="held"?'Nothing goes from this preview. When the system order is switched on, the OK (Darpan\'s or yours) sends the list to reception.':'Reception\'s card gets one line per dealer and her “WhatsApp sab ko bhejo” button. This section folds to one line. You can take the OK back while nothing has been ordered from it.')+'</div></div>';
 return h;}
function snap(j){var f=j.final||{}, s=f.snapshot||[];
 if(!s.length)return '<div class="mu" style="padding:8px 0">'+(j.suppliers.length?'':'The list as sent is on reception\'s card.')+'</div>';
 return s.map(function(b){return '<div class="dl"><div class="dh">'+E(b.vendor)+' <span class="mu">· '+b.lines.length+' medicine'+(b.lines.length===1?'':'s')+'</span></div><div class="tw"><table><tbody>'+b.lines.map(function(l){return '<tr><td><b>'+E(l.item)+'</b></td><td style="width:30%">'+l.qty+' '+(l.unit==="strip"?'strips':'pcs')+'</td></tr>';}).join("")+'</tbody></table></div></div>';}).join("");}
function R(){var j=J; if(!j)return; if(!j.on||j.state==="off"){root.innerHTML="";return;}
 var head='<div class="sh"><span class="nb">1</span><span class="st">System medicine order — dated '+E(j.ddmmyyyy)+'</span><span class="mu">'+E(j.weekday)+(j.made_at?' · made '+E(j.made_at):'')+(j.relist_at?' · made again '+E(j.relist_at):'')+(j.state==="system"||j.state==="beside"?' · folds to one line after the OK':'')+'</span>';
 var pr='<a class="bw" href="/finance/porders/today/sheet" target="_blank" rel="noopener">Print order sheet</a>';
 if(j.state==="skip"){root.innerHTML=head+'<span class="rt"><button type="button" class="bw" data-lab="Tap again to open it" onclick=\'s1005two(this,'+A(JSON.stringify({do:"unskip"}))+')\'>Open it again</button></span></div>'+road(j)+(MSG?'<div class="msg">'+E(MSG)+'</div>':''); return;}
 if(j.state==="none"||j.state==="closed"){root.innerHTML=head+'</div>'+road(j)+'<div id="s1705how"></div>'; loadHow(); return;}
 if(j.state==="ok"||j.state==="final"){var o=(j.road||{}).ok||{}, f=j.final||{}, c=j.changed||{};
  var line=j.state==="ok"?'✓ OK '+E(o.at)+' by '+E(o.by_label):'✓ Final '+E(f.hm)+' by '+E(f.by_label);
  var n=j.state==="ok"?(o.n_lines||j.n_lines)+' medicines · '+(o.n_suppliers||j.n_suppliers)+' dealers':(f.n_lines||0)+' medicines · '+(f.n_suppliers||0)+' dealers';
  var ch=[]; if(c.owner)ch.push(c.owner+' changed by you'); if(c.darpan)ch.push(c.darpan+' changed by Darpan');
  var body=j.state==="ok"?dealers(j):snap(j);
  var back=(j.road&&j.road.can_undo)?'<button type="button" class="bw" data-lab="Tap again to take the OK back" onclick=\'s1005two(this,'+A(JSON.stringify({do:"undo"}))+')\'>Take the OK back</button> <span class="mu">two taps · only while nothing has been ordered from it</span>':'';
  root.innerHTML=head+'</div>'+road(j)+(MSG?'<div class="msg">'+E(MSG)+'</div>':'')+'<details class="fd" style="margin-top:10px"'+(OPENL?' open':'')+' ontoggle="s1705open(this)"><summary><span class="chipst c-ok">'+line+'</span><span class="mu">'+n+(ch.length?' · '+ch.join(' · '):'')+'</span><span class="mu" style="margin-left:auto">▸ open the list</span></summary><div class="fdb ro">'+body+cmpFold(j.cmp)+'</div></details>'+
   '<div style="display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin:10px 0">'+pr+back+'</div><div id="s1705how"></div>';
  loadHow(); return;}
 head+='<span class="rt">'+chip(j)+pr+okBtn(j)+'</span></div>';
 var c=j.changed||{}, cn=counts(j);
 var chips='<div class="chips"><span class="chip cw"><b>'+j.n_lines+'</b> medicines · <b>'+j.n_suppliers+'</b> dealers</span>';
 if(j.state!=="held")chips+='<span class="chip cb">Changed: Darpan <b>'+(c.darpan||0)+'</b> · you <b>'+(c.owner||0)+'</b>'+(c.other?' · others <b>'+c.other+'</b>':'')+'</span>';
 if(j.optional_n)chips+='<span class="chip cg">Optional <b>'+j.optional_n+'</b> · ticked <b>'+j.ticked_n+'</b></span>';
 if(j.old&&j.old.n)chips+='<a class="chip co" href="#s1005old">'+j.old.n+' old medicine'+(j.old.n===1?'':'s')+' wait Darpan\'s decision ›</a>';
 chips+='<span class="lg">'+E(legend(j))+'</span></div>';
 var flt='<div class="flt">'+fchip("all","All lines",cn.rows)+fchip("changed","Changed",cn.changed)+fchip("low","Out or low · 3 days or less",cn.low)+fchip("old","Old · goes once",cn.old)+fchip("opt","Optional",cn.opt)+
  '<input class="fq" aria-label="Find a medicine or dealer" placeholder="Find a medicine or dealer" value="'+E(FQ)+'" oninput="s1005find(this.value)"></div>';
 var left='<div id="s1705list" class="left'+(j.can_edit?'':' ro')+'">'+dealers(j)+'</div>';
 if(j.can_edit)left+='<div style="display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin:8px 0"><button type="button" class="add" onclick="s1005add()">+ Add a medicine</button><span class="mu">three letters → the hits show Marg stock · the dealer is picked by itself</span></div>'+
  (ADD!==null?'<div style="background:#fff;border:1px solid #D7DBDF;border-radius:10px;padding:8px;margin-bottom:8px"><input id="s1005q" value="'+E(ADD)+'" oninput="s1005type(this.value)" placeholder="Three letters of the medicine…" style="width:100%;box-sizing:border-box;padding:7px 9px;border:1px solid #C9CDD1;border-radius:8px;font:inherit"><div id="s1005hits"></div></div>':'');
 var top=j.state==="sheet"?cmpFold(j.cmp):"";
 root.innerHTML=head+road(j)+(MSG?'<div class="msg">'+E(MSG)+'</div>':'')+chips+flt+'<div class="grid"><div class="left">'+(top?top:'')+left+(j.state==="held"?'':'<div id="s1705how"></div>')+(j.state!=="sheet"&&j.cmp?cmpFold(j.cmp):'')+'</div><div class="side">'+side(j)+'</div></div>';
 loadHow();
 if(ADD!==null&&ADD.length>=3)find();}
function loadHow(){var t=document.getElementById("s1705how"); if(t&&S)t.outerHTML=how();}
load();
if(location.hash==="#today"){setTimeout(function(){var t=document.getElementById("today");if(t)t.scrollIntoView();},300);}
})();
</script>
'''
