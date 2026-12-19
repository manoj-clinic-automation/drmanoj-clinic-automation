#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_send.py -- S1456_LAB_SEND_WHATSAPP (NK Pathology, session 734, 18-Dec-2026; C5 of his module list, D1522; the drawing QCLs37HnppmLXpRdS7Am15, 'Lab phone, send' and
'What the patient receives'). A message to ONE patient who asked, written by the server, sent from the LAB'S phone: WhatsApp opens there with it, the staff press Send.

  A MODULE  of lab_tools ('send'), given and taken by login on /finance/lab/tools like the others; its button comes on that person's home by itself.
  THE PAGE  /finance/lab/tools/send       the number, what to send, the message as it goes, the lab phone's waiting list, today's list (last four digits only)
  THE SAVES /finance/lab/tools/send/do    preview . add . open . sent . again . drop      /finance/lab/tools/send/list   the two lists
  HIS PAGE  /finance/lab/tools/sent       what went, by whom (two weeks, him and Dr Bhawna); the address, the hours and the map line that patients receive
  THE STORE lab.db's new table lab_send. The whole number is kept for 7 days and then wiped; the last four stay.
  THE PHONE A device is told once that its WhatsApp is the lab's. Only such a device opens WhatsApp; from any other the message waits for the lab phone, so nothing goes from
            a staff member's own number. Nothing is installed, nothing is sent by a machine, never to two people at once.
Every rate, count, fasting word and report time is read from the test master and the Estimate's own pricing (lab_journey_web.bk_price, lab_home_rule). No cost, no patient's name
and no result is ever in a message. Mounted after lab_tools; no other file is changed but lab_door's list. Labmate is never written."""
import datetime as dt
import json
import math
import os
import re
import sys

from flask import jsonify, request

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import lab_home_rule as H                                                  # noqa: E402
import lab_journey as J                                                    # noqa: E402
import lab_journey_web as W                                                # noqa: E402
import lab_look as LK                                                      # noqa: E402
import lab_staff as LS                                                     # noqa: E402
import lab_tools as LT                                                     # noqa: E402

KIT = "S1456_LAB_SEND_WHATSAPP"
SEND, SENT = LT.BASE + "/send", LT.BASE + "/sent"
DO, LIST = SEND + "/do", SEND + "/list"
TOOL = ("send", "WhatsApp", SEND, "A package, rates, an estimate, how to prepare, or the address, sent to one patient from the lab phone. The staff press Send.")
KEEP_DAYS, TWICE_MIN = 7, 10
KINDS = (("pkg", "एक पैकेज", "A package"), ("rates", "कुछ टेस्ट के रेट", "Rates"), ("all", "सभी पैकेज", "All packages"), ("prep", "टेस्ट की तैयारी", "How to prepare"),
         ("loc", "पता और समय", "Address and hours"), ("est", "Estimate", "Estimate"))
PREP = (("fast", "खाली पेट वाली जाँच", "Fasting"), ("mantoux", "Mantoux टेस्ट के बाद", "After a Mantoux test"), ("thin", "PT (INR), APTT से पहले", "Before PT, APTT"))
WORDS = {"address": "G-15-B, रामपुर गार्डन, आनंद आश्रम के पीछे, विकास भवन के सामने, बरेली", "week": "सुबह 8.30 से रात 8.30", "sunday": "सुबह 8.30 से दोपहर 2",
         "map": "https://maps.app.goo.gl/jQ697gJkiruSPiyR9"}                # the lab's own website, its address and its map link, read on 18-Dec-2026; the hours from the drawing
DAYS = ("सोमवार", "मंगलवार", "बुधवार", "गुरुवार", "शुक्रवार", "शनिवार", "रविवार")
SHORT = (("CBC", "CBC"), ("Blood sugar fasting", "खाली पेट शुगर"), ("Blood sugar PP", "खाने के बाद शुगर"), ("KFT", "किडनी"), ("LFT", "लिवर"), ("Lipid profile", "लिपिड"), ("Urine R/M", "यूरिन"),
         ("Thyroid profile (T3 T4 TSH)", "थायरॉइड (T3, T4, TSH)"), ("Free thyroid profile", "थायरॉइड (FT3, FT4, TSH)"))
GROUPS = (("पूरे शरीर की जाँच", r"^(screen|essential|elderly|young adult|pre.?marital)"), ("बुखार के पैकेज", r"^fever"), ("शुगर के पैकेज", r"diabetic"), ("थायरॉइड के पैकेज", r"^thyroid"),
          ("विटामिन और हड्डी के पैकेज", r"^(vitamin|bone)"))
SCHEMA = ("CREATE TABLE IF NOT EXISTS lab_send (id INTEGER PRIMARY KEY AUTOINCREMENT, at TEXT NOT NULL, who TEXT NOT NULL, mobile TEXT, last4 TEXT NOT NULL, kind TEXT NOT NULL, what TEXT, text TEXT NOT NULL, "
          "state TEXT NOT NULL, open_at TEXT, open_by TEXT, done_at TEXT, done_by TEXT)")
COLS = ("id", "at", "who", "mobile", "last4", "kind", "what", "text", "state", "open_at", "open_by", "done_at", "done_by")
esc = LK.esc


# ------------------------------------------------------------------------------------------------------------ the words of a message
def word(k):
    return (LS.setting("lab.send." + k, None) or WORDS[k]).strip()


