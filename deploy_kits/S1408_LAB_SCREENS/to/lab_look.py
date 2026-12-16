#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_look.py -- S1408_LAB_SCREENS (NK Pathology, session 721, 16-Dec-2026). The ONE look of the lab's pages, from the
mock-up he approved at 13:56 (canvas SX6VfhWkgaZDzfodpmxVgF, version 3): text sizes as they were, only colour, boldness
and background changed; compact patient rows -- name, then 'Lab No. 8 · 14 Dec, 4:49 pm' ONCE, then the tests -- in one
box with thin dividers; a one-line top bar.

  THEME          the colours, put by lab_staff.shell in a second <style> after each page's own rules
  row . box . sec . chip . btn . fold     the pieces every page is built from
  strip(no, t)   'Lab No. 8 · 14 Dec, 4:49 pm'      day_s . t12 . when     the dates and times
  link()         the lab PC's own heartbeat (/root/labdata/lab_heartbeat.json, kept by lab_door): how long silent
  banner()       the red Hindi line on the lab's and reception's pages, only while the lab PC is silent in lab hours
  foot()         the small line at the foot of Dr Bhawna's pages

It reads the heartbeat file and the finance settings; it writes nothing.
Settings: lab.link.hours (default 9-20), lab.link.silent (minutes, default 20).
"""
import datetime as dt
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import lab_journey as J                                                    # noqa: E402

KIT = "S1408_LAB_SCREENS"
INK, SUB, TEAL = "#101C19", "#2C3A36", "#0B5F5F"
RED, AMBER, BLUE, GREEN = "#9E2318", "#6B4200", "#17487F", "#1B5E38"
LINK_HOURS, LINK_SILENT = "9-20", 20

THEME = (
    "body{background:#E3EBE8;color:#101C19}.mu,.msg,.hint{color:#2C3A36;font-weight:600}.lbl{color:#2C3A36;font-weight:700}"
    ".ln b,.cd b{font-weight:800}.cd{border-color:#A9BAB3;padding:8px 10px;gap:4px}"
    "h2{color:#0B5F5F;font-weight:800}h2.am{color:#6B4200;border-color:#6B4200}h2.gr{color:#2C3A36;border-color:#2C3A36}"
    "h2.rd{color:#9E2318;border-color:#9E2318}h2.bl{color:#17487F;border-color:#17487F}h2.gn{color:#1B5E38;"
    "border-color:#1B5E38}.hd{padding:0 12px;min-height:44px;gap:8px}.hd h1{font-size:18px;line-height:1.2;font-weight:800;"
    "flex:1;min-width:0}.hd .sub{font-size:13px;font-weight:700;white-space:nowrap}.back{background:none;font-size:24px;"
    "font-weight:800;padding:0;width:44px;height:44px;margin-left:-12px;display:flex;align-items:center;"
    "justify-content:center}.pill{border-radius:10px;font-weight:800;white-space:nowrap}"
    ".tabs{background:none}.tabs a,.tabs span{background:#C5D2CD;color:#101C19;font-weight:700;min-height:44px;display:flex;"
    "align-items:center;justify-content:center;padding:4px}.tabs span.off{color:#2C3A36;background:#D5DEDA}"
    ".tabs a.on{background:#0B5F5F;color:#fff}.tiles a{border-color:#7F918B;color:#101C19;font-weight:700}"
    ".tiles a.on{border-color:#0B5F5F;background:#CFE6E4;color:#073F3F}"
    ".chip{font-weight:800;border-radius:8px}.c-lab{background:#DCE5E1;color:#2C3A36}.c-late{background:#FBDDD8;"
    "color:#9E2318}.c-printed,.p-pr,.p-here,.amb{background:#FFEFCB;color:#6B4200}.c-at_rec,.p-rep{background:#D5E5F8;"
    "color:#17487F}.c-given,.p-done{background:#D9EFE2;color:#1B5E38}.p-lab,.p-way{background:#DCE5E1;color:#2C3A36}"
    ".p-give{background:#FBDDD8;color:#9E2318}.p-here,.p-lab,.p-pr,.p-rep,.p-give,.p-done,.p-way{font-weight:800}"
    ".red,.urg,.no{background:#9E2318;color:#fff}.grn,.yes{background:#1B5E38;color:#fff}.late{color:#9E2318;font-weight:800}"
    ".org{color:#0B5F5F;font-weight:700}.org.bad{color:#9E2318}.hm .ok{color:#1B5E38}"
    ".edge{border-left-color:#9E2318}.edge2{border-left-color:#6B4200}.okedge{border-left-color:#1B5E38}"
    ".warn,.batch,.qmsg{background:#FFF8E6;border-color:#CFA24A;color:#6B4200;font-weight:600}.bb{background:#6B4200}"
    ".err{background:#FFF3F1;border-color:#D2786C;color:#9E2318;font-weight:600}"
    ".cd>.in,section>.in,.bd>.in{flex:none}a.bt{display:inline-flex;align-items:center;justify-content:center;"
    "text-decoration:none}.bt{font-weight:700}.bt2,.x{border-color:#7F918B;color:#101C19;font-weight:700}.bt2.on{background:#CFE6E4;color:#073F3F;"
    "border-color:#0B5F5F;font-weight:800}.in{border-color:#7F918B;color:#101C19;font-weight:600}"
    ".al.red{background:#FFF3F1;border-color:#D2786C}.al.amber{background:#FFF8E6;border-color:#CFA24A}"
    ".al.red b.h{color:#9E2318}.al.amber b.h{color:#6B4200}.al .s{color:#2C3A36;font-weight:600}"
    ".kb{background:#fff;border:1px solid #A9BAB3;border-radius:10px;overflow:hidden}.kb>*+*{border-top:1px solid #A9BAB3}"
    ".kb.kR{background:#FFF3F1;border-color:#D2786C}.kb.kR>*+*{border-color:#D2786C}.kb.kA{background:#FFF8E6;"
    "border-color:#CFA24A}.kb.kA>*+*{border-color:#CFA24A}.kb.kB{background:#F1F7FF;border-color:#7FA5D3}"
    ".kb.kB>*+*{border-color:#7FA5D3}.kr{padding:7px 10px}.kt{display:flex;gap:8px;align-items:center}.km{flex:1;min-width:0;"
    "line-height:1.32}.kn{display:flex;gap:8px;align-items:center;justify-content:space-between}.kn b{font-size:15px;"
    "font-weight:800;overflow-wrap:anywhere}.ks{font-size:13px;font-weight:700;color:#2C3A36}.kl{font-size:13px;"
    "font-weight:600;color:#2C3A36}.kl.kR{color:#9E2318}.kl.kB{color:#17487F}.kl.kA{color:#6B4200}"
    ".kz{display:flex;gap:6px;flex:none;align-items:center}.ku{display:flex;gap:6px;padding-top:6px;flex-wrap:wrap}"
    ".ku>.kbt,.ku>select{flex:1}.kbt{min-height:44px;min-width:52px;border-radius:8px;border:1px solid #7F918B;background:#fff;"
    "color:#101C19;font:inherit;font-size:14px;font-weight:700;padding:0 10px;white-space:nowrap;cursor:pointer;"
    "text-decoration:none;display:inline-flex;align-items:center;justify-content:center}.kbt.go{background:#0B5F5F;"
    "border-color:#0B5F5F;color:#fff}.kbt.gn{background:#1B5E38;border-color:#1B5E38;color:#fff}.kbt.rd{color:#9E2318;"
    "border-color:#9E2318}.kbt.on{background:#CFE6E4;color:#073F3F;border-color:#0B5F5F}.kin{width:96px;height:44px;"
    "border:1px solid #7F918B;border-radius:8px;padding:0 8px;font-size:16px;font-weight:600;color:#101C19;background:#fff}"
    ".kc{border-radius:8px;padding:2px 8px;font-size:13px;font-weight:800;white-space:nowrap}.kc.R{background:#9E2318;"
    "color:#fff}.kc.A{background:#FFE2A6;color:#6B4200}.kc.B{background:#D5E5F8;color:#17487F}.kc.G{background:#D9EFE2;"
    "color:#1B5E38}.kc.N{background:#DCE5E1;color:#2C3A36}"
    ".kf>summary{display:flex;justify-content:space-between;align-items:center;min-height:48px;border:1px solid #A9BAB3;"
    "border-radius:10px;background:#fff;font-size:15px;font-weight:700;padding:0 12px;cursor:pointer;list-style:none}"
    ".kf>summary::-webkit-details-marker,.kd>summary::-webkit-details-marker{display:none}.kf>summary i{font-style:normal;"
    "font-weight:800;color:#0B5F5F}.kf[open]>summary{margin-bottom:8px}.kd>summary{list-style:none;cursor:pointer}"
    ".kd>.ktl{padding:0 10px 8px}.ktl .tl{font-size:13px;font-weight:600;border-color:#C5D2CD}"
    ".ksg{display:flex;gap:8px}.ksg>div{flex:1;background:#fff;border:1px solid #7FA5D3;border-radius:10px;padding:7px 10px;"
    "display:flex;align-items:center;gap:10px;line-height:1.3;font-size:13px;font-weight:700;color:#2C3A36}.ksg b{"
    "font-size:24px;line-height:1;font-weight:800;color:#17487F}.ksg u{text-decoration:none;font-weight:800;color:#101C19;"
    "display:block}.kal{display:flex;justify-content:space-between;align-items:center;min-height:44px;border-radius:10px;"
    "border:1px solid #D2786C;background:#FFF3F1;color:#9E2318;text-decoration:none;font-size:15px;font-weight:800;"
    "padding:0 12px}.knone{font-size:14px;font-weight:600}.kft{font-size:13px;font-weight:700;color:#1B5E38;"
    "text-align:center}.kft.off{color:#9E2318}.klk{background:#FBDDD8;border-bottom:1px solid #D2786C;color:#9E2318;"
    "font-weight:800;font-size:14px;padding:8px 12px}")


def esc(s):
    return ("%s" % ("" if s is None else s)).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace(
        '"', "&quot;").replace("'", "&#39;")


# ------------------------------------------------------------------------------------------------ dates and times
def day_s(x):
    """'14 Dec' of an ISO day or a datetime."""
    return J.dm(x.date().isoformat() if isinstance(x, dt.datetime) else x)


def t12(x):
    """'4:49 pm' of a datetime, 'HH:MM' or 'YYYY-MM-DD HH:MM:SS'; '' when there is none."""
    if not x:
        return ""
    if isinstance(x, dt.datetime):
        h, m = x.hour, x.minute
    else:
        g = re.search(r"(?:^|[ T])(\d{1,2}):(\d{2})", "%s" % x)
        if not g:
            return ""
        h, m = int(g.group(1)), int(g.group(2))
    return "%d:%02d %s" % (h % 12 or 12, m, "pm" if h >= 12 else "am")


def when(x, day=None):
    """'14 Dec, 4:49 pm'; the day alone when there is no time."""
    d = day_s(x) if x else (day_s(day) if day else "")
    t = t12(x)
    return "%s, %s" % (d, t) if d and t else d


def strip(lab_no, t, day=None):
    """The one line under a patient's name: 'Lab No. 8 · 14 Dec, 4:49 pm'."""
    return " · ".join(x for x in (("Lab No. %s" % lab_no) if lab_no else "", when(t, day)) if x)


