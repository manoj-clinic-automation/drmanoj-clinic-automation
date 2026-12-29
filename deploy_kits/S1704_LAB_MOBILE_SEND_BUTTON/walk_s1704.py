#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1704.py -- S1704_LAB_MOBILE_SEND_BUTTON (NK Pathology, session 810, 29-Dec-2026). Proves the lab mobile's macro file:
  usage: walk_s1704.py <file to judge> <was file>     prints WALK n/n, then CONTROL red|green (the was file judged by the same checks)."""
import json
import re
import sys

PLACE = ("{{HOST}}", "{{PHONE_TOKEN}}")
SEND_LABELS = ("Send", "send", "SEND", "Send message", "Send, double tap and hold to schedule", "Send, hold to schedule a message", "भेजें", "भेजिए", "भेजे")
NOT_SEND = ("आपकी रिपोर्ट तैयार है, NK Pathology से ले लें। हम भेज देंगे।", "*Outside range*\nHb *9.1* (low)", "Sender", "Sending…",
            "Resend", "Voice message", "Attach", "Emoji", "Camera", "Message", "Send money", "Send payment", "Sent", "send to", "Send a payment")


def flat(o, p=""):
    if isinstance(o, dict):
        for k, v in o.items():
            yield from flat(v, p + "/" + k)
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from flat(v, p + "/%d" % i)
    else:
        yield p, o


def judge(path, was):
    s, w = open(path, encoding="utf-8").read(), open(was, encoding="utf-8").read()
    res = []
    ok = lambda n, c: res.append((n, bool(c)))        # noqa: E731
    try:
        j = json.loads(s)
    except ValueError:
        return [("parses", False)]
    ok("the file is JSON", True)
    for ph in PLACE:
        ok("placeholder %s kept (%d)" % (ph, w.count(ph)), s.count(ph) == w.count(ph) and w.count(ph) > 0)
    acts = j["macro"]["m_actionList"]
    ui = [a for a in acts if a.get("m_classType") == "UIInteractionAction"]
    ok("one click step", len(ui) == 1)
    cfg = ui[0]["uiInteractionConfiguration"] if ui else {}
    ok("the click is by text content", cfg.get("clickOption") == 1 and cfg.get("type") == "Click" and cfg.get("longClick") is False)
    ok("the click uses a pattern", cfg.get("useRegex") is True)
    pat = cfg.get("textContent") or ""
    try:
        rx = re.compile(pat.replace("(?i)", ""), re.I)
    except re.error:
        rx = None
    ok("the pattern compiles", rx is not None)
    ok("the pattern is anchored", pat.startswith("(?i)^") and pat.endswith("$"))
    for t in SEND_LABELS:
        ok("matches the button name %r" % t, rx is not None and rx.search(t) is not None)
    for t in NOT_SEND:
        ok("does not match %r" % t[:30], rx is not None and rx.search(t) is None)
    kinds = [a.get("m_classType") for a in acts]
    wk = [a.get("m_classType") for a in json.loads(w)["macro"]["m_actionList"]]
    ok("the same steps in the same order", kinds == wk)
    fa, fw = dict(flat(j)), dict(flat(json.loads(w)))
    diff = sorted(k for k in set(fa) | set(fw) if fa.get(k) != fw.get(k))
    want = {"/macro/m_name", "/macro/m_actionList/%d/uiInteractionConfiguration/textContent" % acts.index(ui[0]) if ui else "",
            "/macro/m_actionList/%d/uiInteractionConfiguration/useRegex" % acts.index(ui[0]) if ui else ""}
    pause = [i for i, a in enumerate(acts) if a.get("m_classType") == "PauseAction" and i > 0 and acts[i - 1].get("m_classType") == "OpenWebPageAction"]
    want |= {"/macro/m_actionList/%d/m_delayInSeconds" % i for i in pause}
    ok("only the name, the click's pattern and the wait before it differ (%d)" % len(diff), set(diff) == want)
    ok("the wait after opening WhatsApp is 8 s", bool(pause) and acts[pause[0]].get("m_delayInSeconds") == 8)
    ok("the name says v2", j["macro"].get("m_name") == "NK WhatsApp v2")
    http = [a.get("requestConfig", {}) for a in acts if a.get("m_classType") == "HttpRequestAction"]
    ok("the done call still sends ok:true with the message id", any("msg/done" in (h.get("urlToOpen") or "") and '"ok": true' in (h.get("contentBodyText") or "")
                                                                  and "{lv=msg[id]}" in (h.get("contentBodyText") or "") for h in http))
    return res


if __name__ == "__main__":
    f, was = sys.argv[1], sys.argv[2]
    r = judge(f, was)
    for n, g in r:
        if not g:
            print("RED", n)
    print("WALK %d/%d" % (sum(g for _, g in r), len(r)))
    c = judge(was, was)
    print("CONTROL %s" % ("green" if all(g for _, g in c) else "red"))
