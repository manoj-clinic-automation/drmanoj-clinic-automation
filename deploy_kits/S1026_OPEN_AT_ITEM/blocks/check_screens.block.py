

# ================================================================ S1026 (S582, 01-Dec-2026; D1187 -- K5's other half, his words 30-Nov 19:58
# "Check karein should boldly come up, opening directly where it is to be attended, additional to the current flow"): OPEN AT THE ITEM.
# A link with ?go=first (or ?go=kal) to Check karein or to Report baaki opens the page as before and then brings the first item to attend
# into view with a red outline for a few seconds: Check karein -- the selected item (PC list / the phone's X-ray card), else the first
# other card, else the first of "Aur sawaal"; Report baaki -- the first late X-ray row, else the first row; go=kal -- reception's
# "Kal ki X-ray" card first. No patient ID, name or number is ever in the link (the pushes carry it): the page finds the item itself.
# The red bar's button and the pushes now carry ?go=first / ?go=kal. A page with no such item opens exactly as before. A fault anywhere
# here serves the page exactly as before (the hook returns the response untouched).
S1026_GO_PATHS = ("/finance/checks", "/finance/slips/pending")
S1026_GO_WORDS = ("first", "kal")
S1026_TAG = '<script src="/finance/checks/go.js" defer></script>'

S1026_JS = r"""(function(){
if(window.__ckgo)return;window.__ckgo=1;
var q=window.location.search||"",m=/[?&]go=(first|kal)(?:&|$)/.exec(q);if(!m)return;
var p=window.location.pathname.replace(/\/+$/,""),W=m[1],SEL=null,CLK=0,E=null,Y=null;
var CK=[".qi.on",".card.xc",".lc"],RB=["details[open] .lrow.miss","details[open] .lrow"];
function one(L){for(var i=0;i<L.length;i++){var e=document.querySelector(L[i]);if(e){SEL=L[i];return e;}}return null;}
function find(){if(p==="/finance/slips/pending")return one(RB);
 var e=W==="kal"?one([".card.kal"]):null;if(e)return e;e=one(CK);if(e)return e;
 var o=document.querySelector('button.chip[data-f="old"]');if(o&&!CLK&&!document.querySelector("form.ck")){CLK=1;o.click();}
 return one(["form.ck"]);}
function hdr(){var h=document.querySelector("header.hd"),t=8;try{var ps=h?window.getComputedStyle(h).position:"";if(ps==="sticky"||ps==="fixed")t+=h.getBoundingClientRect().height;}catch(x){}return t;}
function put(e){try{if(SEL===".qi.on")e.scrollIntoView({block:"nearest"});
 else if(SEL.indexOf(".lrow")>=0)e.scrollIntoView({block:"center"});
 else window.scrollTo(0,Math.max(0,e.getBoundingClientRect().top+(window.pageYOffset||0)-hdr()));}catch(x){try{e.scrollIntoView();}catch(y){}}
 Y=window.pageYOffset||0;}
function on(e){if(e&&e.style){e.style.outline="3px solid #b42318";e.style.outlineOffset="-3px";}}
function off(e){if(e&&e.style){e.style.outline="";e.style.outlineOffset="";}}
function again(scroll){var e=SEL?document.querySelector(SEL):null;if(!e)return;if(e!==E){off(E);E=e;}on(E);
 if(scroll&&(window.pageYOffset||0)===Y)put(E);}
function clean(){try{var s=q.replace(/([?&])go=(first|kal)(&|$)/,function(x,a,b,c){return c?a:"";}).replace(/[?&]$/,"");
 window.history.replaceState(window.history.state,"",p+s+(window.location.hash||""));}catch(x){}}
var n=0;function go(){var e=find();if(e){E=e;put(e);on(e);clean();
 setTimeout(function(){again(false);},300);setTimeout(function(){again(true);},900);setTimeout(function(){again(false);},1800);
 setTimeout(function(){off(E);},4000);return;}
 if(++n<12)setTimeout(go,150);else clean();}
go();
})();
"""


def _s1026_go_js():
    return Response(S1026_JS, mimetype="application/javascript", headers={"Cache-Control": "no-cache"})


def _s1026_inject(resp):
    """after every response of the app: Check karein / Report baaki asked with ?go=first|kal get one script tag before the last
    </body>. Never raises; anything else is returned untouched."""
    try:
        if request.method != "GET" or resp.status_code != 200 or resp.direct_passthrough or resp.is_streamed:
            return resp
        if (resp.mimetype or "") != "text/html" or resp.headers.get("Content-Encoding"):
            return resp
        if (request.path or "").rstrip("/") not in S1026_GO_PATHS or request.args.get("go") not in S1026_GO_WORDS:
            return resp
        body = resp.get_data()
        if len(body) > 4000000 or b"/finance/checks/go.js" in body:
            return resp
        i = body.rfind(b"</body>")
        if i < 0:
            return resp
        resp.set_data(body[:i] + S1026_TAG.encode("ascii") + body[i:])
    except Exception:                                    # noqa: BLE001
        pass
    return resp


S1026_BAR_FROM = "document.body.insertBefore(b,document.body.firstChild);"
S1026_BAR_TO = ('var af=null;try{var sc=document.querySelector(\'script[src="/finance/checks/bar.js"][data-after]\');'
                'af=sc?document.querySelector(sc.getAttribute("data-after")):null;}catch(x){af=null;}'
                'if(af&&af.parentNode){b.style.zIndex="1";af.parentNode.insertBefore(b,af.nextSibling);}else document.body.insertBefore(b,document.body.firstChild);')
if S1022_JS.count(S1026_BAR_FROM) == 1:                 # S1026: a page may ask for the bar under its own header (data-after);
    S1022_JS = S1022_JS.replace(S1026_BAR_FROM, S1026_BAR_TO)   # every other page exactly as before (no data-after: body's top)

# The words over "Aur sawaal" on Check karein: WhatsApp items and (for reception) X-rays with no photo no longer stand on the staff lists
# (S1028, the same publish), so the list is named without them (the second look of S1028).
S1026_OLDT_FROM = "Baaki sawaal &mdash; pehle jaise (blood report, lab ID, WhatsApp, X-ray file nahi aayi). "
S1026_OLDT_TO = "Baaki sawaal &mdash; pehle jaise. "
if STAFF_PAGE.count(S1026_OLDT_FROM) == 1:
    STAFF_PAGE = STAFF_PAGE.replace(S1026_OLDT_FROM, S1026_OLDT_TO)

_s1026_view_before = _s1022_view


def _s1022_view(d, who, owners, en, off=False, others=0):   # noqa: F811 -- S1026: the bar's button opens at the item
    v = _s1026_view_before(d, who, owners, en, off, others)
    v["go"] = (R.CP if R is not None else "/finance/checks") + "?go=first"
    return v


_s1026_attach_before = attach


def attach(rec):                                         # noqa: F811 -- S1026: everything above first, then the go door and hook
    _s1026_attach_before(rec)
    try:
        rec.bp.add_url_rule(rec.CP + "/go.js", "s1026_go_js", _s1026_go_js)
        rec.bp.after_app_request(_s1026_inject)
    except Exception:                                    # noqa: BLE001 -- without it, everything else as before
        pass
