"""home_foot.py -- S1397_HOME_OUT_AND_BACK (the parent, S717, 15-Dec-2026; his 20:49: "There is no place to log out, and once you go to the old,
there is no way to return back to the new page"). The last line of every new home (Shavez, the lab staff, Dr Bhawna): the old tiles and Log out.
  foot(lang, preview, old): lang 'hi' (the staff's words) or 'en'. Log out is /portal/logout, the one the old tile page has always used; it asks once
  on the same button (no browser box), because a wrong tap would ask for the password again. In the owner's preview the button does nothing.
Standard library only; no data."""
KIT = "S1397_HOME_OUT_AND_BACK"
OUT = "/portal/logout"
W = {"hi": ("Saare tiles", "Log out", "Pakka? Log out karein", "Yeh sirf preview hai"),
     "en": ("All my tiles", "Log out", "Sure? Log out", "Preview only")}
_B = ("display:inline-flex;align-items:center;justify-content:center;min-height:44px;padding:0 18px;border-radius:10px;font-family:inherit;"
      "font-size:14px;font-weight:700;box-sizing:border-box;text-decoration:none;cursor:pointer;")


def foot(lang="hi", preview=False, old="/portal?tiles=1"):
    t, o, sure, pv = W.get(lang, W["en"])
    js = ("(function(){var b=document.getElementById('s1397out'),k=0,h;if(!b)return;b.onclick=function(){"
          + ("b.textContent='%s';clearTimeout(h);h=setTimeout(function(){b.textContent='%s';},2500);" % (pv, o) if preview else
             "if(k){b.disabled=true;location.href='%s';return;}k=1;b.textContent='%s';b.style.background='#B23A2E';b.style.color='#fff';"
             "h=setTimeout(function(){k=0;b.textContent='%s';b.style.background='#fff';b.style.color='#B23A2E';},5000);" % (OUT, sure, o))
          + "};})();")
    return ('<div class=foot id=s1397foot style="display:flex;justify-content:center;gap:12px;flex-wrap:wrap;padding-top:8px">'
            '<a href="' + old + '" style="' + _B + 'background:#fff;border:1px solid #C9D2CC;color:#0E6E5C">' + t + '</a>'
            '<button type=button id=s1397out style="' + _B + 'background:#fff;border:1px solid #B23A2E;color:#B23A2E">' + o + '</button></div>'
            '<script>' + js + '</script>')
