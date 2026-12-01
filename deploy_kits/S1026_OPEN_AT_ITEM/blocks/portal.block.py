# ================================================================ S1026 (S582, 01-Dec-2026; D1187 -- K5's other half): THE CHECK KAREIN BAR ON
# THE PORTAL HOME. The finance server's red bar (S1022: "Check karein: N kaam baaki", Kholo ›) now also stands on top of this
# home page: one small script tag before </body> of GET /portal, the same /finance/checks/bar.js and /finance/checks/api/bar on the
# same host (the clinic_sso cookie). Never for the owner's logins (the finance server answers bar:false for them), never when the
# login has no Check karein door, never when records' setting checks.bar = off. Additional: the home itself is not changed. A fault
# here serves the page exactly as before. The sign-in page /portal/login gets only the one line that forgets the last bar.
S1026_PORTAL_TAG = '<script src="/finance/checks/bar.js" data-after=".topbar" defer></script>'
# the sign-in page forgets the last bar this tab kept (bar.js draws it at once from sessionStorage 'ckbar1'): on the shared reception PC the
# next person never sees the one before's bar, not even for a moment.
S1026_LOGIN_TAG = '<script>try{window.sessionStorage.removeItem("ckbar1");}catch(e){}</script>'


@app.after_request
def _s1026_portal_bar(resp):
    try:
        if request.method != "GET" or request.path not in ("/portal", "/portal/", "/portal/login"):
            return resp
        if resp.status_code != 200 or resp.direct_passthrough or resp.is_streamed:
            return resp
        if (resp.mimetype or "") != "text/html" or resp.headers.get("Content-Encoding"):
            return resp
        body = resp.get_data()
        tag = S1026_LOGIN_TAG if request.path == "/portal/login" else S1026_PORTAL_TAG
        if len(body) > 4000000 or b"/finance/checks/bar.js" in body or b"ckbar1" in body:
            return resp
        i = body.rfind(b"</body>")
        if i < 0:
            return resp
        resp.set_data(body[:i] + tag.encode("ascii") + body[i:])
    except Exception:                                    # noqa: BLE001 -- the home is never worth a broken page
        pass
    return resp


