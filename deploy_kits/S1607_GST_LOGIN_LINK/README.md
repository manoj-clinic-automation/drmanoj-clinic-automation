# S1607_GST_LOGIN_LINK — a GST login link on his GST page (the parent, S767, 25-Dec-2026)

His word 08:12 IST: "A link for gst login also". On https://followup.dr-manoj.in/finance/packs/gst:

* a **GST login ↗** button in the page's top bar, opening https://services.gst.gov.in/services/login in a new tab;
* step 1 of the guide links the same login page (it linked the portal's home page, gst.gov.in, before).

| file | from | to |
|---|---|---|
| /root/finance/gst_draft.py | 106e8b57 (S1606) | see TO_PINS.md5 |

Nothing else changes: no table, door, crontab line or other file. Proof: walk_s1607 (S1606's walk + 3 checks) green on the new file,
red on S1606's (the control); the page driven in a browser at 1366/1920/390 px, open/late/done (72/72); installer rehearsed.

Install: `publish S1607`, or after PUBLISH_ALL.bat:
`cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/S1607_GST_LOGIN_LINK/install_S1607_GST_LOGIN_LINK.sh`
Undo: `bash /root/deploy/repo/deploy_kits/S1607_GST_LOGIN_LINK/install_S1607_GST_LOGIN_LINK.sh --undo`
