# S1324_SCANAPP_PORTAL_HOME_BAR — the Portal home bar for Dr Bhawna (Scan App S700, 14-Dec-2026)

The parent's ask (board message `parent_S697_bhawna_home_scanapp`) on his FINAL mock-up M2RCeCApPEmLUaUe96GUxZ (board "Inside any page",
09:28 IST): Dr Bhawna's new portal home opens the Scan App from its "Scan a paper" tile; every Scan App page she lands on carries the fixed
green "Portal home" bar at the top, so she can always get back to her home.

- NEW `/root/assetapp/portal_bar.py` 5a79b4d3 — one after_request hook. Login `bhawna` only; a 200 `text/html` page with a `<body>` only:
  one style block + the bar (house icon, **Portal home** → `/portal/`, "Scan App") + a 64 px spacer, right after `<body>`. The page's own
  BACK bar (`.s440bar`, sticky) moves to 64 px. Every other login, every JSON / file / redirect / error answer: byte for byte as it was.
  Any fault in the hook leaves the page as it was.
- `/root/assetapp/scanapp_home.py` 5351b445 → 609b488f — ONE guarded block in `init()` mounts it, after S1247's. No data step.
  assetapp restarted. No switch (her login only; the undo line is the way back). `scanner_widget.js` NOT touched.
- Same look as Sanjeevni's S1323 (`/finance/darpan/kal`) and the parent's S1321 (her petty book, lab, home); no floating bottom button.

Proof: walk on the real app 12/12 (twice in the installer); control on today's files 5 red as they must (A1, B1–B4); mutants m1–m6 each a
unique red; the earlier kits' walks (S1247, S1296, S1244, S1216) the same today and with the new files; live shape on a copy of the live
database (her home and scan page one bar each; Dr Manoj's none); rehearsal on a made-up root 12/12 (dry · red at 4 · red at 5 · install ·
again · undo · reinstall · undo refused after a later change · wrong FROM · file already there · old traceback ignored · new traceback
stops it). Layout measured on the live scan page: bar 0–64 px, button 44 px, BACK bar 64–120 px, unchanged after a scroll.

One line (VPS):

```
cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1324kit && \cp -rp /root/deploy/repo/deploy_kits/S1324_SCANAPP_PORTAL_HOME_BAR /tmp/s1324kit && bash /tmp/s1324kit/install_S1324_SCANAPP_PORTAL_HOME_BAR.sh
```

Undo: `bash /tmp/s1324kit/undo_s1324.sh` (scanapp_home.py back from `.bak_S1324_5351b445`, portal_bar.py set aside, restart).
