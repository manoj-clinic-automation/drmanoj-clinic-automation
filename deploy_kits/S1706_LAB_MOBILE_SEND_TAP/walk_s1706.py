#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1706.py -- S1706_LAB_MOBILE_SEND_TAP (NK Pathology, session 810, 29-Dec-2026). Proves the lab mobile's macro file v3:
  usage: walk_s1706.py <file to judge> <was file (v2)>     prints WALK n/n, then CONTROL red|green (the was file judged by the same checks)."""
import json
import sys


def judge(path, was):
    s, w = open(path, encoding="utf-8").read(), open(was, encoding="utf-8").read()
    res = []
    ok = lambda n, c: res.append((n, bool(c)))        # noqa: E731
    try:
        j, jw = json.loads(s), json.loads(w)
    except ValueError:
        return [("parses", False)]
    ok("the file is JSON", True)
    for ph in ("{{HOST}}", "{{PHONE_TOKEN}}"):
        ok("placeholder %s kept" % ph, s.count(ph) == w.count(ph) > 0)
    A, B = j["macro"]["m_actionList"], jw["macro"]["m_actionList"]
    kinds = [a["m_classType"] for a in A]
    ui = [i for i, k in enumerate(kinds) if k == "UIInteractionAction"]
    ok("three press steps (the name, then two taps)", len(ui) == 3)
    if len(ui) != 3:
        return res
    t0, t1, t2 = (A[i]["uiInteractionConfiguration"] for i in ui)
    ok("the first press is v2's by name, unchanged", t0 == B[[b["m_classType"] for b in B].index("UIInteractionAction")]["uiInteractionConfiguration"])
    for n, t, y in (("first", t1, 94), ("second", t2, 91)):
        ok("the %s tap is a short tap by place" % n, t.get("clickOption") == 2 and t.get("type") == "Click" and t.get("longClick") is False)
        ok("the %s tap is in percent of the screen" % n, t.get("xyPercentages") is True)
        ok("the %s tap is at the send button's column (91 %%)" % n, t.get("xyPoint", {}).get("x") == 91)
        ok("the %s tap is at height %d %%" % (n, y), t.get("xyPoint", {}).get("y") == y)
        ok("the %s tap is right of the typing box (x > 85 %%)" % n, t.get("xyPoint", {}).get("x", 0) > 85)
    ok("a 1 s wait before each tap", all(kinds[i - 1] == "PauseAction" and A[i - 1]["m_delayInSeconds"] == 1 for i in ui[1:]))
    ok("the taps sit between the name press and the 3 s wait", ui == [7, 9, 11] and kinds[12] == "PauseAction" and A[12]["m_delayInSeconds"] == 3)
    ok("the done call follows, inside the if", kinds[13] == "HttpRequestAction" and "msg/done" in A[13]["requestConfig"]["urlToOpen"] and kinds[-1] == "EndIfAction")
    rest = [a for i, a in enumerate(A) if i not in (8, 9, 10, 11)]
    ok("every other step exactly as v2", rest == B)
    sig = [a["m_SIGUID"] for a in A]
    ok("every step has its own id", len(set(sig)) == len(sig))
    ok("the name says v3", j["macro"]["m_name"] == "NK WhatsApp v3")
    ok("nothing else in the macro changed", {k: v for k, v in j["macro"].items() if k not in ("m_actionList", "m_name")} == {k: v for k, v in jw["macro"].items() if k not in ("m_actionList", "m_name")})
    return res


if __name__ == "__main__":
    r = judge(sys.argv[1], sys.argv[2])
    for n, g in r:
        if not g:
            print("RED", n)
    print("WALK %d/%d" % (sum(g for _, g in r), len(r)))
    c = judge(sys.argv[2], sys.argv[2])
    print("CONTROL %s" % ("green" if c and all(g for _, g in c) else "red"))
