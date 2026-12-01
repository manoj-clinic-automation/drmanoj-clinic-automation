#!/bin/bash
# S1026 mutants: each one change to a copy of to/; the walk must go RED on every one.
cd "$(dirname "$0")"; k=0; n=0
mut() { n=$((n+1)); rm -rf /tmp/m1026; cp -r to /tmp/m1026; python3 - "$1" "$2" "$3" <<'PY'
import sys; f, a, b = sys.argv[1:4]; p = "/tmp/m1026/" + f; s = open(p, encoding="utf-8").read()
assert s.count(a) >= 1, (f, a); open(p, "w", encoding="utf-8").write(s.replace(a, b, 1))
PY
  [ $? = 0 ] || { echo "ANCHOR MISSING $n: $4"; return; }
  r=$(python3 -B walk_s1026.py /tmp/m1026 "$HOME/s582/src" 2>&1 | tail -1); case "$r" in *RED) k=$((k+1)); echo "killed $n: $4";; *) echo "SURVIVED $n: $4 ($r)";; esac; }
mut check_screens.py 'S1026_GO_PATHS = ("/finance/checks", "/finance/slips/pending")' 'S1026_GO_PATHS = ("/finance/checks", "/finance/slips/pending", "/finance/slips/desk")' "go on every page"
mut check_screens.py 'or request.args.get("go") not in S1026_GO_WORDS' '' "go without the word"
mut check_screens.py 'v["go"] = (R.CP if R is not None else "/finance/checks") + "?go=first"' 'pass' "the bar's button as before"
mut check_screens.py 'if len(body) > 4000000 or b"/finance/checks/go.js" in body:' 'if len(body) > 4000000:' "twice"
mut check_screens.py 'if S1022_JS.count(S1026_BAR_FROM) == 1:' 'if False:' "the bar cannot sit under a header"
mut check_screens.py '    except Exception:                                    # noqa: BLE001
        pass
    return resp


S1026_BAR_FROM' '    finally:
        pass
    return resp


S1026_BAR_FROM' "a fault breaks the page"
mut check_screens.py 'if request.method != "GET" or resp.status_code != 200 or resp.direct_passthrough or resp.is_streamed:
            return resp
        if (resp.mimetype or "") != "text/html" or resp.headers.get("Content-Encoding"):
            return resp
        if (request.path' 'if resp.status_code != 200 or resp.direct_passthrough or resp.is_streamed:
            return resp
        if (resp.mimetype or "") != "text/html" or resp.headers.get("Content-Encoding"):
            return resp
        if (request.path' "POST gets the tag"
mut check_screens.py 'rec.bp.add_url_rule(rec.CP + "/go.js", "s1026_go_js", _s1026_go_js)' 'pass' "no go.js door"
mut portal.py 'request.path not in ("/portal", "/portal/", "/portal/login")' 'not request.path.startswith("/portal")' "portal: every page"
mut portal.py 'data-after=".topbar" defer' 'defer' "portal: the bar above its header"
mut portal.py 'tag = S1026_LOGIN_TAG if request.path == "/portal/login" else S1026_PORTAL_TAG' 'tag = S1026_PORTAL_TAG' "the sign-in page keeps the last bar"
mut xray_photo_nudge.py 'URL = "/finance/slips/pending?t=xray&go=first"' 'URL = "/finance/slips/pending?t=xray"' "nudge as before"
mut xray_day_messages.py 'S1026_URL_EVENING if mode == "evening" else S1026_URL_MORNING' 'S1026_URL_MORNING if mode == "evening" else S1026_URL_EVENING' "day messages swapped"
mut xray_day_messages.py 'S1026_URL_MORNING = "/finance/checks?go=kal"' 'S1026_URL_MORNING = "/finance/checks?go=kal&id=1234"' "an ID in the link"
mut owner_console.py 'href="/finance/checks?go=first", link="Check karein")' 'href="/finance/checks", link="Check karein")' "console as before"
rm -rf /tmp/m1026; echo "MUTANTS killed $k of $n"
