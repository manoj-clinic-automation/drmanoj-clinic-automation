"""make_macro.py <receptionmobile/macros.template.mdr> <out> -- the lab mobile's own macro from the reception mobile's proven one: its own name, ids, doors and key place."""
import json, sys
m = json.load(open(sys.argv[1], encoding="utf-8"))["macroList"][0]
n = [1554000000]
def ids(x):
    if isinstance(x, dict):
        if "m_SIGUID" in x:
            n[0] += 7919
            x["m_SIGUID"] = n[0]
        for v in x.values():
            ids(v)
    elif isinstance(x, list):
        for v in x:
            ids(v)
ids(m)
m.update(m_name="NK WhatsApp", m_GUID=-1554220012226, lastEditedTimestamp=1797955000000)
for v in m["localVariables"]:
    v["m_stringValue"] = ""
A = m["m_actionList"]
h = [a["requestConfig"] for a in A if a["m_classType"] == "HttpRequestAction"]
assert len(h) == 2
h[0].update(urlToOpen="{{HOST}}/finance/api/lab/msg/next?b={battery}")
h[1].update(urlToOpen="{{HOST}}/finance/api/lab/msg/done")
for x in h:
    assert x["headerParams"] == [{"paramName": "X-Phone-Token", "paramValue": "{{PHONE_TOKEN}}"}]
s = json.dumps({"globalVariables": [], "macro": m, "macroExportVersion": 1}, ensure_ascii=False, indent=1)
assert "supplier" not in s and s.count("{{PHONE_TOKEN}}") == 2 and s.count("{{HOST}}") == 2
open(sys.argv[2], "w", encoding="utf-8").write(s)