def phone():
    return re.sub(r"\D", "", LS.setting("lab.phone.shown", "") or "")[-10:]


def sign():
    p = phone()
    return "*NK Pathology*, रामपुर गार्डन, बरेली" + ("\nफ़ोन %s" % p if p else "")


def why(ts=()):
    """The points he passed. With a test that goes outside, or a slow one, in the message, the line that would not be true for it stays out."""
    out, slow = any(t["w"] != "NK" for t in ts), any(t["h"] > 24 for t in ts)
    ls = ["फ़ुल-टाइम MD Pathologist, %d+ साल का अनुभव" % LT.years(), "Microscopy डॉक्टर ख़ुद करती हैं"]
    ls += [] if out else ["जाँच हमारी अपनी लैब में, रास्ते में सैंपल ख़राब होने का जोखिम नहीं"]
    ls += ["बाहर जाने वाले टेस्ट का सैंपल लैब में सही तैयार करके ही भेजते हैं"] + ([] if out or slow else ["रिपोर्ट जल्दी, urgent रिपोर्ट भी"])
    return "*हमारे यहाँ क्यों*\n" + "\n".join("✓ " + x for x in ls)


def hours(h):
    h = float(h or 0)
    return "%g घंटे" % h if h <= 24 else "%d दिन" % math.ceil(h / 24.0)


def short(t):
    return next((w for n, w in SHORT if t["name"].startswith(n)), re.sub(r" \(.*$", "", t["name"]))


def when_lines(ts):
    """The fasting line and the report line of these tests; a test nobody has confirmed is said so, never guessed."""
    bad = [short(t) for t in ts if not t["ok"]]
    out = ["10 से 12 घंटे खाली पेट रहें। पानी पी सकते हैं।"] if any(t["f"] for t in ts) else [] if bad else ["खाली पेट रहना ज़रूरी नहीं"]
    out.append("रिपोर्ट का समय लैब से पूछ लें (%s)" % ", ".join(bad) if bad else "रिपोर्ट: सैंपल के %s बाद" % hours(max([t["h"] for t in ts] or [3])))
    return out


def _master(c):
    import lab_master as LM                                                # noqa: PLC0415
    return LM, LM.master(c)


def packs(M):
    return [p for p in M["packs"] if p["kind"] == "pkg" and p["on"] and p["price"] and p["tests"]]


def home_line(amount, codes):
    v = H.charge(H.rule(), amount, codes)[0]
    return "घर से सैंपल फ़्री, हमारे एरिया में" if not v else "घर से सैंपल %s, हमारे एरिया में" % J.inr(v)


def m_pkg(c, j):
    LM, M = _master(c)
    p = next((p for p in packs(M) if p["key"] == str(j.get("c") or "")), None)
    if p is None:
        raise ValueError("पैकेज चुनें")
    by, n = M["by"], LM.count(p["tests"], M["by"])
    ts = [by[i] for i in p["tests"] if i in by]
    names = p["name"].replace("\u00a0", " ")
    price = "MRP %s, *आपके लिए %s*" % (J.inr(p["mrp"]), J.inr(p["price"])) if p["mrp"] and p["mrp"] > p["price"] else "*रेट %s*" % J.inr(p["price"])
    return names, "\n\n".join(["*%s: कुल %d टेस्ट*\n%s" % (names, n, ", ".join(short(t) for t in ts)), "\n".join([price, home_line(p["price"], ["PKG:" + p["key"]])] + when_lines(ts)), why(ts), sign()])


def m_rates(c, j):
    LM, M = _master(c)
    by, ids = M["by"], []
    for i in (j.get("t") if isinstance(j.get("t"), list) else []):
        if str(i) in by and LT.shown(by[str(i)]) and str(i) not in ids:
            ids.append(str(i))
    if not ids:
        raise ValueError("टेस्ट चुनें")
    if len(ids) > 15:
        raise ValueError("एक बार में 15 टेस्ट तक")
    ts = [by[i] for i in ids]
    tot = sum(t["rate"] for t in ts)
    ls = ["%s: %s" % (re.sub(r" \((?!T|F|Ig|H).*\)$", "", t["name"]), J.inr(t["rate"])) for t in ts] + (["*कुल: %s*" % J.inr(tot)] if len(ts) > 1 else [])
    parts = ["*आपके पूछे टेस्ट*\n" + "\n".join(ls), "\n".join(when_lines(ts))]
    own = set(ids)
    fit = sorted([p for p in packs(M) if len(ids) > 1 and p["price"] < tot and own <= _all(LM, p["tests"])], key=lambda p: p["price"])
    if fit:
        parts.append("ये सब और बाकी टेस्ट साथ में: *%s, %s* (कुल %d टेस्ट)" % (fit[0]["name"].replace("\u00a0", " "), J.inr(fit[0]["price"]), LM.count(fit[0]["tests"], by)))
    return ", ".join(short(t) for t in ts)[:120], "\n\n".join(parts + [why(ts), sign()])


def _all(LM, ids):
    """The tests of a package with what stands inside its panels."""
    out = set(ids)
    for i in ids:
        out |= set(LM.TL.PANELS.get(i) or ())
    return out


