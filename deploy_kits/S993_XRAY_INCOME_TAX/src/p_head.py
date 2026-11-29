# ============================================================================================ the header drawn over every tab
# S992 (D1133, his rulings 09:58-12:00 29-Nov): one white header card -- Portal a solid accent pill, an X-ray icon tile, the tabs a
# segmented control with an inline stroke icon each; the page 1440 px wide on every tab (framed tabs too: 'html body' outranks the
# shell's 'body'); the ground #eef2f6. The film log, the X-ray list and the prices sheet keep their bodies byte-equal below it.
_ICON = {
    "back": '<path d="M15 18l-6-6 6-6"></path>',
    "next": '<path d="M9 18l6-6-6-6"></path>',
    "down": '<path d="M6 9l6 6 6-6"></path>',
    "xray": '<path d="M4 8V5a1 1 0 0 1 1-1h3M16 4h3a1 1 0 0 1 1 1v3M20 16v3a1 1 0 0 1-1 1h-3M8 20H5a1 1 0 0 1-1-1v-3"></path>'
            '<path d="M12 7v10M9 9.5h6M9 12h6M9 14.5h6"></path>',
    "today": '<circle cx="12" cy="12" r="4"></circle><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2'
             'M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"></path>',
    "film": '<rect x="3" y="4" width="18" height="16" rx="2"></rect><path d="M7 4v16M17 4v16M3 9h4M3 15h4M17 9h4M17 15h4"></path>',
    "film2": '<rect x="3" y="4" width="18" height="16" rx="2"></rect><path d="M7 4v16M17 4v16"></path>',
    "list": '<path d="M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01"></path>',
    "costs": '<path d="M6 4h12M6 9h12M9 4c4 0 6 2 6 5s-2 5-6 5H6l8 7"></path>',
    "prices": '<path d="M20.6 13.4l-7.2 7.2a2 2 0 0 1-2.8 0L3 13V3h10l7.6 7.6a2 2 0 0 1 0 2.8z"></path>'
              '<circle cx="7.5" cy="7.5" r="1.5"></circle>',
    "cal": '<rect x="3" y="5" width="18" height="16" rx="2"></rect><path d="M16 3v4M8 3v4M3 11h18"></path>',
    "warn": '<path d="M10.3 3.9L1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z"></path><path d="M12 9v4M12 17h.01"></path>',
    "trend": '<path d="M3 17l6-6 4 4 8-8"></path><path d="M14 7h7v7"></path>',
    "send": '<path d="M22 2L11 13M22 2l-7 20-4-9-9-4 20-7z"></path>',
    "tick": '<path d="M20 6L9 17l-5-5"></path>',
    "bang": '<path d="M12 8v5M12 16h.01"></path>',
    "sliders": '<path d="M4 21v-7M4 10V3M12 21v-9M12 8V3M20 21v-5M20 12V3M1 14h6M9 8h6M17 16h6"></path>',
    "plus": '<path d="M3 12h18M12 3v18"></path>',
}
TAB_ICON = {"today": "today", "film": "film", "list": "list", "costs": "costs", "prices": "prices"}


def _svg(name, size=16, sw=2, color="currentColor"):
    return ('<svg width="%d" height="%d" viewBox="0 0 24 24" fill="none" stroke="%s" stroke-width="%s" stroke-linecap="round" '
            'stroke-linejoin="round" aria-hidden="true">%s</svg>' % (size, size, color, sw, _ICON[name]))


_HEAD_CSS = """<style>
html body{max-width:1440px;padding:10px 16px 16px;background:#eef2f6}
.xp-head{background:#fff;border:1px solid #d5dde4;border-radius:12px;box-shadow:0 1px 3px rgba(20,40,60,.08);padding:8px 10px;
 display:flex;flex-wrap:wrap;align-items:center;gap:8px 16px;margin:0 0 12px;font-family:"Segoe UI",system-ui,-apple-system,sans-serif;line-height:1.4}
.xp-head a.xp-back{display:inline-flex;align-items:center;gap:6px;min-height:38px;padding:0 14px 0 10px;background:#14456e;color:#fff;
 border-radius:19px;font-size:15px;font-weight:700;text-decoration:none;box-shadow:0 1px 2px rgba(20,69,110,.35)}
.xp-head a.xp-back:hover{background:#0b2d4a}
.xp-head .xp-ttl{display:flex;align-items:center;gap:10px;flex:1 1 auto}
.xp-head .xp-ic{display:inline-flex;width:36px;height:36px;border-radius:10px;background:#e3edf6;color:#14456e;align-items:center;justify-content:center;flex:none}
.xp-head .xp-h1{font-size:20px;font-weight:800;color:#14456e;line-height:1.1;margin:0}
.xp-head .xp-sub{font-size:12px;color:#3c464e;margin:0}
.xp-head nav{display:flex;flex-wrap:wrap;gap:4px;background:#eef2f6;padding:4px;border-radius:12px}
.xp-head nav a{display:inline-flex;align-items:center;gap:6px;min-height:34px;padding:0 12px;font-size:14px;color:#14181c;text-decoration:none;border-radius:9px}
.xp-head nav a:hover{background:#dde6ee}
.xp-head nav a.on{background:#14456e;color:#fff;font-weight:700}
.xp-head svg{flex:none}
</style>"""


def _head(here, today):
    tabs = "".join("<a class='%s' href='%s?tab=%s%s'%s>%s%s</a>" % ("on" if k == here else "", BASE, k,
                                                                   "&amp;kind=xray" if k == "prices" else "",
                                                                   " aria-current='page'" if k == here else "",
                                                                   _svg(TAB_ICON[k]), label)
                   for k, label in TABS)
    return ("<div class='xp-head'><a class='xp-back' href='/portal'>%sPortal</a>"
            "<div class='xp-ttl'><span class='xp-ic'>%s</span><div><p class='xp-h1'>X-rays</p>"
            "<p class='xp-sub'>Everything about X-rays in one place &middot; %s</p></div></div>"
            "<nav aria-label='X-ray tabs'>%s</nav></div>" % (_svg("back", 18, 2.4), _svg("xray", 22), _esc(_long_day(today)), tabs))


