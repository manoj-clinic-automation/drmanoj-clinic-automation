"""home_frame.py -- S1401_HOME_FRAME, S1402_HOME_FRAME_2, S1403_SHIVANI_HOME (the parent, S722, 16-Dec-2026; clean-up steps 2 to 4, plans section B). ONE table of who has a home of their own,
and everything the homes share, written once: the way-back bar on the pages they open, the foot (old tiles, Help, Log out), the 'Upar' button.

  HOMES        login -> the module beside finance_app.py that draws the home, its switch, its language, its Help page ('' = no Help button yet).
               Opening /portal, that login goes to HOME_AT (home_for); on its old tiles one line leads back (back_line) -- portal.py asks both.
               A home module offers page(login, preview) and api(login, today). A new home = one row here, one bar row below, one module.
  BARS[app]    login -> the bar drawn on the pages that login opens in that app: its look, where, where not, what says 'a way back is there already'.
  after(...)   the one after_request body; before(...) the one before_request body. They take the app's own `who` (a function that names the
               login); this file never reads a cookie. Display only. Any fault: the page exactly as it was.
  refusal(...) S1618_CAUSE_READER (the parent, S773, 25-Dec-2026; plan D2): the one thing here that writes -- for a request the server refused or failed
               (405, 413, a save answered 400 or 404, any 5xx) one line to /root/finance/logs/refused.log, so error_watch.py can tell a DESIGNED
               refusal (the app answered with its own words) from a CRASH (the framework's bare error page). The answer is never changed.
A switch is a file: /root/finance/_off/<name> there = that home (and its bar) is off; the environment's <name>_OFF moves it (the walks).
Loaded by the portal and the staff register by name, by the finance app through home_foot.frame(). Missing or faulty: no bar, the old foot, and the page is never broken.
The five 'already there' tests differ, and stay as they were (S1321, S1332, S1353, S1369). Standard library only. No data, no patient field."""
import datetime
import os
import re

KIT = "S1403_SHIVANI_HOME"                                         # + S1694_BACK_FORTH (Back / Home / Forward everywhere) + S1700 (every staff login) + S1702 (pages from files)
DESK = "clinic_desk"                                               # S1533: the cookie only the reception phone has (phone_desk.py)
PORTAL = "/portal"
OLD_HOME = "/portal?tiles=1"
OUT = "/portal/logout"
HOME_AT = "/finance/mine"
OWNER = "manoj"

HOMES = {
    "bhawna": dict(module="bhawna_home", off="S1321", lang="en", help=""),
    "sukhveer": dict(module="staff_home", off="S1332", lang="hi", help=""),
    "ranjit": dict(module="staff_home", off="S1332", lang="hi", help=""),
    "sandeep": dict(module="staff_home", off="S1332", lang="hi", help=""),     # S1566_DTH_STAFF_HOMES (NK S759, 23-Dec-2026): the DTH lab's two
    "surendra": dict(module="staff_home", off="S1332", lang="hi", help=""),
    "shavez": dict(module="shavez_home", off="S1353", lang="hi", help=""),
    "shivani": dict(module="reception_home", off="S1403", lang="hi", help=""),
    "alisha": dict(module="reception_home", off="S1421", lang="hi", help=""),      # S1421_ALISHA_HOME (S726, 16-Dec-2026): the same page, her own row in WHO
    "darpan": dict(module="darpan_home", off="S1476", lang="hi", help=""),         # S1476_DARPAN_HOME (S736, 18-Dec-2026)
}

_FILES = ("/finance/stockmatch", "/finance/stockmatch/count")      # sent as files: read into text first, never kept by the browser (F-2204)
_DESK = "/finance/returns/desk"                                     # its own sticky step line sits below the bar
_LAB = dict(look="green_home", id="s1332bar", off="S1332", under=("/finance/lab", "/finance/slips/pending", "/finance/aaj", "/finance/mine/"),
            there=("s1321bar",), words=("portal home",))