def m_all(c, j):
    _LM, M = _master(c)
    ps, ls = packs(M), []
    for nm, rx in GROUPS:
        xs = [p["price"] for p in ps if re.search(rx, p["name"].replace("\u00a0", " "), re.I)]
        if xs:
            ls.append("%s: %s से" % (nm, J.inr(min(xs))))
    if not ls:
        raise ValueError("पैकेज नहीं मिले")
    return "", "\n\n".join(["*NK Pathology के हेल्थ पैकेज*\n" + "\n".join(ls), "कौन सा चाहिए, यहीं लिखकर बताएँ। उसके टेस्ट और रेट भेज देंगे।", why(), sign()])


def open_on(d):
    return word("sunday") if d.weekday() == 6 else word("week")


def m_prep(c, j):
    p = next((x for x in PREP if x[0] == str(j.get("p") or "")), None)
    if p is None:
        raise ValueError("किस टेस्ट की तैयारी?")
    if p[0] == "fast":
        t = "*खाली पेट वाली जाँच की तैयारी*\n• 10 से 12 घंटे कुछ न खाएँ\n• पानी पी सकते हैं"
    elif p[0] == "thin":
        t = "*PT (INR), APTT की जाँच से पहले*\n• खून पतला करने की दवा लेते हैं तो लैब को बताएँ\n• दवा अपने आप बंद न करें, डॉक्टर से पूछें"
    else:
        day, now = str(j.get("d") or "") or J.today(), dt.date.fromisoformat(J.today())
        try:
            d0 = dt.date.fromisoformat(day)
        except ValueError:
            raise ValueError("सुई लगने की तारीख़ चुनें")
        if not now - dt.timedelta(days=2) <= d0 <= now:
            raise ValueError("सुई लगने की तारीख़ आज, कल या परसों की हो")
        d = d0 + dt.timedelta(days=2)
        t = ("*Mantoux टेस्ट के बाद*\nजहाँ सुई लगी है वहाँ:\n• खुजलाएँ नहीं\n• रगड़ें नहीं\n• क्रीम या पट्टी न लगाएँ\n\n*दिखाने आएँ: %s, %s*\n%s के बीच\nदेर होने पर टेस्ट दोबारा लगाना पड़ सकता है।" % (J.dm(d.isoformat()), DAYS[d.weekday()], open_on(d)))
    return p[2], t + "\n\n" + sign()


def m_loc(c, j):
    p = phone()
    return "", "*NK Pathology*\n%s\n\nसोमवार से शनिवार: %s\nरविवार: %s\n\nनक्शा: %s%s" % (word("address"), word("week"), word("sunday"), word("map"), "\nफ़ोन %s" % p if p else "")


def m_est(c, j):
    """The Estimate on the screen, priced again on the server from its own codes."""
    keep, _sub, d, amt, txt, _f = W.bk_price(c, j.get("items") if isinstance(j.get("items"), list) else [], j.get("dp"), j.get("da"))
    try:
        if abs(float(j.get("amt")) - amt) > 0.5:
            raise ValueError("रेट बदल गया। Estimate फिर से खोलें।")
    except TypeError:
        pass
    its = dict((x["c"], x) for x in W.est_model(c)[0])
    xs = [its[k["c"]] for k in keep]
    slot, name = str(j.get("slot") or "now"), H.clean(j.get("place"))
    day = W._bk_day(slot, str(j.get("date") or ""))
    tm = re.sub(r"[^\w\u0900-\u097F .:,-]", "", H.clean(j.get("time")))[:30]
    ls, pay = ["%s: %s" % (nice(x), J.inr(x["r"])) for x in xs] + (["Discount%s: −%s" % (" " + txt if "%" in txt else "", J.inr(d))] if d else []), amt
    if slot == "home":
        r = H.rule()
        if name and not H.place_of(r, name)[1]:
            ls.append("Home collection: पूछकर बताएँगे")
        else:
            v = H.charge(r, amt, [x["c"] for x in xs])[0]
            pay += v
            ls.append("Home collection: %s" % (J.inr(v) if v else "फ़्री"))
    n = "" if any(x["k"] != "test" for x in xs) else " (%d टेस्ट)" % len(xs)
    bad = []
    for x in xs:
        bad += [y for y in x.get("u") or [] if y not in bad]
    sm = ["सैंपल: %s%s, %s" % ("आज" if slot == "now" else J.dm(day), ", " + tm if tm else "", "घर से" if slot == "home" else "लैब में")]
    sm += ["10 से 12 घंटे खाली पेट रहें। पानी पी सकते हैं।"] if any(x.get("f") for x in xs) else [] if bad else ["खाली पेट रहना ज़रूरी नहीं"]
    sm.append("रिपोर्ट का समय लैब से पूछ लें (%s)" % ", ".join(bad) if bad else "रिपोर्ट: सैंपल के %s बाद" % hours(max(x.get("h") or 3 for x in xs)))
    return J.inr(pay), "\n\n".join(["*आपके टेस्ट का अनुमानित खर्च, %s*\n%s\n*कुल रकम%s: %s*" % (J.dm(J.today()), "\n".join(ls), n, J.inr(pay)), "\n".join(sm) + "\n\nयह अनुमान है, बिल लैब में बनेगा।", sign()])


def nice(x):
    """An item of the Estimate as a patient reads it: not in capitals."""
    n = H.clean(re.sub(r" for (DTH|walk-ins?)", "", (x.get("d") or x["n"]).replace("\u00a0", " "), flags=re.I))      # S1464: the master's name, without the words that are ours alone
    if x["k"] == "package" or not n.isupper():
        return n
    return " ".join(w if len(w) <= 4 or re.search(r"[0-9.&/]", w) else w.capitalize() for w in n.split())


