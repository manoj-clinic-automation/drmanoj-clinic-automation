# S1319_TAX_PAID_GUARD — Save as paid once; a not-yet-open instalment needs a second press; undo on the strip

**His report, 07:59 IST 14-Dec:** in the HUF's card a double click on the laptop marked the **15-Mar** instalment paid as well as
**15-Dec**; no "saved" message was seen. **Data already fixed** (S697, 08:0x, from his own login, through the page's own undo door):
`huf:2026:4` (15-Mar) paid mark undone; `huf:2026:3` (15-Dec) stays paid.

**Why it could happen (the likely road; a plain double click sends the same instalment twice):** after a save the page reloads and the HUF card at once shows the NEXT instalment (15-Mar) with its own
"Mark paid"; a second press landed there. And once two instalments were paid, the card showed 15-Jun, so the page offered no
"Undo" for the wrong 15-Mar mark at all.

**The change (income_tax.py d6618c64 → 7e26b62e, six exact pieces, made from the live bytes by `make_s1319.py`):**
1. **Save as paid** greys and reads *Saving…*, then *Saved ✓ — this instalment is marked paid.* shows in the card (scrolled into
   view) for 1.5 s before the page reloads; it cannot be pressed twice; a dropped connection brings the button back with 'Not saved'.
2. **An instalment whose month has not opened yet** (e.g. 15-Mar in December) is saved only on a **second, deliberate press** —
   the first press says *"This is the 15-Mar instalment; it opens on 01-Mar-2027. If you really paid it now, press Save as paid
   again."* (a real advance payment is still possible).
3. **Every "paid ✓" cell of this year's four-date strip carries "undo"** (a last-year or next-year instalment is not shown in the strip) — two taps (*tap again to undo*), no confirm() (his browser
   cannot answer one).
4. VERSION S1294 → S1319. Nothing else changes; no data, no cron.

**The one line (VPS):**

    cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1319_TAX_PAID_GUARD/install_S1319_TAX_PAID_GUARD.sh

`DRY=1` before `bash`: steps 1–3 only. `--undo`: puts back d6618c64 and restarts.

**Proved before placing:** `walk_s1319.py` 10/10 (S1280's own walk 24/24 inside it; the page 200; the button passes itself on all
three cards; 15-Dec saves on one press; 15-Mar refused on the first press with again=true and its words, saved on the second; the
strip's 'undo' on both paid HUF cells; the undo door; the script pieces; VERSION) — CONTROL on today's file 5/10 (red). The new
script passes `node --check`. The installer is S1294's proven one (backup, read back, compile in place, restart, healthz, the page
behind the front gate, the log clean, a dry daily run; any red puts d6618c64 back and restarts).
