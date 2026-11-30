#!/usr/bin/env python3
"""make_s1010.py -- builds kit S1010_SYSORDER_FIRST's three TO files from the FROM bytes by exact, counted anchors.
    python3 -B make_s1010.py <FROM dir: order_today.py darpan_kal.py darpan_kal.html> <TO dir> <blocks dir>
A missing or doubled anchor stops it (nothing written)."""
import hashlib, os, sys
FR, TO, BL = sys.argv[1], sys.argv[2], sys.argv[3]
PIN = {"order_today.py": "b371d63314cab36650a8d7c24e28b98d", "darpan_kal.py": "da03bbacd7a2a40ed6ad6bd8c25c2016",
       "darpan_kal.html": "995c42614dd491a314839905e43fb158"}


def rd(p):
    return open(p, encoding="utf-8").read()


def blk(n):
    return rd(os.path.join(BL, n))


def rep(s, old, new, n=1):
    c = s.count(old)
    if c != n:
        sys.exit("make_s1010: anchor found %d times (want %d): %r" % (c, n, old[:90]))
    return s.replace(old, new)


src = {}
for f, h in PIN.items():
    b = open(os.path.join(FR, f), "rb").read()
    if hashlib.md5(b).hexdigest() != h:
        sys.exit("make_s1010: FROM %s is not %s" % (f, h[:8]))
    src[f] = b.decode("utf-8")

# ---------------- order_today.py
s = src["order_today.py"]
s = rep(s, 'KIT = "S1005_SYSTEM_ORDER_SCREENS"\nVERSION = "1.0"\n', 'KIT = "S1010_SYSORDER_FIRST"\nVERSION = "1.1"\n')
s = rep(s, "#  No phone number, no patient detail is read or printed here.\n",
        "#  No phone number, no patient detail is read or printed here.\n"
        "#  S1010_SYSORDER_FIRST (30-Nov-2026, session 567; D1155 b, F-1824, F-1825): his section shows EVERY line in one table (a dealer row\n"
        "#  above its lines; filters All / Changed / Low shelf / Old / Optional; a find box) -- no dealer to open; the order sheet to print\n"
        "#  (sheet_html: GET /finance/porders/today/sheet for him, /finance/darpan/kal/order/sheet on Darpan's tab); an optional line\n"
        "#  nobody ticked now says so (it read 'optional · ticked').\n")