MAKE = {"pkg": m_pkg, "rates": m_rates, "all": m_all, "prep": m_prep, "loc": m_loc, "est": m_est}


def make(c, j):
    k = str(j.get("kind") or "")
    if k not in MAKE:
        raise ValueError("क्या भेजना है?")
    what, text = MAKE[k](c, j)
    return k, what, text


# ------------------------------------------------------------------------------------------------------------ the store
def ensure(c):
    c.execute(SCHEMA)


def rows(c, where, args=()):
    if not J.has(c, "lab_send"):
        return []
    return [dict(zip(COLS, r)) for r in c.execute("SELECT %s FROM lab_send WHERE %s ORDER BY id DESC" % (", ".join(COLS), where), args)]


def wipe(c):
    c.execute("UPDATE lab_send SET mobile=NULL WHERE mobile IS NOT NULL AND at<?", ((dt.date.fromisoformat(J.today()) - dt.timedelta(days=KEEP_DAYS)).isoformat(),))


def kind_word(r, en=False):
    k = next((x for x in KINDS if x[0] == r["kind"]), ("", r["kind"], r["kind"]))
    return (r["what"] if r["kind"] in ("pkg", "prep") and en else "%s %s" % (k[2] if en else k[1], r["what"]) if r["kind"] == "est" else "%s: %s" % ("Rates" if en else "रेट", r["what"]) if r["kind"] == "rates" else
            r["what"] if r["kind"] == "pkg" else k[2] if en else next((p[1] for p in PREP if p[2] == r["what"]), k[1]))


def lists(c):
    t = J.today()
    lo = (dt.date.fromisoformat(t) - dt.timedelta(days=1)).isoformat()
    say = lambda r: {"id": r["id"], "no": r["last4"], "what": kind_word(r), "by": LS.who_name(r["who"]), "at": LK.t12(r["at"]) if r["at"][:10] == t else LK.when(r["at"]), "st": r["state"]}      # noqa: E731
    return {"ok": True, "wait": [say(r) for r in rows(c, "state IN ('wait','open') AND at>=? AND mobile IS NOT NULL", (lo,))][::-1], "done": [say(r) for r in rows(c, "state='sent' AND at>=?", (t,))]}


def do():
    u = LS.user()
    j = request.get_json(silent=True) if request.is_json else None
    bad = lambda t, code=400, **k: (jsonify(dict(k, ok=False, error=t)), code)                          # noqa: E731
    if not isinstance(j, dict):
        return bad("JSON only", 415)
    if not LT.may(u, "send"):
        return bad("ये आपके लिए नहीं", 403)
    a = str(j.get("a") or "")
    try:
        c = J.con()
    except Exception:                                                      # noqa: BLE001
        return bad("लैब का डेटा अभी नहीं मिला, एक मिनट में फिर करें", 503)
    try:
        if a == "preview":
            return jsonify(ok=True, text=make(c, j)[2])
        ensure(c)
        if a == "add":
            mob = re.sub(r"\D", "", str(j.get("mob") or ""))
            mob = mob[2:] if len(mob) == 12 and mob.startswith("91") else mob[1:] if len(mob) == 11 and mob.startswith("0") else mob
            if not re.fullmatch(r"[6-9]\d{9}", mob):
                return bad("10 अंक का मोबाइल नंबर लिखें")
            if mob == phone():
                return bad("ये लैब का अपना नंबर है। मरीज़ का नंबर लिखें।")
            k, what, text = make(c, j)
            lo = (J.now() - dt.timedelta(minutes=TWICE_MIN)).strftime("%Y-%m-%d %H:%M:%S")
            same = [r for r in rows(c, "mobile=? AND at>=? AND state<>'drop'", (mob, lo)) if r["text"] == text]
            if same and not j.get("again"):
                return bad("यही मैसेज इस नंबर पर अभी लिखा है (%s)।" % LK.t12(same[0]["at"]), 409, twice=1)
            wipe(c)
            c.execute("INSERT INTO lab_send (at, who, mobile, last4, kind, what, text, state) VALUES (?,?,?,?,?,?,?,'wait')", (J.stamp(), u, mob, mob[-4:], k, what, text))
            i = c.execute("SELECT last_insert_rowid()").fetchone()[0]
            c.commit()
            return jsonify(ok=True, id=i)
        r = (rows(c, "id=?", (J.as_int(j.get("id")) or 0,)) or [None])[0]
        if r is None:
            return bad("ये मैसेज नहीं मिला")
        if a == "open":
            if r["state"] not in ("wait", "open") or not r["mobile"]:
                return bad("ये पहले ही भेजा या हटाया जा चुका है", 409, over=1)
            c.execute("UPDATE lab_send SET state='open', open_at=?, open_by=? WHERE id=?", (J.stamp(), u, r["id"]))
            c.commit()
            return jsonify(ok=True, to="91" + r["mobile"], text=r["text"])
        new, frm = {"sent": ("sent", ("open",)), "again": ("wait", ("open",)), "drop": ("drop", ("wait", "open"))}.get(a, (None, ()))
        if new is None:
            return bad("?")
        if r["state"] not in frm:
            return bad("पेज फिर से खोलें", 409, over=1)
        c.execute("UPDATE lab_send SET state=?, done_at=?, done_by=? WHERE id=?", (new, J.stamp(), u, r["id"]))
        c.commit()
        return jsonify(ok=True)
    except ValueError as ex:
        return bad(str(ex) or "नहीं हुआ")
    finally:
        c.close()