def strip_of(d):
    return strip(d.get("lab_no"), d.get("received"), d.get("day"))


def doc(ref):
    """The referring doctor as people say it: 'Dr Khanduja'; 'Self' and 'DTH OPD' stay (lab_activity.nice_doctor)."""
    if not (ref or "").strip():
        return ""
    try:
        import lab_activity as A                                           # noqa: PLC0415
        return A.nice_doctor(ref)
    except Exception:                                                      # noqa: BLE001
        return ("%s" % ref).split(",")[0].strip()


def tests(d, n=5):
    """The card's third line: the tests and the doctor (his word of 14:11: the doctor on every patient card)."""
    tl = [t[1] for t in d["tests"]]
    return " · ".join(x for x in (", ".join(tl[:n]) + (" +%d" % (len(tl) - n) if len(tl) > n else ""),
                                  doc((d["bill"] or {}).get("refby"))) if x)


def promised(d):
    """'11:40 am', with the day when it is not today's; '' for a test with no fixed time."""
    t = d.get("due")
    if not t:
        return ""
    return t12(t) if t.date() == J.now().date() else when(t)


def day_n(d):
    """The sample's day in the lab: 1 on the day it came."""
    try:
        return (dt.date.fromisoformat(J.today()) - dt.date.fromisoformat((d["day"] or J.today())[:10])).days + 1
    except ValueError:
        return 1


