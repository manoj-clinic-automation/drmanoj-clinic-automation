"""home_foot.py -- S1401_HOME_FRAME (the parent, S722, 16-Dec-2026). The finance app's way to the common home frame, /root/portal/home_frame.py (the
portal owns who has which home; S1397's foot, which was written here, is there now).
  frame()                        the frame, loaded once by its path; None when it is missing or faulty (said once on stderr): no bars, the old tile home.
  foot(lang, preview, old, help) its foot; without the frame, the link to the old tiles alone.
  doors()                        S1407: the morning lines' own doors, from morning_entry.LINES (the one list of them).
  preview(name, card)            S1407: the owner's preview of a staff home -- its line, and a tap that keeps ?as= or says what the person would see.
Standard library only; no data."""
import importlib.util
import json
import os
import sys

KIT = "S1401_HOME_FRAME"
PATH = os.environ.get("HOME_FRAME", "/root/portal/home_frame.py")
_got = []


def frame():
    if not _got:
        try:
            spec = importlib.util.spec_from_file_location("home_frame", PATH)
            m = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(m)
            _got.append(m)
        except Exception as ex:                                     # noqa: BLE001 -- the pages as they are, without bars
            print("S1401 home_frame NOT loaded: %r" % (ex,), file=sys.stderr)
            _got.append(None)
    return _got[0]


# S1452 (NK Pathology, S734, 18-Dec-2026): NK's own script. It puts a button in the home's lab box for each of NK's price tools the owner has given this login
# (his page /finance/lab/tools); nothing given, or no answer: nothing is drawn.
NK_TOOLS = '<script src="/finance/lab/api/tools.js" defer></script>'


# S1519 (S743, 20-Dec-2026): 'Dr Manoj ke kaam . 2 late . 3 baaki . 1 message' at the top of every staff home while something waits; nothing waits, nothing is drawn.
TASK_BAR = '<script src="/finance/tasks/api/bar.js" defer></script>'


# S1546 (S755, 22-Dec-2026; D1602): 'Alisha ka kaam' at the top of the home of whoever has an absent person's work today (cover.py). Nobody absent, or his switch
# off: nothing is drawn. In his preview it is drawn for his eye.
COVER_BOX = '<script src="/finance/cover/api/box.js" defer></script>'


def foot(lang, preview, old, help_at=""):
    return _foot(lang, preview, old, help_at) + NK_TOOLS + (TASK_BAR if (lang == "hi" and not preview) else "") + (COVER_BOX if lang == "hi" else "")


def _foot(lang, preview, old, help_at=""):
    try:
        return frame().foot(lang, preview, old, help_at)
    except Exception:                                               # noqa: BLE001
        return '<div class=foot><a href="' + old + '">' + ("Saare tiles" if lang == "hi" else "All my tiles") + '</a></div>'


# ------------------------------------------------------------------ S1407_HOME_ROWS_OWN_PAGE (the parent, S723, 16-Dec-2026; F-2230, F-2231)
DOOR_FIX = {"blood": "/finance/slips/pending?t=blood"}              # 'Report baaki kholiye': the list where a late blood report is answered


def doors():
    """{morning line: the page where it is entered}. {} when the list cannot be read: the rows then open the morning card, as before."""
    try:
        import morning_entry                                        # noqa: PLC0415 -- the finance app's own module, already mounted
        out = {ln["key"]: ln["door"] for ln in morning_entry.LINES if str(ln.get("door") or "").startswith("/")}
        out.update({k: v for k, v in DOOR_FIX.items() if k in out})
        return out
    except Exception:                                               # noqa: BLE001
        return {}


def doors_js():
    return json.dumps(doors()).replace("<", "\\u003c")


# pages that take ?as= from the owner, and pages that show the owner something else than the staff login sees
AS_PAGES = ["/finance/aaj", "/finance/lab/c"]
OTHER = {
    "/finance/slips": "the slip desk, to write OPD and X-ray slips",
    "/finance/porders": "the order steps for staff: order, scan the bill, call the supplier",
    "/register/review": "the days whose attendance is still to be entered",
    "/register/me": "the punches of that login",
    "/register/attcorr": "their own step of the attendance correction",
    "/finance/clinic/match": "the morning match, to fill in",
    "/finance/clinic/check/mine": "the mistakes in their own name",
    "/finance/checks": "the questions waiting for them",
    "/portal/ring/list": "the list only, without your box on top",
    "/scanapp/intake": "the scan page only",
    "/finance/sanjeevni/alerts": "the medicine alerts in their own name",
    "/ledger": "the entry page for staff money",
}


def preview(name, card):
    """The owner's line at the top of a staff home he previews, in English. A tap on a page that takes ?as= keeps it; a tap on a page that is
    different for him says so first."""
    cfg = json.dumps(dict(card=card, as_=AS_PAGES, other=OTHER, name=name)).replace("<", "\\u003c")
    return ('<div id=s1407pv style="background:#FFF4D6;color:#7A520A;font-size:12px;padding:6px 10px;border-radius:8px">Preview of ' + name +
            '&#39;s home. Lines that wait in their own name (Check karein, Day check, medicine alerts) show only on their own login.</div>'
            '<script>(function(){var C=' + cfg + ',box;function as(){try{return new URLSearchParams(location.search).get("as")||"";}catch(e){return "";}}'
            'function say(t,go){if(box)box.remove();box=document.createElement("div");box.id="s1407say";box.setAttribute("role","status");'
            'box.style.cssText="position:fixed;left:12px;right:12px;bottom:12px;z-index:99998;max-width:560px;margin:0 auto;background:#161C1A;color:#fff;border-radius:12px;padding:12px 14px;font:14px/1.45 system-ui,sans-serif;display:flex;flex-direction:column;gap:10px";'
            'var p=document.createElement("div");p.textContent=t;box.appendChild(p);var r=document.createElement("div");r.style.cssText="display:flex;gap:10px";'
            '[["Open my page",function(){location.href=go;}],["Close",function(){box.remove();box=null;}]].forEach(function(b){var x=document.createElement("button");x.type="button";x.textContent=b[0];'
            'x.style.cssText="flex:1;min-height:44px;border:0;border-radius:8px;background:#fff;color:#161C1A;font:700 14px system-ui,sans-serif;cursor:pointer";x.onclick=b[1];r.appendChild(x);});box.appendChild(r);document.body.appendChild(box);}'
            'document.addEventListener("click",function(e){var a=e.target&&e.target.closest?e.target.closest("a[href]"):null;if(!a||!as())return;var u;try{u=new URL(a.href,location.href);}catch(x){return;}'
            'if(u.origin!==location.origin)return;var p=u.pathname.replace(/\\/$/,"");'
            'if(p==="/finance/subah"){u.searchParams.set("as",C.card);a.href=u.href;return;}'
            'if(C.as_.indexOf(p)>=0){u.searchParams.set("as",as());a.href=u.href;return;}'
            'var k=C.other[p]||(p.indexOf("/register/attcorr/")===0?C.other["/register/attcorr"]:"");if(!k)return;'
            'e.preventDefault();say("On "+C.name+"\u2019s login this opens "+k+". Your own login shows a different page here.",u.href);},true);})();</script>')