def the_list():
    if not LT.may(LS.user(), "send"):
        return jsonify(ok=False), 403
    try:
        c = J.con()
    except Exception:                                                      # noqa: BLE001
        return jsonify(ok=False), 503
    try:
        r = jsonify(lists(c))
        r.headers["Cache-Control"] = "no-store"
        return r
    finally:
        c.close()


# ------------------------------------------------------------------------------------------------------------ the page of the staff
CSS = ("[hidden]{display:none!important}.wap{background:#E9F7E4;border:1px solid #BFDDB4;border-radius:10px;padding:12px;white-space:pre-wrap;font-size:15px;line-height:1.55;color:#101C19;overflow-wrap:anywhere}.ksel{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}"
       ".ksel .kbt,.chs .kbt{min-height:48px}.kbt.on{background:#0B5F5F!important;color:#fff!important}.chs{display:flex;flex-wrap:wrap;gap:8px}.num{font-size:22px!important;font-weight:800;letter-spacing:1px;width:100%}.snd{min-height:56px!important;font-size:18px!important;width:100%}"
       ".cd.lph{display:flex;flex-direction:row;gap:12px;align-items:center;font-size:15px;line-height:1.45}.lph input{width:24px;height:24px;flex:none}.wrow{border-top:1px solid #C5D2CD;padding:10px 0}.wrow:first-child{border-top:0}.wrow b{font-size:16px}")