# ------------------------------------------------------------------------------------------------ the pieces
def chip(txt, c="N"):
    return "<span class='kc %s'>%s</span>" % (c, esc(txt))


def btn(txt, js, cls=""):
    """js is escaped here: write it as plain JavaScript."""
    return "<button type='button' class='kbt%s' onclick=\"%s\">%s</button>" % ((" " + cls) if cls else "", esc(js), esc(txt))


TONE = {"r": " kR", "a": " kA", "b": " kB"}


def row(name, line, third="", tone="", tag="", right="", below="", attr=""):
    """One patient: the name and its tag, the strip line, the tests; buttons beside it (right) or under it (below)."""
    return ("<div class='kr'%s><div class='kt'><div class='km'><div class='kn'><b>%s</b>%s</div>%s%s</div>%s</div>%s</div>" % (
        (" " + attr) if attr else "", esc(name or "—"), tag, ("<div class='ks'>%s</div>" % esc(line)) if line else "",
        ("<div class='kl%s'>%s</div>" % (TONE.get(tone, ""), esc(third))) if third else "",
        ("<div class='kz'>%s</div>" % right) if right else "", ("<div class='ku'>%s</div>" % below) if below else ""))


def box(rows, tone=""):
    return "<div class='kb%s'>%s</div>" % (TONE.get(tone, ""), "".join(rows))


