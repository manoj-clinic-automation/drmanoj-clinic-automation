# S558 — K-B: the system's medicine order, final by Darpan OR the owner (DESIGN)

His look: mock-up v1 https://claude.ai/artifact/4uZBGtGtmWGSokxCptE2kk (29-Nov 16:10-17:11 IST; his notes: the shelf
line names the scanned bills not yet in Marg; heading "System medicine order — dated dd-mm-yyyy"; compact with icons;
it sits as the TOP SECTION of his Purchase orders page /finance/porders, no new tile; his "Ok, proceed to build now" 17:24).
Answers given to him 17:19: until K-C (the switch) Darpan's Marg sheet decides and the system list runs beside it;
after K-C a line on a Marg sheet he still saves joins the day's list as "Darpan added". The engine's cadence
(Kedar Mon+Fri, interim orders for fast movers, learned lead, safety 3, caps) is NOT changed by K-B.

## K-B1 = kit S997_ORDER_LIST_STORE (engine + store; NO screen; nothing staff see changes)
1. order_proposal gains `optional_lines TEXT DEFAULT '[]'`. prepare_day and the refresh write the S994 optional lines
   there (never in `lines`; total_p never counts them). A vendor whose every line is optional gets its row with
   lines '[]' and optional_lines filled. F-1804: a re-make of a day replaces that day's open row for the vendor, so no
   stale earlier lines remain when a vendor turns all-optional.
2. `s997_tick(con, day, supplier_norm, item, on, who)` moves one line between optional_lines and lines, recomputes
   total_p, writes table `order_proposal_edit` (id, day, supplier_norm, item, action, before, after, who, at).
   Refused once the row is final/sent. Ticks survive a re-make of the same day (re-applied by item while still optional).
   Also `s997_set_qty` / `s997_remove` / `s997_add` with the same audit (used by K-B2's screens; no screen calls them yet).
3. Goes-once guard: at prepare, each proposal line whose item (the engine's own name match) is also an OPEN old line
   (order_s778's red-box / D1053 old-line set, open order_carry rows) is stamped `old_also` = {date, qty, supplier,
   ref}; same supplier -> the line's qty = the larger of the two; another supplier -> today's dealer kept, the old line
   named. `s997_covered_old(con, day)` returns the old lines so covered (K-B2's old-line step marks them "in today's
   list"). Read-only on order_s778.
4. F-1805: order_track.carry_pass also writes a carry row for a short line it skips because Marg's open order carries it
   — ONLY when order.source = 'system' (K-C). Under marg_sheet (live today) carry_pass is unchanged.
5. Setting `order.s997` (1). At 0 every path is the S994 behaviour (the control).
Proof: control red on FROM; live shape on the 29-Nov finance copy (prepare_day for 30-Nov fix on vs off: lines and
total_p identical but the optional split; optional rows counted; guard hits named; carry_pass under marg_sheet same).

**As built — S997_ORDER_LIST_STORE, installed 18:49 IST 29-Nov (note added in the canon copy at the S558 close; D1151):** the optional lines are kept in a NEW table `order_optional` (one row per day + supplier + kind), **not** a column on `order_proposal` — item 1 above is superseded on this point: `order_proposal` keeps S994's shape exactly, and a supplier whose every line is optional gets no `order_proposal` row. The goes-once raise applies only on `order.source = system`; on marg_sheet (live) the line is only stamped (F-1818). **F-1804 stays OPEN** (a vendor that turns all-optional keeps its earlier open row) — settled in K-B2. F-1805 is closed in code (it takes effect at K-C). **The K-B2 builder reads `deploy_kits/S997_ORDER_LIST_STORE/README.md` first.**

## K-B2 = the screens (next kit, after K-B1 is live)
- /finance/porders owner view: section 1 "System medicine order — dated dd-mm-yyyy" on top (status chip, Make final,
  chips: medicines/dealers, changed by Darpan/you, optional ticked, old decisions waiting; the shelf line naming the
  scanned bills not yet in Marg; per-dealer compact tables with Why, −/+, ✕, optional rows with a tick, Add a
  medicine; side column: old medicines Darpan decides (shorts included), goes once, after final). Folds to one line
  once final. Section 2 = the existing page parts, unchanged. Side-by-side with Darpan's Marg sheet fold until K-C.
- Darpan's tab "आज का ऑर्डर": the system list (D1053 layout kept), −/+, ✕, folded "ज़रूरी नहीं" ticks, "+ दवा जोड़ो",
  badges; grey shelf line restored with the scanned bills; heading "सिस्टम मेडिसिन ऑर्डर — दिनांक …".
- Either makes final. BEFORE K-C a final is a shadow final (recorded and compared; reception's WhatsApp still follows
  the Marg sheet). Portal top-row box (the parent's portal.py: PLANNED line first) + pushes 09:00 / 11:00 / final,
  each opening /finance/porders#today; Hub Go to + Needs-you line.
## K-C = the switch (setting order.source=system; fallback the same day = marg_sheet). Not before his word.