_REG = ("/register/login", "/register/logout")
_REG_LAB = dict(look="green_sticky", id="s1332bar", off="S1332", under=("/",), not_on=_REG, paper=True)
BARS = {"finance": {
    "bhawna": dict(look="green_fixed", id="s1321bar", off="S1321", words=("portal home",), skip=("/finance/darpan/kal/card",),
                   under=("/finance/physio", "/finance/petty", "/finance/darpan/kal", "/finance/lab", "/finance/mine/"),
                   quiet="/finance/checks/api/bar"),                # S1326: reception's 'Check karein: N' bar is not hers
    "sukhveer": _LAB,
    "ranjit": _LAB,
    "sandeep": _LAB,
    "surendra": _LAB,
    "shavez": dict(look="dark_title", id="s1353bar", off="S1353", name="Shavez", under=("/finance/",), skip=("/finance/darpan/kal/card",),
                   not_on=("/finance/mine", "/finance/mine/"), files=_FILES, owner_links=True, paper=True),
    "shivani": dict(look="dark_title", id="s1403bar", off="S1403", name="Shivani", under=("/finance/",), skip=("/finance/darpan/kal/card",),
                    not_on=("/finance/mine", "/finance/mine/"), files=_FILES, owner_links=True, paper=True),
    "alisha": dict(look="dark_title", id="s1403bar", off="S1421", name="Alisha", under=("/finance/",), skip=("/finance/darpan/kal/card",),
                   not_on=("/finance/mine", "/finance/mine/"), files=_FILES, owner_links=True, paper=True),
    "darpan": dict(look="dark_title", id="s1476bar", off="S1476", name="Darpan", under=("/finance/",), skip=("/finance/darpan/kal/card",),
                   not_on=("/finance/mine", "/finance/mine/"), files=_FILES, there=("s1323bar",), paper=True,     # S1476: every page he opens; Kal ka hisaab has its own
                   before=dict(look="dark_plain", id="s1369bar", off="S1369_BAR", only=_FILES + (_DESK,), files=_FILES, paper=True)),   # his home switched off: the bar he had
}, "portal": {
    "shavez": dict(look="dark_title", id="s1353bar", off="S1353", name="Shavez", under=("/portal/",), not_on=("/portal/", "/portal/login", "/portal/logout")),
    "shivani": dict(look="dark_title", id="s1403bar", off="S1403", name="Shivani", under=("/portal/",), not_on=("/portal/", "/portal/login", "/portal/logout")),
    "alisha": dict(look="dark_title", id="s1403bar", off="S1421", name="Alisha", under=("/portal/",), not_on=("/portal/", "/portal/login", "/portal/logout")),
    "darpan": dict(look="dark_title", id="s1476bar", off="S1476", name="Darpan", under=("/portal/",), not_on=("/portal/", "/portal/login", "/portal/logout")),
}, "register": {                                                    # Dr Bhawna's bar here is the lab staff's, on their switch (S1397)
    "shavez": dict(look="dark_title", id="s1353bar", off="S1353", name="Shavez", under=("/",), not_on=_REG),
    "shivani": dict(look="dark_title", id="s1403bar", off="S1403", name="Shivani", under=("/",), not_on=_REG),
    "alisha": dict(look="dark_title", id="s1403bar", off="S1421", name="Alisha", under=("/",), not_on=_REG),
    "darpan": dict(look="dark_title", id="s1476bar", off="S1476", name="Darpan", under=("/",), not_on=_REG),
    "sukhveer": _REG_LAB,
    "ranjit": _REG_LAB,
    "sandeep": _REG_LAB,
    "surendra": _REG_LAB,
    "bhawna": _REG_LAB,
}}


# ------------------------------------------------------------------ who
def off(name):
    """Is this switch off? `name` is a home's or a bar's `off`."""
    return os.path.exists(os.environ.get(name + "_OFF", "/root/finance/_off/" + name))


def whose(login, as_=""):
    """(login, preview) of the staff home to draw: the login's own, or the owner's ?as=<login>; (None, False) when it is neither.
    Dr Bhawna's is drawn by bhawna_home itself (the owner opens it without ?as=)."""
    lg, a = str(login or "").strip().lower(), str(as_ or "").strip().lower()
    for who, preview in ((lg, False), (a if lg == OWNER else "", True)):
        if who in HOMES and HOMES[who]["module"] != "bhawna_home":
            return who, preview
    return None, False


def home_for(login):
    """Where this login's /portal opens: its own home, or None (the tiles)."""
    h = HOMES.get(str(login or "").strip().lower())
    return HOME_AT if h and not off(h["off"]) else None


def back_line(login):
    """The line at the top of the old tiles: back to the new home, in the home's own language."""
    return ('<div id="s1397back" style="position:sticky;top:0;z-index:60;background:#0E6E5C;padding:6px 12px;min-height:56px;box-sizing:border-box;'
            'display:flex;align-items:center;font-family:system-ui,-apple-system,sans-serif"><a href="' + PORTAL + '" style="display:inline-flex;'
            'align-items:center;gap:8px;background:#fff;color:#0E6E5C;font-size:16px;font-weight:800;border-radius:10px;padding:0 18px;'
            'min-height:44px;box-sizing:border-box;text-decoration:none">&#8592; ' + WORDS[HOMES[login]["lang"]][5] +
            '</a></div><style>.topbar{top:56px!important}</style>')


# ------------------------------------------------------------------ the foot
WORDS = {"hi": ("Saare tiles", "Log out", "Pakka? Log out karein", "Yeh sirf preview hai", "Madad", "Naya home"),
         "en": ("All my tiles", "Log out", "Sure? Log out", "Preview only", "Help", "My home")}
_B = ("display:inline-flex;align-items:center;justify-content:center;min-height:44px;padding:0 18px;border-radius:10px;font-family:inherit;"
      "font-size:14px;font-weight:700;box-sizing:border-box;text-decoration:none;cursor:pointer;")
_LINK = "background:#fff;border:1px solid #C9D2CC;color:#0E6E5C"