def sec(title, inner, cls="", small=""):
    return "<section><h2%s>%s%s</h2>%s</section>" % (
        (" class='%s'" % cls) if cls else "", esc(title), (" <span class='sm2 mu'>%s</span>" % esc(small)) if small else "", inner)


def fold(title, inner, word="Open"):
    return "<details class='kf'><summary><span>%s</span><i>%s</i></summary>%s</details>" % (esc(title), esc(word), inner)


def tap_open(summary_row, inner):
    """A row that opens (its timeline)."""
    return "<details class='kd'><summary>%s</summary><div class='ktl'>%s</div></details>" % (summary_row, inner)


def sugar_tiles(s):
    if not s:
        return ""

    def one(h, x):
        n = [v for v in (x.get("lab"), x.get("dth")) if v is not None]
        return "<div><b>%s</b><span><u>%s</u>Lab %s · DTH %s</span></div>" % (
            sum(n) if n else "—", h, "—" if x.get("lab") is None else x["lab"], "—" if x.get("dth") is None else x["dth"])
    return "<div class='ksg'>%s%s</div>" % (one("Today so far", s["today"]), one("Yesterday", s["yesterday"]))


# ------------------------------------------------------------------------------------------------ the lab PC's line
def _hours():
    g = re.match(r"^\s*(\d{1,2})\s*-\s*(\d{1,2})\s*$", str(J.setting_fin("lab.link.hours", LINK_HOURS) or LINK_HOURS))
    a, b = (int(g.group(1)), int(g.group(2))) if g else (9, 20)
    return (a, b) if 0 <= a < b <= 24 else (9, 20)


def _silent_after():
    try:
        return max(5, int(J.setting_fin("lab.link.silent", str(LINK_SILENT)) or LINK_SILENT))
    except (TypeError, ValueError):
        return LINK_SILENT


def link():
    """{last: datetime, mins, off}: when the lab PC last reached the server; off = silent too long, in lab hours. None
    when no heartbeat was ever kept (then nothing is shown)."""
    p = os.environ.get("LAB_BEAT", os.path.join(J.LAB_HOME, "lab_heartbeat.json"))
    try:
        with open(p, "r", encoding="utf-8") as fh:
            ts = int(json.load(fh).get("received_ts") or 0)
    except (OSError, ValueError, TypeError, AttributeError):
        return None
    if not ts:
        return None
    mins = max(0, int((time.time() - ts) // 60))
    a, b = _hours()
    n = J.now()
    # the morning: silent since last evening counts only from the opening hour + the allowed silence
    open_for = (n.hour - a) * 60 + n.minute
    return {"ts": ts, "last": dt.datetime.fromtimestamp(ts, J.IST), "mins": mins,
            "off": a <= n.hour < b and mins > _silent_after() and open_for >= _silent_after()}


def banner():
    """His words of 16-Dec 13:54; the time moves on by itself while the page stays open."""
    k = link()
    if not k or not k["off"]:
        return ""
    return ("<div class='klk'>लैब PC <span id='klk'>%s</span> से online नहीं है। चेक करें और चालू करें।</div><script>setInterval("
            "function(){var e=document.getElementById('klk');if(!e)return;var m=Math.floor((Date.now()/1000-%d)/60);"
            "e.textContent=m>=60?(Math.floor(m/60)+' घं '+(m%%60)+' मि'):(m+' मि')},30000)</script>" % (
                J.dur_hi(k["mins"]), k["ts"]))


def foot():
    k = link()
    if not k:
        return ""
    at = t12(k["last"]) if k["last"].date() == J.now().date() else when(k["last"])
    return "<div class='kft%s'>%s</div>" % (" off" if k["off"] else "", (
        "The lab PC is not online since %s" if k["off"] else "Labmate last reached us at %s") % at)