# one script for this page and the Estimate: the lab phone's mark, WhatsApp opened with the message, the three answers after it
CORE = r"""
var WA={dev:function(){try{return localStorage.getItem('nklabwa')==='1'}catch(x){return false}},
 mark:function(on){try{on?localStorage.setItem('nklabwa','1'):localStorage.removeItem('nklabwa')}catch(x){}},
 post:function(b,cb,no){fetch('%DO%',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify(b)}).then(function(r){return r.json()}).then(function(j){j.ok?cb(j):no(j)}).catch(function(){no({error:'नेट नहीं है, फिर से कीजिए'})})},
 phone:/Android|iPhone|iPad/i.test(navigator.userAgent),
 open:function(id,cb,no){var w=WA.phone?null:window.open('','_blank');WA.post({a:'open',id:id},function(j){var u='https://wa.me/'+j.to+'?text='+encodeURIComponent(j.text);
   if(w){w.opener=null;w.location.href=u}else if(WA.phone){location.href='whatsapp://send?phone='+j.to+'&text='+encodeURIComponent(j.text)}cb(u)},function(j){if(w){w.close()}no(j)})},
 add:function(b,cb,no){WA.post(Object.assign({a:'add'},b),cb,function(j){if(j.twice){ask2(j.error+' फिर भी भेजें?','हाँ, भेजें',function(){b.again=1;WA.add(b,cb,no)},'नहीं',function(){no(j)})}else{no(j)}})}};
""".replace("%DO%", DO)
PJS = r"""
var K='pkg',T=[],LINK={},$=function(i){return document.getElementById(i)},seq=0;
function e2(s){return String(s==null?'':s).replace(/[&<>"']/g,function(c){return '&#'+c.charCodeAt(0)+';'})}
function body(){return K==='pkg'?{kind:K,c:$('pk').value}:K==='rates'?{kind:K,t:T}:K==='prep'?{kind:K,p:$('pr').value,d:$('pd').value}:{kind:K}}
function ready(){return K==='pkg'?!!$('pk').value:K==='rates'?T.length>0:true}
function num(){return $('mb').value.replace(/\D/g,'')}
function er(t){$('er').textContent=t||'';$('er').hidden=!t}
function btn(){var d=WA.dev();$('go').textContent=d?'WhatsApp खोलें':'लैब के फ़ोन पर भेजें';$('go').disabled=!(ready()&&num().length>=10)}
function pv(){er('');btn();if(!ready()){$('pv').hidden=true;return}var n=++seq;WA.post(Object.assign({a:'preview'},body()),function(j){if(n!==seq)return;$('pt').innerHTML=e2(j.text).replace(/\*([^*\n]+)\*/g,'<b>$1</b>');$('pv').hidden=false},function(j){if(n!==seq)return;$('pv').hidden=true;er(j.error)})}
function kd(k,el){K=k;[].forEach.call(el.parentNode.children,function(b){b.classList.toggle('on',b===el)});['pkg','rates','prep'].forEach(function(x){$('k_'+x).hidden=x!==k});pv()}
function find(){var q=$('q').value.toLowerCase().trim(),h='';if(q.length>1){var ws=q.split(/\s+/);TS.filter(function(t){var s=(t[1]+' '+t[3]).toLowerCase();return T.indexOf(t[0])<0&&ws.every(function(w){return s.indexOf(w)>=0})}).slice(0,8).forEach(function(t){h+="<button type='button' class='kbt' data-t='"+e2(t[0])+"'>"+e2(t[1])+' '+t[2]+'</button>'});if(!h){h="<span class='kl'>नहीं मिला</span>"}}$('fr').innerHTML=h}
function chips(){$('ch').innerHTML=T.map(function(i){var t=TS.filter(function(x){return x[0]===i})[0];return "<button type='button' class='kbt on' data-x='"+e2(i)+"' aria-label='हटाएँ'>"+e2(t[1])+' '+t[2]+' ✕</button>'}).join('');pv()}
$('fr').addEventListener('click',function(e){var i=e.target.getAttribute('data-t');if(i){T.push(i);$('q').value='';find();chips()}});
$('ch').addEventListener('click',function(e){var i=e.target.getAttribute('data-x');if(i){T.splice(T.indexOf(i),1);chips()}});
function prp(){$('pdw').hidden=$('pr').value!=='mantoux';pv()}
function dev(){var d=WA.dev();$('lp').checked=d;$('lpt').innerHTML=d?'<b>ये लैब का फ़ोन है ✓</b><br>WhatsApp यहीं खुलेगा।':'इस फ़ोन का WhatsApp <b>लैब के नंबर</b> का हो, तभी यहाँ ✓ लगाएँ। अपने फ़ोन पर कभी नहीं।';btn();draw(LAST)}
function mk(el){if(el.checked){el.checked=false;ask2('इस फ़ोन का WhatsApp लैब के नंबर%END% का है?','हाँ',function(){WA.mark(true);dev()},'नहीं');return}WA.mark(false);dev()}
var LAST={wait:[],done:[]};
function draw(d){LAST=d;var h='',me=WA.dev();d.wait.forEach(function(x){var a=LINK[x.id],b='';
  if(x.st==='open'){b="<div class='ku'><button type='button' class='kbt gn' onclick=\"act('sent',"+x.id+",this)\">हाँ, भेज दिया</button><button type='button' class='kbt' onclick=\"act('again',"+x.id+",this)\">नहीं भेजा</button></div>"+(me&&a?"<a class='kbt' style='margin-top:6px' target='_blank' rel='noopener' href='"+e2(a)+"'>WhatsApp नहीं खुला? यहाँ दबाएँ</a>":'')}
  else{b="<div class='ku'>"+(me?"<button type='button' class='kbt gn' onclick='op("+x.id+",this)'>WhatsApp खोलें</button>":'')+"<button type='button' class='kbt' onclick=\"act('drop',"+x.id+",this)\">हटाएँ</button></div>"}
  h+="<div class='wrow'><b>•••• "+e2(x.no)+'</b> '+e2(x.what)+"<div class='kl'>"+(x.st==='open'?'WhatsApp खुला था। भेज दिया?':me?'भेजना बाकी':'लैब के फ़ोन पर भेजना बाकी')+' · '+e2(x.by)+', '+e2(x.at)+'</div>'+b+'</div>'});
 $('wt').innerHTML=h;$('wb').hidden=!h;$('wn').textContent=d.wait.length;
 $('dn').innerHTML=d.done.map(function(x){return "<div class='wrow'><b>•••• "+e2(x.no)+'</b> '+e2(x.what)+" <span style='color:#1B5E38;font-weight:700'>गया ✓</span><div class='kl'>"+e2(x.by)+', '+e2(x.at)+'</div></div>'}).join('')||"<div class='kl'>आज अभी कोई नहीं।</div>"}
function load(){fetch('%LIST%',{credentials:'same-origin',cache:'no-store'}).then(function(r){return r.ok?r.json():null}).then(function(j){if(j&&j.ok)draw(j)}).catch(function(){})}
function act(a,id,el){if(a==='drop'&&!armed(el,'पक्का हटाएँ?'))return;el.disabled=true;WA.post({a:a,id:id},load,function(j){el.disabled=false;alert(j.error);load()})}
function op(id,el){if(el){el.disabled=true}WA.open(id,function(u){LINK[id]=u;load()},function(j){if(el){el.disabled=false}alert(j.error);load()})}
function go(){var b=Object.assign({mob:$('mb').value},body()),g=$('go'),d=WA.dev();g.disabled=true;er('');WA.add(b,function(j){$('ok').hidden=false;$('ok').textContent=d?'WhatsApp में Send दबाएँ, फिर यहाँ “हाँ, भेज दिया” दबाएँ।':'लैब के फ़ोन पर आ गया। वहाँ WhatsApp खोलकर Send दबाना है।';$('mb').value='';btn();if(d){op(j.id)}else{load()}},function(j){btn();er(j.error)})}
document.addEventListener('visibilitychange',function(){if(!document.hidden)load()});setInterval(function(){if(!document.hidden)load()},20000);
dev();load();prp();
(function(){var m=new URLSearchParams(location.search),p=m.get('pkg'),t=m.get('t'),k=m.get('k');if(p){$('pk').value=p;pv()}if(t&&TS.some(function(x){return x[0]===t})){T=[t];chips();k='rates'}if(k){var b=document.querySelector("[data-k='"+k.replace(/[^a-z]/g,'')+"']");if(b)kd(k,b)}})();   // S1458: opened from the Enquiry
"""


