#!/usr/bin/env python3
"""S1005: build the TO files from the FROM files by exact, counted anchors. argv: FROMDIR TODIR BLOCKDIR
FROMDIR holds finance/{order_flow.py,darpan_kal.py,darpan_kal.html,finance_ui/finance_approvals.html,sanjeevni_approvals.py}."""
import os, sys
F, T, B = sys.argv[1], sys.argv[2], sys.argv[3]
rd = lambda p: open(p, encoding="utf-8").read()
def put(rel, s):
    p = os.path.join(T, rel); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "w", encoding="utf-8").write(s)
def rep(s, a, b, name):
    n = s.count(a)
    if n != 1:
        sys.exit("STOP %s: anchor found %d times: %r" % (name, n, a[:80]))
    return s.replace(a, b, 1)
# order_flow.py: append the block
s = rd(os.path.join(F, "finance/order_flow.py"))
put("finance/order_flow.py", s.rstrip("\n") + "\n" + rd(os.path.join(B, "order_flow_block.py")))
# darpan_kal.py: append the block (after the S939 end line, the file's last)
s = rd(os.path.join(F, "finance/darpan_kal.py"))
if not s.rstrip().endswith("# ---- S939 end ---------------------------------------------------------------------------------------------------------------------------"):
    sys.exit("STOP darpan_kal.py: the last line is not S939's end")
put("finance/darpan_kal.py", s.rstrip("\n") + "\n" + rd(os.path.join(B, "darpan_kal_block.py")))
# darpan_kal.html: the css, the hook in d1053Render, the script before load();
s = rd(os.path.join(F, "finance/darpan_kal.html"))
s = rep(s, " /* S939 (D1053): the old-line questions, the final */",
        " /* S1005 (D1150): the system's own order under the Marg list */\n #s1005{margin-top:22px;padding-top:10px;border-top:3px solid #0F5F5F}\n"
        " .btn.arm{background:#b06a12;color:#fff}\n /* S939 (D1053): the old-line questions, the final */", "html css")
s = rep(s, " if(d.sent.length){", " try{h+=s1005Html(j.sysorder);}catch(e){console.error(e);}   /* S1005 (D1150): a fault here never blanks the tab */\n if(d.sent.length){", "html hook")
s = rep(s, "\nload();\n", "\n" + rd(os.path.join(B, "darpan_html_js.txt")).rstrip("\n") + "\nload();\n", "html script")
put("finance/darpan_kal.html", s)
# finance_approvals.html: the Hub's Go to link, first in Orders
s = rd(os.path.join(F, "finance/finance_ui/finance_approvals.html"))
s = rep(s, '<div><div class="gh">Orders</div>\n        <a href="/finance/porders/s454/track">Order tracker</a>',
        '<div><div class="gh">Orders</div>\n        <a href="/finance/porders#today">System medicine order — today</a><!-- S1005 (D1150) -->\n'
        '        <a href="/finance/porders/s454/track">Order tracker</a>', "hub goto")
put("finance/finance_ui/finance_approvals.html", s)
# sanjeevni_approvals.py: the Needs-you line beside order_rules' lines
s = rd(os.path.join(F, "finance/sanjeevni_approvals.py"))
s = rep(s, "            lines.extend(order_rules.needs_you_lines(con))\n        except Exception:  # noqa: BLE001\n            pass\n",
        "            lines.extend(order_rules.needs_you_lines(con))\n        except Exception:  # noqa: BLE001\n            pass\n"
        "        try:                                           # S1005 (D1150): today's system list not final after the remind time\n"
        "            import order_today  # noqa: PLC0415\n"
        "            lines.extend(order_today.needs_you_lines(con))\n"
        "        except Exception:  # noqa: BLE001\n"
        "            pass\n", "needs you")
put("finance/sanjeevni_approvals.py", s)
print("TO built")