def foot(lang="hi", preview=False, old=OLD_HOME, help_at=""):
    """The last line of every home: the old tiles, Help (only where the home has a Help page) and Log out. Log out asks once on the same button (no
    browser box: a wrong tap would ask for the password again); in the owner's preview it does nothing."""
    t, o, sure, pv, hp = WORDS.get(lang, WORDS["en"])[:5]
    js = ("(function(){var b=document.getElementById('s1397out'),k=0,h;if(!b)return;b.onclick=function(){"
          + ("b.textContent='%s';clearTimeout(h);h=setTimeout(function(){b.textContent='%s';},2500);" % (pv, o) if preview else
             "if(k){b.disabled=true;location.href='%s';return;}k=1;b.textContent='%s';b.style.background='#B23A2E';b.style.color='#fff';"
             "h=setTimeout(function(){k=0;b.textContent='%s';b.style.background='#fff';b.style.color='#B23A2E';},5000);" % (OUT, sure, o))
          + "};})();")
    return ('<div class=foot id=s1397foot style="display:flex;justify-content:center;gap:12px;flex-wrap:wrap;padding-top:8px">'
            '<a href="' + old + '" style="' + _B + _LINK + '">' + t + '</a>'
            + ('<a id=s1401help href="' + esc(help_at) + '" style="' + _B + _LINK + '">' + hp + '</a>' if help_at else '') +
            '<button type=button id=s1397out style="' + _B + 'background:#fff;border:1px solid #B23A2E;color:#B23A2E">' + o + '</button></div>'
            '<script>' + js + '</script>')


# ------------------------------------------------------------------ the bars: each look once
_TITLE = re.compile(r"<title[^>]*>(.*?)</title>", re.I | re.S)


def esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;").replace("'", "&#39;"))


def up_html():
    """The round 'Upar' button, there once the page is scrolled."""
    return ('<a id="s1353up" href="#" aria-label="Upar" style="position:fixed;right:20px;bottom:20px;z-index:9991;width:52px;height:52px;'
            'border-radius:999px;background:#1D5B8C;color:#fff;display:none;flex-direction:column;align-items:center;justify-content:center;'
            'font:800 18px/1 Inter,system-ui,sans-serif;box-shadow:0 2px 8px rgba(0,0,0,.25);text-decoration:none">&#8593;'
            '<span style="font-size:10px;font-weight:600">Upar</span></a>'
            '<script>(function(){var u=document.getElementById("s1353up");if(!u)return;'
            'function s(){u.style.display=(window.pageYOffset||document.documentElement.scrollTop||0)>300?"flex":"none";}'
            'u.addEventListener("click",function(e){e.preventDefault();window.scrollTo(0,0);});'
            'window.addEventListener("scroll",s,{passive:true});s();})();</script>')


# S1367: the purchase pages' own menu names two pages that are the owner's alone (403 / back to the home): off the screen, display only
OWNER_LINKS_OFF = ('<script>(function(){function f(){var a=document.querySelectorAll(\'a[href^="/finance/purchase/page/check"],a[href="/finance/approvals"]\');'
                   'for(var i=0;i<a.length;i++){var e=a[i],p=e.parentNode;if(!p)continue;if(p.tagName==="NAV")p.removeChild(e);'
                   'else p.replaceChild(document.createTextNode(e.textContent),e);}}'
                   'if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",f);else f();window.addEventListener("load",f);})();</script>')


def _green_nav(bar):
    """S1694: Back / Forward on the green bars, after Home ('' with S1694 off)."""
    if off(NAV):
        return ""
    b, f = nav_pair("#0E6E5C", "#fff", ("Back", "Forward") if bar.get("look") == "green_fixed" else ("Wapas", "Aage"))
    return '<span style="display:inline-flex;gap:8px;margin-left:8px">' + b + f + '</span>' + nav_js()


def _green(bar, label, size, pad, height, gap, below):
    return ('<div id="' + bar["id"] + '" style="position:fixed;top:0;left:0;right:0;z-index:99999;background:#0E6E5C;'
            'padding:8px 12px;display:flex;align-items:center;' + gap[0] + 'box-shadow:0 2px 6px rgba(0,0,0,.2);'
            'font-family:system-ui,-apple-system,sans-serif"><a href="' + PORTAL + '" style="display:inline-flex;align-items:center;'
            'gap:' + gap[1] + ';background:#fff;color:#0E6E5C;font-size:' + size + ';font-weight:800;border-radius:10px;padding:' + pad + ';'
            'min-height:' + height + ';box-sizing:border-box;text-decoration:none">&#8962; ' + label + '</a>' + _green_nav(bar) + '</div>'
            '<div style="height:' + below + '" aria-hidden="true"></div>')


# ------------------------------------------------------------------ S1694_BACK_FORTH (the parent, S804, 27-Dec-2026; his word 13:28/13:30)
# "back and forth flow shd be everywhere": every page a bar reaches gets Back (the screen this tab came from; none -> home), Home, and
# Forward (shown only when there is a screen to go forward to). The tab's own trail is kept in sessionStorage (paths only, never a page's
# data), so the buttons work in the installed app too, where the browser shows no arrows. Staff: inside their top bar (Hindi words).
# The owner: one small pill at the foot-left of every page of finance, portal, the register and the ledger (English). Inside a frame or on
# paper: not shown. Switch: /root/finance/_off/S1694 (the owner's pill and the staff's two extra buttons go; the bars stay as they were).
NAV = "S1694"


