# S1377_LAB_BUTTON_QUOTES — NK Pathology, session 709, 15-Dec-2026 (URGENT)

His word 17:35 and the parent's `parent_S715_nk_ok_buttons`: Sukhveer's **OK / Not OK** buttons did nothing.

**Cause (ours):** `lab_journey_web._tid()` puts the bill key in double quotes (`json.dumps`) inside a double-quoted `onclick`, so the browser cuts the handler at `bk:`. Read live 15-Dec 17:3x from Ranjit's login: `/finance/lab/pending` — 32 of 32 handlers dead. The same pattern sits in SRL ko bheja, Reception ko di, Signed / Back (desk), the reception's "di", the balance buttons and `lab_collect._give_btn`.

| what | from | to |
|---|---|---|
| `/root/finance/lab_html_fix.py` | — | NEW. Every text/html answer of the lab blueprint: inside every `on…="…"` attribute outside `<script>`, an inner `"` becomes `&quot;` (what `html.escape(…, quote=True)` gives). The browser decodes it back, so the code run is the code meant. A sound handler stays byte for byte. Switch `/root/labdata/_off/HTML_FIX_OFF`. |
| `/root/finance/lab_door.py` | 1b7fa719 (S1368) | one appended mount block |

`lab_journey_web.py` and `lab_collect.py` are not touched (drift 4). Live-shape proof 17:4x in Ranjit's browser on the real page: the same mending turns 0/32 working handlers into 32/32, the page's visible text unchanged.

Walk `walk_s1377` 8/8 — every handler on every lab page, six logins, compiled (node; else a bracket check) — the old door 1/8; mutants m1–m4 each red; every earlier lab walk green on the new files. Runs before or after S1376. Undo: `undo_s1377.sh`.

One server line (S1377 first, then S1376):
```
cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1377kit /tmp/s1376kit && \cp -rp /root/deploy/repo/deploy_kits/S1377_LAB_BUTTON_QUOTES /tmp/s1377kit && \cp -rp /root/deploy/repo/deploy_kits/S1376_LAB_STAFF_PUSH /tmp/s1376kit && : > /root/deploy/S1377_install.log && (setsid nohup bash -c 'bash /tmp/s1377kit/install_S1377_LAB_BUTTON_QUOTES.sh; bash /tmp/s1376kit/install_S1376_LAB_STAFF_PUSH.sh' >> /root/deploy/S1377_install.log 2>&1 &) ; sleep 2 ; tail -f /root/deploy/S1377_install.log
```
