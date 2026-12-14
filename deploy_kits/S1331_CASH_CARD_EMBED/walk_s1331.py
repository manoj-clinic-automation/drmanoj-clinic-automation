#!/usr/bin/env python3
"""walk_s1331.py -- S1331_CASH_CARD_EMBED's walk on a made-up app (no data).
    python3 walk_s1331.py <dir holding bhawna_home.py and owner_console.html> [--home-out FILE]
'RESULT S1331 n/9'. CONTROL: today's files (S1326's bhawna_home.py, S1272's owner_console.html) -> red."""
import os, re, sys, tempfile
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path = [x for x in sys.path if os.path.abspath(x or ".") != _HERE]
D = sys.argv[1]
HOME_OUT = sys.argv[sys.argv.index("--home-out") + 1] if "--home-out" in sys.argv else None
TMP = tempfile.mkdtemp(prefix="w1331_")
os.environ["S1321_OFF"] = os.path.join(TMP, "off")
sys.path.insert(0, D)
RES = []
def ok(n, c, why=""):
    RES.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ("" if c else " -- " + str(why)[:160]))
CARD = "/finance/darpan/kal/card"
try:
    import flask
    import bhawna_home as bh
    assert os.path.dirname(os.path.abspath(bh.__file__)) == os.path.abspath(D)
    app = flask.Flask("w1331")
    def cu():
        return {"user": flask.request.headers.get("X-U", ""), "role": ""}
    def req(*a, **k):
        return cu(), None
    PAGE = "<!doctype html><html><head><title>%s</title></head><body><main>X</main></body></html>"
    @app.route(CARD)
    def card():
        return PAGE % "Sanjeevni cash"
    @app.route("/finance/darpan/kal")
    def kal():
        return PAGE % "Kal ka hisaab"
    @app.route("/finance/petty")
    def petty():
        return PAGE % "Petty"
    bh.init(app, lambda: None, req, cu)
    c = app.test_client()
    g = lambda p, u: c.get(p, headers={"X-U": u})
    r = g("/finance/mine", "bhawna"); h = r.get_data(as_text=True)
    if HOME_OUT:
        open(HOME_OUT, "w", encoding="utf-8").write(h)
    ok("W1 her home embeds the cash card (one frame on " + CARD + ")", r.status_code == 200 and h.count('src="%s"' % CARD) == 1, r.status_code)
    ok("W2 the old Sanjeevni receive line is gone from her home", "id=sdays" not in h and "Sanjeevni cash — receive" not in h)
    ok("W3 a way to Kal ka hisaab stays (shown if the card does not load)", 'id=snjold href="/finance/darpan/kal" hidden' in h)
    ok("W4 no Portal home bar inside the card for her", bh.BAR_ID not in g(CARD, "bhawna").get_data(as_text=True))
    ok("W5 her Kal ka hisaab and petty book still carry the bar",
       bh.BAR_ID in g("/finance/darpan/kal", "bhawna").get_data(as_text=True) and bh.BAR_ID in g("/finance/petty", "bhawna").get_data(as_text=True))
    ok("W6 VERSION S1331", getattr(bh, "VERSION", "") == "S1331", getattr(bh, "VERSION", ""))
except Exception as ex:                                  # noqa: BLE001
    ok("SETUP", False, "%s: %s" % (type(ex).__name__, ex))
try:
    oc = open(os.path.join(D, "owner_console.html"), encoding="utf-8").read()
    ok("W7 his console turns the 'Darpan's cash not marked received' line into the card",
       "S1331RX=/Darpan'?s cash not marked received/i" in oc and "f.src='/finance/darpan/kal/card'" in oc and "return cashLine(l);" in oc)
    ok("W8 the card's height comes only from a same-origin frame of the page", "e.origin!==location.origin" in oc and "contentWindow===e.source" in oc)
    ok("W9 the 2-minute refresh waits while he is typing in the card", "document.activeElement.className==='s1331f'" in oc)
except Exception as ex:                                  # noqa: BLE001
    ok("SETUP2", False, "%s: %s" % (type(ex).__name__, ex))
print("RESULT S1331 %d/%d" % (sum(RES), len(RES)))