def nav_js(home=PORTAL):
    """The one script (once per page): the tab's trail, the Back / Forward taps, Forward shown only when it has somewhere to go."""
    return ("<script id=\"s1694js\">(function(){if(window.__s1694)return;window.__s1694=1;var K='s1694nav',H='" + home + "';"
            "function rd(){try{var o=JSON.parse(sessionStorage.getItem(K));if(o&&o.s&&typeof o.i==='number')return o;}catch(e){}return {s:[],i:-1};}"
            "function wr(o){try{sessionStorage.setItem(K,JSON.stringify(o));}catch(e){}}"
            "function cur(){return location.pathname+location.search;}"
            "function nt(){try{var e=performance.getEntriesByType('navigation')[0];return e?e.type:'';}catch(x){return '';}}"
            "function paint(o){var f=document.querySelectorAll('.s1694f');for(var j=0;j<f.length;j++)f[j].style.display=(o.i<o.s.length-1)?'inline-flex':'none';}"
            "function step(bf){var o=rd(),c=cur();if(bf){if(o.s[o.i]===c){}else if(o.s[o.i-1]===c){o.i--;}else if(o.s[o.i+1]===c){o.i++;}"
            "else{o.s=o.s.slice(0,o.i+1);o.s.push(c);o.i=o.s.length-1;}}else if(o.s[o.i]!==c){o.s=o.s.slice(0,o.i+1);o.s.push(c);"
            "if(o.s.length>60)o.s=o.s.slice(-60);o.i=o.s.length-1;}wr(o);paint(o);}"
            "document.addEventListener('click',function(e){var t=e.target&&e.target.closest?e.target.closest('.s1694b,.s1694f'):null;if(!t)return;"
            "e.preventDefault();var o=rd();if(t.className.indexOf('s1694b')>=0){if(o.i>0&&history.length>1)history.back();else location.href=H;}"
            "else if(o.i<o.s.length-1){history.forward();}},true);"
            "window.addEventListener('pageshow',function(e){step(!!e.persisted||nt()==='back_forward');});})();</script>")


_NB = ("display:inline-flex;align-items:center;justify-content:center;gap:4px;font-weight:800;font-size:15px;border-radius:8px;padding:8px 12px;"
       "min-height:42px;box-sizing:border-box;text-decoration:none;cursor:pointer;")


def nav_pair(fg, bg, words):
    """Back and Forward (Forward hidden until there is one), in a bar's own colours; `words` = (back, forward)."""
    return ('<a href="#" class="s1694b" role="button" style="' + _NB + 'background:' + bg + ';color:' + fg + '">&#8249; ' + words[0] + '</a>',
            '<a href="#" class="s1694f" role="button" style="' + _NB + 'display:none;background:' + bg + ';color:' + fg + '">' + words[1] + ' &#8250;</a>')


def _back():
    """The staff's dark bars: Wapas, Home, Aage (S1694); with S1694 off, the old '<- Portal' alone."""
    if off(NAV):
        return _BACK
    b, f = nav_pair("#161C1A", "#fff", ("Wapas", "Aage"))
    return (b + '<a href="' + PORTAL + '" aria-label="Home" style="' + _NB + 'background:#fff;color:#161C1A">&#8962;</a>' + f + nav_js())


def owner_nav(resp, req, who):
    """The owner's pill (S1694): every HTML page of his (GET, 200, with <body>) but his tiles and the sign-in pages."""
    try:
        if req.method != "GET" or resp.status_code != 200 or resp.mimetype != "text/html" or off(NAV):
            return resp
        if str(who() or "").strip().lower() != OWNER or (req.path or "").rstrip("/") in _OWNER_NOT_ON:
            return resp
        if (resp.direct_passthrough and not _html_file(resp)) or resp.is_streamed:     # S1702: a page from a file is read into text first
            return resp
        html = resp.get_data(as_text=True)
        if 'id="s1694nav"' in html:
            return resp
        new = put(html, OWNER_PILL + nav_js())
        if new is not html:
            resp.set_data(new)
    except Exception:                                               # noqa: BLE001 -- the page exactly as it was
        pass
    return resp


_OWNER_NOT_ON = ("/portal", "/portal/login", "/portal/logout", "/register/login", "/register/logout", "/ledger/login", "/ledger/logout", "/login", "/logout")
_OB, _OF = nav_pair("#fff", "#2A3330", ("Back", "Forward"))
OWNER_PILL = ('<div id="s1694nav" style="position:fixed;left:12px;bottom:12px;z-index:99990;display:flex;gap:6px;align-items:center;background:#161C1A;'
              'border-radius:12px;padding:6px;box-shadow:0 2px 8px rgba(0,0,0,.3);font-family:Inter,system-ui,-apple-system,sans-serif">' + _OB +
              '<a href="' + PORTAL + '" style="' + _NB + 'background:#2A3330;color:#fff">&#8962; Home</a>' + _OF + '</div>'
              '<style>body{padding-bottom:72px!important}@media print{#s1694nav{display:none!important}}</style>'
              '<script>(function(){try{if(window.top!==window.self){var n=document.getElementById("s1694nav");if(n)n.parentNode.removeChild(n);}}catch(e){}})();</script>')


_BACK = ('<a href="' + PORTAL + '" style="display:inline-flex;align-items:center;gap:6px;background:#fff;color:#161C1A;font-weight:800;'
         'font-size:16px;border-radius:8px;padding:9px 14px;min-height:42px;box-sizing:border-box;text-decoration:none">&#8592; Portal</a>')


