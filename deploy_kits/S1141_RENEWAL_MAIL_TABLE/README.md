# S1141_RENEWAL_MAIL_TABLE — the 08:42 renewals mail as a table (V5)

Scan App, session 637, 06-Dec-2026. V5 of `S624_VEHICLES_RENEWALS_PLAN` — "Morning renewal mail" of the FINAL mock-up v2
(https://claude.ai/artifact/JufALunn6HpgBJJq5Jrqi7).

**What changes:** the Janitor's 08:42 door `GET /renewals/one/api/due` (token) also answers `html`: one table — Status (red "N days
over" / amber "N days") · What (with its last 4) · Expires · Open · Done? — and below it the two addresses
https://followup.dr-manoj.in/scanapp/renewals and https://followup.dr-manoj.in/scanapp/rm/vehicles; no other words. **Open** is the
vehicle's own page when the row names one of the vehicles (rm_vehicle's words, read only), else the Renewals list. **Done ✓** opens that
row's Done box (`/renewals?all=1#s1130x<id>`). The subject, the text, the list and its cadence are unchanged; the text stays the fallback.
The Janitor (`Renewal_Nag.gs`) sends `html` as `htmlBody`: **already placed** by Claude at 17:2x IST 06-Dec in the owner's signed-in
built-in browser — `Renewal_Nag_v6.gs` here (sha256 8d4de7eb…, 8,602 chars; v5 6131d97c… confirmed before; read back after a reload).
One line changed: `MailApp.sendEmail(NAG_TO, d.subject, d.text, d.html ? { htmlBody: d.html } : {})` — before this install `d.html`
is absent and the mail stays text, as before.

**File:** `/root/assetapp/renewals_one.py` 4c8bd090 (S1140) → `0fd49a34` (`TO_PINS.md5`). Two counted edits (`make_s1141.py`):
api_due's answer carries `html=mail_html(db, items)`; the block `block_s1141_renewals.py` (mail_html, the vehicle lookup) before the CLI.

**Proof:** walk 10/10 on the real app (made-up rows), twice; control 7 red on the live file (A0 · N1 · N2 green on both); 3 mutants
killed (escaping, the vehicle link, the Done link); S1130 20/20 · S1131 5/5 · S890 27/28 (its B4, as before) · S1140 18/18 the same
with the kit; rehearsal 11/11 on a made-up root; the live shape draws today's table from a COPY of the live database (counts only).

**One server line:**
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1141kit && \cp -rp /root/deploy/repo/deploy_kits/S1141_RENEWAL_MAIL_TABLE /tmp/s1141kit && bash /tmp/s1141kit/install_S1141_RENEWAL_MAIL_TABLE.sh`

**Undo:** `bash /tmp/s1141kit/undo_s1141.sh` — renewals_one.py back from `renewals_one.py.bak_S1141_4c8bd090`; the mail is text alone again.