def _send(c, u):
    _LM, M = _master(c)
    ps = packs(M)
    ts = [[t["id"], re.sub(r"\s+", " ", t["name"]), J.inr(t["rate"]), "%s %s" % (t["words"] or "", " ".join(n for _k, n in t["lm"]))] for t in M["tests"] if LT.shown(t)]
    kb = "".join("<button type='button' class='kbt%s' data-k='%s' onclick=\"kd('%s',this)\">%s</button>" % (" on" if k == "pkg" else "", k, k, esc(n)) for k, n, _e in KINDS if k != "est")
    if LT.may(u, "estimate"):
        kb += "<a class='kbt' href='%s'>Estimate बनाकर भेजें</a>" % W.EST
    t = J.today()
    lo = (dt.date.fromisoformat(t) - dt.timedelta(days=2)).isoformat()
    p = phone()
    body = ("<label class='cd lph'><input type='checkbox' id='lp' onchange='mk(this)'><span id='lpt'></span></label>"
            "<section class='cd' id='wb' hidden><h2 style='border:0;padding:0;margin:0'>भेजना बाकी · <span id='wn'></span></h2><div id='wt'></div></section>"
            "<div class='cd'><label class='lbl' for='mb'>मरीज़ का मोबाइल</label><input class='in num' id='mb' inputmode='numeric' maxlength='14' autocomplete='off' oninput='btn()'><div class='kl'>सिर्फ़ उसी को भेजें जिसने माँगा है।</div>"
            "<div class='lbl'>क्या भेजना है?</div><div class='ksel'>%s</div>"
            "<div id='k_pkg'><label class='lbl' for='pk'>पैकेज</label><select class='in' id='pk' style='width:100%%;background:#fff' onchange='pv()'><option value=''>चुनें</option>%s</select></div>"
            "<div id='k_rates' hidden><label class='lbl' for='q'>टेस्ट का नाम</label><input class='in' id='q' style='width:100%%' autocomplete='off' placeholder='जैसे vitamin, TSH' oninput='find()'><div class='chs' id='fr' style='margin-top:8px'></div><div class='chs' id='ch' style='margin-top:8px'></div></div>"
            "<div id='k_prep' hidden><label class='lbl' for='pr'>किस टेस्ट की तैयारी?</label><select class='in' id='pr' style='width:100%%;background:#fff' onchange='prp()'>%s</select><div id='pdw' hidden><label class='lbl' for='pd' style='display:block'>सुई कब लगी?</label><input class='in' type='date' id='pd' value='%s' min='%s' max='%s' onchange='pv()'></div></div>"
            "<div id='pv' hidden><div class='lbl'>यह जाएगा</div><div class='wap' id='pt'></div></div><div class='err' id='er' role='alert' hidden></div><button type='button' class='kbt gn snd' id='go' onclick='go()' disabled></button><div class='msg' id='ok' role='status' hidden></div></div>"
            "<section class='cd'><h2 style='border:0;padding:0;margin:0'>आज भेजे गए</h2><div id='dn'></div></section>" % (
                kb, "".join("<option value='%s'>%s, %s</option>" % (esc(p_["key"]), esc(p_["name"]), esc(J.inr(p_["price"]))) for p_ in ps), "".join("<option value='%s'>%s</option>" % (k, esc(n)) for k, n, _e in PREP), t, lo, t))
    js = "var TS=%s;" % json.dumps(ts, ensure_ascii=False).replace("<", "\\u003c") + CORE + PJS.replace("%LIST%", LIST).replace("%END%", " (••%s)" % p[-4:] if p else "")
    r = W.shell("WhatsApp — NK Pathology", LS.header("मरीज़ को भेजें · WhatsApp") + "<div class='bd'>%s%s</div><script>%s</script>" % (LT.links(u, "send"), body, js))
    r.set_data(r.get_data(as_text=True).replace("</style>", CSS + "</style>", 1))
    return r


# ------------------------------------------------------------------------------------------------------------ the Estimate: one line more
EST = r"""
(function(){var b=document.querySelector("button[onclick='slip()']");if(!b)return;var d=document.createElement('div');d.innerHTML="<div class='lbl'>WhatsApp पर भेजें</div><div class='row'><input class='in' id='wam' inputmode='numeric' maxlength='14' placeholder='मरीज़ का मोबाइल' aria-label='मरीज़ का मोबाइल' style='flex:1;min-width:150px'><button type='button' class='bt' id='wag'></button></div><div class='err' id='wae' style='display:none'></div><div class='msg' id='wao' style='display:none'></div>";
 b.parentNode.parentNode.insertBefore(d,b.parentNode);var $=function(i){return document.getElementById(i)};function say(i,t){$(i).style.display=t?'block':'none';$(i).textContent=t||''}
 $('wag').textContent=WA.dev()?'WhatsApp खोलें':'लैब के फ़ोन पर भेजें';var m=$('bkm');if(m){m.addEventListener('change',function(){if(!$('wam').value){$('wam').value=m.value}})}
 $('wag').onclick=function(){var el=this,c=calc(),p=$('wpl'),pl=p?(p.value==='*'?$('wpo').value:p.value):'';say('wae');say('wao');if(!CART.length)return;el.disabled=true;
  WA.add({kind:'est',items:CART.map(function(i){return IT[i].c}),dp:DISC,da:DAMT,amt:c.base==null?c.amt:c.base,slot:WHEN,date:v('wdt'),time:WHEN==='home'?v('wtm'):'',place:WHEN==='home'?pl:'',mob:$('wam').value},function(j){el.disabled=false;$('wam').value='';
   var o=$('wao');o.style.display='block';o.innerHTML=(WA.dev()?'WhatsApp में Send दबाएँ, फिर ':'लैब के फ़ोन पर आ गया। वहाँ Send दबाना है। ')+(WA.dev()?"<a href='%SEND%'>WhatsApp के पेज</a> पर “हाँ, भेज दिया” दबाएँ।":"<a href='%SEND%'>WhatsApp का पेज</a>");if(WA.dev()){WA.open(j.id,function(){},function(x){say('wae',x.error)})}},function(j){el.disabled=false;say('wae',j.error)})}})();
""".replace("%SEND%", SEND)