def _paper(bar, path):
    """Never on paper; on the Vaapsi Desk its own sticky step line sits below the bar, not under it. '' where the bar has always been printed."""
    return "" if not bar.get("paper") else "<style>@media print{#%s{display:none!important}}%s</style>" % (bar["id"], ".steps{top:56px!important}" if path.rstrip("/") == _DESK else "")


def bar_html(bar, page="", path=""):
    look = bar["look"]
    if look == "green_fixed":
        return _green(bar, "Portal home", "15px", "10px 14px", "44px", ("gap:10px;", "6px"), "62px")
    if look == "green_home":
        return _green(bar, "Home", "17px", "10px 20px", "48px", ("", "8px"), "66px")
    if look == "green_sticky":
        return ('<div id="' + bar["id"] + '" style="position:sticky;top:0;z-index:9990;background:#0E6E5C;padding:8px 12px;display:flex;'
                'align-items:center;box-shadow:0 2px 6px rgba(0,0,0,.2);font-family:system-ui,-apple-system,sans-serif">'
                '<a href="' + PORTAL + '" style="display:inline-flex;align-items:center;gap:8px;background:#fff;color:#0E6E5C;font-size:17px;'
                'font-weight:800;border-radius:10px;padding:10px 20px;min-height:48px;box-sizing:border-box;text-decoration:none">'
                '&#8962; Home</a>' + _green_nav(bar) + '</div>' + _paper(bar, path))
    if look == "dark_plain":
        return ('<div id="' + bar["id"] + '" style="position:sticky;top:0;z-index:9990;display:flex;align-items:center;background:#161C1A;'
                'padding:8px 14px;min-height:56px;box-sizing:border-box;font-family:system-ui,-apple-system,sans-serif;gap:8px">' + _back() + '</div>' + _paper(bar, path))
    m = _TITLE.search(page or "")                                   # dark_title: the page's own title beside the way back
    t = (re.sub(r"\s+", " ", m.group(1)).strip()[:60] if m else "").replace("&amp;", "&")
    return ('<div id="' + bar["id"] + '" style="position:sticky;top:0;left:0;right:0;z-index:9990;display:flex;align-items:center;gap:12px;'
            'background:#161C1A;color:#fff;padding:8px 14px;min-height:56px;box-sizing:border-box;font-family:Inter,system-ui,sans-serif">' + _back() +
            '<span style="font-size:15px;font-weight:700;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;flex:1;min-width:0">'
            + esc(t) + '</span><span style="font-size:12px;color:#C9D1CD">' + bar["name"] + '</span></div>' + up_html() + (OWNER_LINKS_OFF if bar.get("owner_links") else "") + _paper(bar, path))


# ------------------------------------------------------------------ S1700_BARS_EVERY_LOGIN (the parent, S804, 27-Dec-2026)
# His word 13:30, "back and forth flow shd be everywhere"; Sanjeevni (S769) and NK (S801) found staff logins with no bar of their own
# (amir, vikky). Any staff login that BARS does not name gets the standard dark bar -- Wapas / Home / Aage and the page's title -- in
# finance, portal and the register; the lab's collectors (vikky) get the lab staff's green bar in finance and the register. Never the
# owner (his pill), never a page with nobody signed in. On S1694's switch: with it off, these logins are as they were (no bar).
_FALLBACK_LAB = ("vikky",)


def _fallback(app, login):
    lg = str(login or "").strip().lower()
    if not lg or lg == OWNER or off(NAV):
        return None
    if lg in _FALLBACK_LAB and app in ("finance", "register"):
        return _LAB if app == "finance" else _REG_LAB
    nm = lg[:1].upper() + lg[1:]
    if app == "finance":
        return dict(look="dark_title", id="s1700bar", off=NAV, name=nm, under=("/finance/",), skip=("/finance/darpan/kal/card",),
                    not_on=("/finance/mine", "/finance/mine/"), files=_FILES, paper=True)
    if app == "portal":
        return dict(look="dark_title", id="s1700bar", off=NAV, name=nm, under=("/portal/",), not_on=("/portal/", "/portal/login", "/portal/logout"))
    if app == "register":
        return dict(look="dark_title", id="s1700bar", off=NAV, name=nm, under=("/",), not_on=_REG, paper=True)
    return None


# ------------------------------------------------------------------ the two hooks
def _here(bar, path):
    if "only" in bar:
        return path.rstrip("/") in bar["only"]
    return path.startswith(bar["under"]) and path not in bar.get("not_on", ()) and not path.startswith(bar.get("skip") or ("\n",))


def _as_text(bar, resp, path):
    """True when the page's text can be read. A file page is turned into text here; anything else sent as a stream is left alone."""
    if resp.direct_passthrough and path.rstrip("/") in bar.get("files", ()):
        resp.direct_passthrough = False
        resp.set_data(resp.get_data())
        resp.headers.pop("ETag", None)
        resp.headers.pop("Last-Modified", None)
        resp.headers["Cache-Control"] = "no-store"
        return True
    if _html_file(resp):                                            # S1702: any HTML page sent straight from a file
        return True
    return not (resp.direct_passthrough or resp.is_streamed)