s = rep(s, '''    if l.get("optional"):
        tg = l.get("ticked")
        tags.append(dict(t="opt", text=("ज़रूरी नहीं — %s ने टिक किया" % who_label(con, tg, viewer)) if viewer == "darpan" and isinstance(tg, str)
                         else ("optional · ticked by %s" % who_label(con, tg, viewer)) if isinstance(tg, str) else "optional · ticked"))
''', '''    if l.get("optional"):
        tg = l.get("ticked")
        if not tg:                                               # S1010 (F-1825): an optional line nobody ticked says so
            tags.append(dict(t="opt", text=("ज़रूरी नहीं" if viewer == "darpan" else "optional · not ticked")))
        elif isinstance(tg, str):
            tags.append(dict(t="opt", text=("ज़रूरी नहीं — %s ने टिक किया" % who_label(con, tg, viewer)) if viewer == "darpan"
                             else "optional · ticked by %s" % who_label(con, tg, viewer)))
        else:
            tags.append(dict(t="opt", text=("ज़रूरी नहीं — टिक किया" if viewer == "darpan" else "optional · ticked")))
''')
s = rep(s, "\ndef init(app, auth):\n", "\n" + blk("sheet_py.txt") + "def init(app, auth):\n")
s = rep(s, '''    @bp.route(P + "/healthz")
    def s1005_healthz():
        return jsonify(ok=True, module="order_today", kit=KIT, version=VERSION)
''', '''    @bp.route(P + "/healthz")
    def s1005_healthz():
        return jsonify(ok=True, module="order_today", kit=KIT, version=VERSION, s1010=True)

    @bp.route("/finance/porders/today/sheet")
    def s1010_sheet():
        u, con, err = _gate()
        if err:
            return err
        from flask import Response                                # noqa: PLC0415
        try:
            return Response(sheet_html(con, "owner", _who(u)), mimetype="text/html")
        except Exception as e:                                    # noqa: BLE001
            print("S1010 sheet failed: %r" % (e,), file=sys.stderr)
            return Response("<p>The order sheet is not available just now.</p>", status=503, mimetype="text/html")
''')
# his section: CSS, the print icon, the one table, the print links
s = rep(s, "#s1005 .msg{color:#9A2A1E;font-size:12.5px;font-weight:600}\n</style>",
        "#s1005 .msg{color:#9A2A1E;font-size:12.5px;font-weight:600}\n"
        "#s1005 tr.gr td{background:#F6F5F1;border-bottom:1px solid #D7DBDF;padding:7px 8px}\n"
        "#s1005 .flt{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin:0 0 8px}\n"
        "#s1005 .fc{min-height:32px;padding:0 12px;border:1px solid #C9CDD1;border-radius:16px;background:#fff;font:inherit;font-size:12.5px;cursor:pointer}\n"
        "#s1005 .fc.on{background:#0F5F5F;border-color:#0F5F5F;color:#fff}\n"
        "#s1005 .fq{margin-left:auto;min-height:32px;padding:0 10px;border:1px solid #C9CDD1;border-radius:8px;font:inherit;width:230px;max-width:100%}\n"
        "#s1005 .tw{background:#fff;border:1px solid #D7DBDF;border-radius:10px;overflow:auto;margin-bottom:8px}\n"
        "#s1005 .bw{display:inline-flex;align-items:center;gap:6px;min-height:38px;padding:0 14px;border:1px solid #C9CDD1;border-radius:19px;background:#fff;color:#1F2328;font:inherit;font-weight:600;text-decoration:none}\n"
        "</style>")
s = rep(s, " plus:'<svg width=\"13\"",
        " print:'<svg width=\"16\" height=\"16\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"#1F2328\" stroke-width=\"2\" stroke-linecap=\"round\" stroke-linejoin=\"round\" aria-hidden=\"true\"><path d=\"M6 9V3h12v6\"></path><rect x=\"4\" y=\"9\" width=\"16\" height=\"8\" rx=\"2\"></rect><path d=\"M7 14h10v7H7z\"></path></svg>',\n"
        " plus:'<svg width=\"13\"")
s = rep(s, "function block(b,can){var sn=b.supplier_norm;", blk("owner_js.txt") + "function block(b,can){var sn=b.supplier_norm;")
s = rep(s, ' var left=j.suppliers.map(function(b){return block(b,can);}).join("");\n', " var left=allTable(j,can);   /* S1010: every line in one table */\n")
PRINT = "'<a class=\"bw\" href=\"/finance/porders/today/sheet\" target=\"_blank\" rel=\"noopener\">'+IC.print+'Print order sheet</a>'"
s = rep(s, "' Not final — Darpan or you</span>'+\n  (can?'<button class=\"bp\" data-lab=\"Tap again to make final\"",
        "' Not final — Darpan or you</span>'+" + PRINT + "+\n  (can?'<button class=\"bp\" data-lab=\"Tap again to make final\"")
s = rep(s, "(f.snapshot||[]).map(snapBlock).join(\"\")+cmpFold(j.cmp)+'</div></details>'; return;}",
        "(f.snapshot||[]).map(snapBlock).join(\"\")+cmpFold(j.cmp)+'</div></details><div style=\"margin:6px 0\">'+" + PRINT + "+'</div>'; return;}")
open(os.path.join(TO, "order_today.py"), "w", encoding="utf-8").write(s)

# ---------------- darpan_kal.py: the sheet door on Darpan's tab
s = src["darpan_kal.py"]
if not s.endswith("\n"):
    sys.exit("make_s1010: darpan_kal.py has no final newline")