def _w_estimate(fn):
    def w(*a, **k):
        r = fn(*a, **k)
        try:
            if getattr(r, "status_code", 0) == 200 and LT.may(LS.user(), "send"):
                h = r.get_data(as_text=True)
                i = h.rfind("</body>")
                if i > 0:
                    r.set_data(h[:i] + "<script>%s%s</script>" % (CORE, EST) + h[i:])
        except Exception:                                                  # noqa: BLE001 -- the Estimate never falls with this
            pass
        return r
    w.__name__ = getattr(fn, "__name__", "w")
    return w


def _wrap(state):
    vf = state.app.view_functions
    for ep, fn in list(vf.items()):
        if ep.rsplit(".", 1)[-1] == "s1297_estimate" and not getattr(fn, "_s1456", False):
            vf[ep] = _w_estimate(fn)
            vf[ep]._s1456 = True


# ------------------------------------------------------------------------------------------------------------ his page and Dr Bhawna's
FIELDS = (("address", "Address", 160), ("week", "Hours, Monday to Saturday", 60), ("sunday", "Hours, Sunday", 60), ("map", "Map link", 200))


def _sent(c, u):
    lo = (dt.date.fromisoformat(J.today()) - dt.timedelta(days=14)).isoformat()
    xs, n = rows(c, "at>=? AND state<>'drop'", (lo,)), {}
    st = {"sent": ("Sent", "G"), "open": ("WhatsApp opened, not confirmed", "A"), "wait": ("Not sent yet", "A")}
    for r in xs:
        if r["state"] == "sent":
            n[r["who"]] = n.get(r["who"], 0) + 1
    body = "<div class='cd'><b>Sent in the last two weeks: %d</b><div class='kl'>%s</div></div>" % (
        sum(n.values()), esc(", ".join("%s %d" % (LS.who_name(k), v) for k, v in sorted(n.items(), key=lambda x: -x[1]))) if n else "Nothing has been sent yet.")
    if xs:
        body += LK.box([LK.row("•••• %s" % r["last4"], kind_word(r, True), "%s, %s" % (LS.who_name(r["who"]), LK.when(r["at"])), right=LK.chip(*st[r["state"]])) for r in xs[:60]])
    body += "<div class='cd'><h2 style='border:0;padding:0'>What patients receive</h2><div class='kl'>These lines go as they stand, so they are kept in the patients’ language. Empty puts the first words back.</div>%s</div>" % "".join(
        "<label class='lbl' for='f_%s'>%s</label><input class='in' id='f_%s' maxlength='%d' style='width:100%%' value='%s' onchange=\"setw('%s',this)\">" % (k, esc(t), k, m, esc(word(k)), k) for k, t, m in FIELDS)
    body += ("<script>function setw(k,el){fetch('%s',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify({k:k,v:el.value})}).then(function(r){return r.json()}).then(function(j){if(j.ok){el.value=j.v;say2('Saved')}else{alert(j.error||'Not saved.')}})"
             ".catch(function(){alert('Not saved: no connection. Please try again.')})}</script>" % (SENT + "/set"))
    return LT.dpage("Messages", "sent", u, body, len(H.waiting(c)))


def setw():
    u = LS.user()
    j = request.get_json(silent=True) if request.is_json else None
    if not isinstance(j, dict):
        return jsonify(ok=False, error="JSON only"), 415
    if not LT.may_set(u):
        return jsonify(ok=False, error="This is not for this login."), 403
    f = next((x for x in FIELDS if x[0] == j.get("k")), None)
    v = H.clean(j.get("v"))
    if f is None or len(v) > f[2]:
        return jsonify(ok=False, error="Unknown." if f is None else "Too long."), 400
    if f[0] == "map" and v and not re.fullmatch(r"https://(maps\.app\.goo\.gl|www\.google\.com|goo\.gl|maps\.google\.com)/[^\s\"'<>]+", v):
        return jsonify(ok=False, error="Please paste the link that Google Maps gives under Share."), 400
    try:
        c = J.con()
    except Exception:                                                      # noqa: BLE001
        return jsonify(ok=False, error="The lab's data could not be opened just now."), 503
    try:
        LT.keep(c, "lab.send." + f[0], v, u)
    except ValueError as ex:
        return jsonify(ok=False, error=str(ex)), 400
    finally:
        c.close()
    return jsonify(ok=True, v=word(f[0]))


def attach(bp, fin_db_getter=None):
    """Called by lab_door.py, after lab_tools."""
    if LS._fin_db is None and fin_db_getter is not None:
        LS._fin_db = fin_db_getter
    if TOOL not in LT.TOOLS:
        LT.TOOLS += (TOOL,)
        LT.TABS += (("sent", "Messages", SENT),)
        W.MODULES_VERSION += 1
    bp.add_url_rule(SEND, "s1456_send", LT.frame(_send, "WhatsApp", lambda u: LT.may(u, "send")))
    bp.add_url_rule(DO, "s1456_do", do, methods=["POST"])
    bp.add_url_rule(LIST, "s1456_list", the_list)
    bp.add_url_rule(SENT, "s1456_sent", LT.frame(_sent, "Messages", LT.may_set, "en"))
    bp.add_url_rule(SENT + "/set", "s1456_set", setw, methods=["POST"])
    bp.record(_wrap)
    return bp