def _html_file(resp):
    """S1702 (the walk of 28-Dec: /finance/review, /finance/darpan/kal): an HTML page sent straight from a file on disk is read into text
    here so its strip can be put in -- 2 MB at most; never cached by the browser after (no ETag), so the next open carries the strip too."""
    try:
        if not resp.direct_passthrough or resp.mimetype != "text/html" or off(NAV):
            return False
        n = resp.content_length
        if n is not None and n > 2000000:
            return False
        resp.direct_passthrough = False
        resp.set_data(resp.get_data())
        resp.headers.pop("ETag", None)
        resp.headers.pop("Last-Modified", None)
        resp.headers["Cache-Control"] = "no-store"
        return True
    except Exception:                                               # noqa: BLE001 -- the page as it was
        return False


def put(html, piece):
    """`piece` right after <body ...>; a page without one, as it is."""
    i = html.lower().find("<body")
    j = html.find(">", i) if i >= 0 else -1
    return html if j < 0 else html[:j + 1] + piece + html[j + 1:]


def after(resp, req, who, app):
    """The one after_request body: the refusal line (S1618), the way-back bar; on the reception phone alone (S1533) also the name strip above it."""
    resp = refusal(resp, req, app)
    resp = _bar(resp, req, who, app)
    resp = dialogs(resp, req, who)                                  # S1661: the owner's pages answer their pop-ups in the page itself
    return _strip(resp, req, who) if DESK in req.cookies else resp


# ------------------------------------------------------------------ S1618: the refusal log
# One line per answer that refused or failed, in the three apps that load this file (finance, portal, register):
#   refused <date> <time> <app> <METHOD> <path> <status> <the app's own words, numbers of 5+ digits cut to the last 4, at most 120 characters>
#   plain   <date> <time> <app> <METHOD> <path> <status> -      (the framework's bare error page: nobody wrote words for it -- a crash)
#   failed  <date> <time> <app> <METHOD> <path> <status> -      (a 5xx; its traceback is in the service's journal)
#   (S1620: a 5xx whose answer carries the app's own words -- 'busy, press again' -- is written 'refused', with them: it is designed)
#   started <date> <time> <app> <pid>                          (once per worker: from when this app's answers are told)
# The path is request.path: nothing after '?' ever. No request body is read. Switch: /root/finance/_off/S1618. Any fault: nothing written.
REFUSED = os.environ.get("HOME_FRAME_REFUSED", "/root/finance/logs/refused.log")
_SAVES = ("POST", "PUT", "DELETE", "PATCH")
_WORDS = ("error", "message", "said", "msg")
_STARTED = []


def _ist():
    return (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=5, minutes=30)).strftime("%Y-%m-%d %H:%M:%S")


def _mask(v):
    s = re.sub(r"\s+", " ", str(v if v is not None else "")).strip()
    return re.sub(r"\d{5,}", lambda m: "**" + m.group(0)[-4:], s)[:120]


