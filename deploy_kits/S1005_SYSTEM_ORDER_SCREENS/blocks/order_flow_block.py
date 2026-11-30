


# ---- S1005_SYSTEM_ORDER_SCREENS (29-Nov-2026, Sanjeevni session 564; K-B2 of S558_KB_DESIGN, D1150) ---------------------------------------
#  His Purchase orders page (/finance/porders -> /finance/porders/flow) gains its TOP section, "System medicine order -- dated dd-mm-yyyy"
#  (order_today.OWNER_HTML: a placeholder and its script, which reads /finance/porders/api/today -- the owner only; any other login the
#  page admits sees nothing of it). It is put in right under the page's top bar, ABOVE everything owner_body draws (S940's four steps
#  included, which porders_s454 wraps around owner_body), by wrapping the page's own view after init; owner_body is not touched.
#  init() also mounts order_today's doors (/finance/porders/api/today, /count, /items, /act). Any fault: the page as before this kit.
import sys as _s1005_sys                                          # noqa: E402 -- this file has no sys of its own
_init_before_s1005 = init
S1005_ANCHOR = 'id="s937sheet"'


def _s1005_insert(html, section):
    """The section right after the top bar's closing </div> (the bar that holds the s937sheet link); unchanged if the bar is not found once."""
    if not section or html.count(S1005_ANCHOR) != 1:
        return html
    i = html.find("</div>", html.index(S1005_ANCHOR))
    if i < 0:
        return html
    i += len("</div>")
    return html[:i] + section + html[i:]


def init(app, auth):                                              # noqa: F811 -- S1005
    rv = _init_before_s1005(app, auth)
    try:
        import order_today                                        # noqa: PLC0415 -- beside this file
        order_today.init(app, auth)
        ep = "order_flow_s920.flow_page"
        vf = app.view_functions.get(ep)
        if vf is None:
            return rv

        def _s1005_flow_page(*a, **k):
            rv = vf(*a, **k)
            try:
                from flask import request                         # noqa: PLC0415
                if request.args.get("rec") == "1" or not isinstance(rv, tuple) or len(rv) < 2 or rv[1] != 200 or not isinstance(rv[0], str):
                    return rv
                return (_s1005_insert(rv[0], order_today.OWNER_HTML),) + tuple(rv[1:])
            except Exception as e:                                # noqa: BLE001 -- the page as before
                print("S1005 owner section failed: %r" % (e,), file=_s1005_sys.stderr)
                return rv
        app.view_functions[ep] = _s1005_flow_page
    except Exception as e:                                        # noqa: BLE001 -- the page's doors as before
        print("S1005 doors not mounted: %r" % (e,), file=_s1005_sys.stderr)
    return rv
# ---- S1005 end --------------------------------------------------------------------------------------------------------------------------