s += '''

# ---- S1010_SYSORDER_FIRST (30-Nov-2026, Sanjeevni session 567; D1155 b, F-1824) ---------------------------------------------------
#  GET /finance/darpan/kal/order/sheet -- the system's order of the day as an A4 order sheet in Hindi (order_today.sheet_html), printed
#  from the tab: a tick and a "change to" column per line; the changes go in on the screen afterwards. Staff and the owner; read only.
#  Off or any fault: a one-line page -- nothing else on the tab changes.
@bp.route("/finance/darpan/kal/order/sheet")
def page_s1010_sheet():
    from flask import Response                                    # noqa: PLC0415
    u, con, who, err = _auth()
    if err:
        return err
    if who[0] not in ("staff", "owner"):
        return jsonify(ok=False, error="not_permitted"), 403
    try:
        import order_today                                        # noqa: PLC0415 -- beside this file
        if not order_today.on(con):
            return Response("<p>सिस्टम सूची अभी बंद है।</p>", mimetype="text/html")
        return Response(order_today.sheet_html(con, "darpan", ""), mimetype="text/html")
    except Exception as e:                                       # noqa: BLE001
        print("S1010 sheet failed: %r" % (e,), file=sys.stderr)
        return Response("<p>ऑर्डर शीट अभी नहीं खुली — थोड़ी देर में फिर।</p>", status=503, mimetype="text/html")
'''
open(os.path.join(TO, "darpan_kal.py"), "w", encoding="utf-8").write(s)

# ---------------- darpan_kal.html
s = src["darpan_kal.html"]
s = rep(s, " .btn.d53.arm{background:#fff3d6;border-color:#e3a008;color:#6b4500}\n</style>",
        " .btn.d53.arm{background:#fff3d6;border-color:#e3a008;color:#6b4500}\n" + blk("darpan_css.txt") + "</style>")
s = rep(s, " const j=OJ, d=j.d1053;\n let h=sellFirst(j);\n",
        " const j=OJ, d=j.d1053;\n"
        " let S10=\"\";   /* S1010 (F-1824): the system's order FIRST on the tab; the Marg sheet's part folds below it */\n"
        " try{S10=s1005Html(j.sysorder)||\"\";}catch(e){console.error(e);S10=\"\";}\n"
        " const q10=d.old.length+d.raised.length, live10=(d.sheet.present&&!d.final)||q10>0||((d.wrong||[]).length>0);\n"
        " const k10=(d.sheet.at||'')+'|'+q10+'|'+(d.wrong||[]).length+'|'+(d.final?1:0); if(k10!==S10MKEY){S10MKEY=k10;S10MOPEN=null;}   /* new work: the fold opens again */\n"
        " let h=S10+(S10&&live10?'<a class=\"btn s10jump\" href=\"#s1010marg\" onclick=\"S10MOPEN=true;var m=document.getElementById(\\'s1010marg\\');if(m){m.open=true;m.scrollIntoView();}return false;\">Marg की सूची — आपका काम बाक़ी ↓</a>':'')+sellFirst(j);\n")
FROZ = " if(j.frozen){el(\"order\").innerHTML=h+sec('<span class=\"bad\">दवा का ऑर्डर अभी बंद है</span>'); el(\"obar\").style.display=\"none\"; return;}\n"
s = rep(s, FROZ, FROZ.replace("innerHTML=h+sec(", "innerHTML=sellFirst(j)+sec(") + " const S10at=h.length;\n")   # frozen: as before (no system order)
s = rep(s, " try{h+=s1005Html(j.sysorder);}catch(e){console.error(e);}   /* S1005 (D1150): a fault here never blanks the tab */\n",
        " if(S10){   /* S1010: the Marg sheet's part -- its header, old-medicine decisions, wrong bills, its final, its cards -- in one fold, open while it holds work */\n"
        "  const mp=h.slice(S10at), op=(S10MOPEN===null?live10:S10MOPEN);\n"
        "  h=h.slice(0,S10at)+(mp?'<details class=\"oflow\" id=\"s1010marg\" data-d=\"'+(live10?1:0)+'\"'+(op?' open':'')+' ontoggle=\"if(this.isConnected&&(S10MOPEN!==null||this.open!==(this.dataset.d===\\'1\\')))S10MOPEN=this.open\"><summary><b>Marg की सूची'+(d.sheet.present?' ('+esc(d.sheet.at)+')':'')+'</b> — '+"
        "(live10?'आपका काम बाक़ी':(d.final?'पक्की — रिसेप्शन यही ऑर्डर करेगी':'अभी कोई काम नहीं'))+(q10?' · <span class=\"amber\">पुरानी दवा — आपका फ़ैसला ('+q10+')</span>':'')+'</summary>'+mp+'</details>':'');\n"
        " }\n")