def _say(line):
    try:
        if os.path.getsize(REFUSED) > 2000000:
            os.replace(REFUSED, REFUSED + ".1")
    except OSError:
        pass
    fd = os.open(REFUSED, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
    try:
        os.write(fd, (line + "\n").encode("utf-8", "replace"))
    finally:
        os.close(fd)


def refusal(resp, req, app):
    """S1618: one line for an answer that refused or failed; the answer itself untouched."""
    try:
        if off("S1618"):
            return resp
        if not _STARTED:
            _STARTED.append(1)
            os.makedirs(os.path.dirname(REFUSED), exist_ok=True)
            _say("started %s %s %d" % (_ist(), app, os.getpid()))
        s, m = int(resp.status_code), str(req.method or "").upper()
        if not (s >= 500 or s in (405, 413) or (s in (400, 404) and m in _SAVES)):
            return resp
        path = re.sub(r"\s", "%20", str(req.path or "-").split("?", 1)[0])[:200] or "-"
        what, words = ("failed" if s >= 500 else "plain"), "-"
        mt = "" if resp.direct_passthrough or resp.is_streamed else (resp.mimetype or "")
        if mt == "application/json":
            j = resp.get_json(silent=True)
            if isinstance(j, dict):
                words = next((_mask(j[k]) for k in _WORDS if j.get(k) not in (None, "", False)), "") or "-"
            if s < 500 or words != "-":                                    # S1620: a 5xx WITH the app's own words is designed too (busy)
                what = "refused"
        elif s < 500:
            if mt == "text/html":
                body = resp.get_data()
                if not (len(body) < 1200 and (b"<title>%d " % s) in body[:400]):
                    what, words = "refused", "(a page of its own)"
        _say("%s %s %s %s %s %d %s" % (what, _ist(), app, m or "-", path, s, words))
    except Exception:                                               # noqa: BLE001 -- nothing written, the answer as it was
        pass
    return resp


NAMES = {"shivani": ("Shivani", "#1D5B8C"), "alisha": ("Alisha", "#6A3D8F"), "shavez": ("Shavez", "#0E6E5C"), "ranjit": ("Ranjit", "#8A3F14"), "awdhesh": ("Awdhesh", "#47524D")}


def _strip(resp, req, who):
    """S1533 (S754, 22-Dec-2026): whose name the reception phone is in, and Lock, first thing on every page. strip.js asks the portal every 20 seconds."""
    try:
        if req.method != "GET" or resp.status_code != 200 or resp.mimetype != "text/html" or resp.direct_passthrough or resp.is_streamed or off("S1533"):
            return resp
        lg = who()
        html = resp.get_data(as_text=True) if lg in NAMES and not (req.path or "").startswith("/portal/phone") else ""
        if not html or 'id="s1533strip"' in html:
            return resp
        nm, col = NAMES[lg]
        resp.set_data(put(html, (
            '<div id="s1533strip" data-who="%s" style="position:relative;z-index:9989;display:flex;align-items:center;gap:10px;background:%s;color:#fff;padding:0 10px 0 12px;min-height:56px;'
            'box-sizing:border-box;font-family:Inter,system-ui,sans-serif;text-align:left"><span aria-hidden="true" style="flex:none;width:36px;height:36px;border-radius:50%%;background:#fff;color:%s;'
            'display:flex;align-items:center;justify-content:center;font-size:16px;font-weight:800">%s</span><span style="flex:1;min-width:0;display:flex;flex-direction:column;line-height:1.25">'
            '<b style="font-size:17px;font-weight:800">%s</b><span id="s1533t" style="font-size:12px">phone par</span></span><form method="post" action="/portal/phone/lock" style="margin:0;padding:0;'
            'display:block;width:auto;background:none;border:0"><button type="submit" style="min-height:44px;width:auto;margin:0;padding:0 14px;font:800 15px Inter,system-ui,sans-serif;border:1px solid #fff;border-radius:10px;'
            'background:transparent;color:#fff;cursor:pointer">Lock</button></form></div><style>@media print{#s1533strip{display:none!important}}</style><script src="/portal/phone/strip.js" defer></script>')
            % (lg, col, col, nm[0], nm)))
    except Exception:                                               # noqa: BLE001 -- the page exactly as it was
        pass
    return resp


def _bar(resp, req, who, app):
    """The way-back bar put in after <body>, for a login that has one, on a page where it belongs and has none yet."""
    try:
        if req.method != "GET" or resp.status_code != 200 or resp.mimetype != "text/html":
            return resp
        bar, path = BARS[app].get(who()) or _fallback(app, who()), req.path or ""     # S1700: every staff login has a bar
        if bar is not None and "before" in bar and off(bar["off"]):
            bar = bar["before"]
        if bar is None or not _here(bar, path) or off(bar["off"]) or not _as_text(bar, resp, path):
            return resp
        html = resp.get_data(as_text=True)
        low = html.lower()
        if bar["id"] in html or any(x in html for x in bar.get("there", ())) or any(x in low for x in bar.get("words", ())):
            return resp
        resp.set_data(put(html, bar_html(bar, html, path)))
    except Exception:                                               # noqa: BLE001 -- the page exactly as it was
        pass
    return resp


# ------------------------------------------------------------------ S1661_OWNER_NO_POPUPS (the parent, S788, 26-Dec-2026; his 'start 1' 12:20)
# His Claude-app browser cannot answer the browser's own boxes -- confirm() (yes/no), prompt() (type a word), alert() -- so a button that asks one
# did nothing and said nothing (S1660's Call button was one; ~110 more across finance, portal, the register and the ledger). On HIS pages
# (login manoj, any app that loads this file, and the ledger through dialogs()) one small script answers them inside the page:
#   confirm(): the button turns yellow and a bar at the foot says the question with 'Yes, go ahead' / 'Cancel'; the same button tapped again
#              (after 0.7 s, within 8 s) or 'Yes, go ahead' runs it; 8 s untouched and it goes back. (The house's two taps, S818.)
#   prompt():  the same bar with a text box (the old default in it), OK / Cancel; OK runs the button again with the words typed.
#   alert():   the words in the bar, OK; gone by itself after 12 s.
# A box asked outside a tap (after a server answer) keeps the browser's own. Staff screens are not touched. Switch: /root/finance/_off/S1661.
DIALOG_JS = ('''(function(){if(window.__s1661)return;window.__s1661=1;var NC=window.confirm,NP=window.prompt,A=null,T=0,P=null,bar=null,arm=null;function tgt(){var e=window.event;if(!e)return null;var t=e.currentTarget;if(!t||t===window||t===document||!t.tagName)t=e.target;if(!t||!t.tagName)return null;if(t.tagName==='FORM')return {f:t,s:e.submitter||null,k:t,b:e.submitter||t.querySelector('[type=submit],button:not([type=button])')};var b=t.closest?(t.closest('button,a,input,[onclick]')||t):t;return {f:null,s:null,k:b,b:b};}function calm(){if(arm){arm.style.background=arm.getAttribute('data-s1661bg')||'';arm.style.borderColor=arm.getAttribute('data-s1661bc')||'';arm=null;}}function hide(){if(bar){bar.parentNode&&bar.parentNode.removeChild(bar);bar=null;}calm();}function btn(txt,pri,fn){var x=document.createElement('button');x.type='button';x.textContent=txt;x.style.cssText='min-height:44px;padding:0 16px;border-radius:8px;font:700 15px system-ui,sans-serif;cursor:pointer;'+(pri?'background:#1F5FBF;color:#fff;border:0':'background:#fff;color:#1B1F24;border:1px solid #8A939E');x.addEventListener('click',function(ev){ev.preventDefault();ev.stopPropagation();fn();});return x;}function show(msg,parts){hide();bar=document.createElement('div');bar.id='s1661bar';bar.setAttribute('role','dialog');bar.style.cssText='position:fixed;left:8px;right:8px;bottom:8px;z-index:2147483000;background:#FDF1C7;color:#1B1F24;border:1px solid #8A5A00;border-radius:10px;padding:10px 12px;font:15px/1.4 system-ui,sans-serif;box-shadow:0 2px 10px rgba(0,0,0,.3);display:flex;flex-wrap:wrap;gap:8px;align-items:center';var m=document.createElement('div');m.style.cssText='flex:1 1 100%;white-space:pre-wrap';m.textContent=String(msg==null?'':msg);bar.appendChild(m);for(var i=0;i<parts.length;i++)bar.appendChild(parts[i]);(document.body||document.documentElement).appendChild(bar);return bar;}function mark(b){if(!b||!b.style||!b.setAttribute)return;arm=b;b.setAttribute('data-s1661bg',b.style.background||'');b.setAttribute('data-s1661bc',b.style.borderColor||'');b.style.background='#FDF1C7';b.style.borderColor='#8A5A00';}function again(t){setTimeout(function(){try{if(t.f){if(t.f.requestSubmit){t.f.requestSubmit(t.s||undefined);}else{t.f.submit();}}else if(t.b&&t.b.click){t.b.click();}}catch(e){P=null;}},0);}window.confirm=function(msg){var t=tgt(),now=Date.now(),k=t?t.k:String(msg);if(P&&P.c&&(P.k===k||P.m===String(msg))){P=null;hide();return true;}if(A!==null&&A===k&&now-T>700&&now-T<8000){A=null;hide();return true;}if(!t)return NC.call(window,msg);A=k;T=now;show(msg,[btn('Yes, go ahead',true,function(){P={c:1,k:k,m:String(msg)};A=null;hide();again(t);}),btn('Cancel',false,function(){A=null;hide();})]);mark(t.b);setTimeout(function(){if(A===k&&Date.now()-T>=7900){A=null;hide();}},8000);return false;};window.prompt=function(msg,def){var t=tgt();if(P&&P.p&&P.m===String(msg)){var v=P.v;P=null;hide();return v;}if(!t)return NP.call(window,msg,def);var inp=document.createElement('input');inp.type='text';inp.value=def==null?'':String(def);inp.style.cssText='flex:1 1 220px;min-height:44px;padding:0 10px;border:1px solid #8A939E;border-radius:8px;font:15px system-ui,sans-serif;box-sizing:border-box';var ok=function(){P={p:1,m:String(msg),v:inp.value};hide();again(t);};inp.addEventListener('keydown',function(ev){if(ev.key==='Enter'){ev.preventDefault();ok();}});show(msg,[inp,btn('OK',true,ok),btn('Cancel',false,hide)]);mark(t.b);setTimeout(function(){try{inp.focus();}catch(e){}},0);return null;};window.alert=function(msg){var b=show(msg,[btn('OK',true,hide)]);setTimeout(function(){if(bar===b)hide();},12000);};})();''')


def dialogs(resp, req, who):
    """S1661: the owner's page gains the one script (once) right after <body>; any other login or answer exactly as it was.
    S1694: and the owner's Back / Home / Forward pill (owner_nav), on its own switch."""
    resp = owner_nav(resp, req, who)
    try:
        if req.method != "GET" or resp.status_code != 200 or resp.mimetype != "text/html" or resp.direct_passthrough or resp.is_streamed or off("S1661"):
            return resp
        if str(who() or "").strip().lower() != OWNER:
            return resp
        html = resp.get_data(as_text=True)
        if 'id="s1661dlg"' in html:
            return resp
        new = put(html, '<script id="s1661dlg">' + DIALOG_JS + '</script>')
        if new is not html:
            resp.set_data(new)
    except Exception:                                               # noqa: BLE001 -- the page exactly as it was
        pass
    return resp


def before(req, who, app):
    """Two things ahead of a page: the door a login's screens must hear 'nothing' from (the answer is returned as a dict), and a file page that will
    get a bar is always sent whole -- a 'not modified' answer would show the browser's old copy without it."""
    try:
        path = req.path or ""
        quiet = [b for b in BARS[app].values() if b.get("quiet") == path]
        if quiet and BARS[app].get(who()) in quiet and not off(quiet[0]["off"]):     # (a fallback bar is never quiet)
            return dict(ok=True, open=0, bar=False)
        if req.method == "GET" and path.rstrip("/") in _FILES and path.rstrip("/") in (BARS[app].get(who()) or _fallback(app, who()) or {}).get("files", ()):
            req.environ.pop("HTTP_IF_NONE_MATCH", None)
            req.environ.pop("HTTP_IF_MODIFIED_SINCE", None)
        if req.method == "GET" and "text/html" in (req.headers.get("Accept") or "") and not off(NAV):     # S1702: a page a strip goes on is
            w = str(who() or "").strip().lower()                                                          # always sent whole, never 'not
            if w and (w == OWNER or BARS[app].get(w) or _fallback(app, w)):                               # modified' (the old copy had none)
                req.environ.pop("HTTP_IF_NONE_MATCH", None)
                req.environ.pop("HTTP_IF_MODIFIED_SINCE", None)
    except Exception:                                               # noqa: BLE001
        pass
    return None