s = rep(s, "function s1005Html(s){\n", blk("darpan_js.txt") + "function s1005Html(s){\n")
s = rep(s, " let h='<div class=\"ohead\" id=\"s1005\"><b>सिस्टम मेडिसिन ऑर्डर — दिनांक '+esc(s.ddmmyyyy)+'</b>",
        " let h='<div class=\"ohead s10card\" id=\"s1005\"><b style=\"font-size:17px\">सिस्टम मेडिसिन ऑर्डर — दिनांक '+esc(s.ddmmyyyy)+'</b>")
s = rep(s, "  (s.switched?'':'<div class=\"muted\">अभी तुलना के लिए — रिसेप्शन ऊपर वाली Marg सूची से ही ऑर्डर करेगी</div>')+'</div>';\n",
        "  (s.switched?'':'<div class=\"muted\">अभी तुलना के लिए — रिसेप्शन नीचे वाली Marg सूची से ही ऑर्डर करेगी</div>')+\n"
        "  '<div class=\"s10bar\"><a class=\"btn\" href=\"/finance/darpan/kal/order/sheet\" target=\"_blank\" rel=\"noopener\"><svg width=\"16\" height=\"16\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"#1c1c1c\" stroke-width=\"2\" stroke-linecap=\"round\" stroke-linejoin=\"round\" aria-hidden=\"true\"><path d=\"M6 9V3h12v6\"></path><rect x=\"4\" y=\"9\" width=\"16\" height=\"8\" rx=\"2\"></rect><path d=\"M7 14h10v7H7z\"></path></svg>ऑर्डर शीट प्रिंट</a>'+\n"
        "  '<span class=\"muted\">कागज़ पर जाँचें, फिर यहीं बदलें — या सीधे स्क्रीन पर काम करें · PC पर यही पेज खोलें, पूरी टेबल दिखेगी</span></div></div>';   /* S1010 */\n")
s = rep(s, " const sn=b.supplier_norm; if(!(sn in S5OPEN)) S5OPEN[sn]=false;\n",
        " const sn=b.supplier_norm; if(!(sn in S5OPEN)) S5OPEN[sn]=true;   /* S1010: every dealer open -- each line is to be looked at */\n")
s = rep(s, "  h+=s.suppliers.map(b=>s5block(b,can)).join(\"\");\n",
        "  h+=(s10wide()?s10table(s,can):s.suppliers.map(b=>s5block(b,can)).join(\"\"));   /* S1010: one table on a PC */\n")
s = rep(s, "  if(can) h+='<span class=\"btn\" style=\"display:block;text-align:center;border-style:dashed;margin:8px 0\" onclick=\"s5addOpen()\">+ दवा जोड़ो (सिस्टम सूची में)</span>';\n",
        "  if(can) h+='<span class=\"btn\" style=\"display:block;text-align:center;border-style:dashed;margin:8px 0\" onclick=\"s5addOpen()\">+ दवा जोड़ो (सिस्टम सूची में)</span>';\n"
        "  if(can) h+='<button class=\"btn primary opk\" style=\"display:block;width:100%;margin:6px 0 14px\" data-lab=\"पक्की? दोबारा दबाइए\" onclick=\\'s5two(this,'+oesc(JSON.stringify({do:\"final\"}))+')\\'>सिस्टम सूची पक्की करो</button>';   /* S1010: also at the end of the list */\n")
open(os.path.join(TO, "darpan_kal.html"), "w", encoding="utf-8").write(s)
for f in PIN:
    print("%s %s" % (hashlib.md5(open(os.path.join(TO, f), "rb").read()).hexdigest(), f))
