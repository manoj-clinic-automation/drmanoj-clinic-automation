# S1014_RETURNS_DESK — kit S1014 · 30-Nov-2026 · Sanjeevni session 570 · D1155 a (part 1 of the purchase returns flow)

**What it does** (mock-up v1 https://claude.ai/artifact/NiDXtGiVqDn8AbxTTwZhLZ, his "all good, proceed" 15:50; his word 15:51: the slip
prints on A5, by reception AND Darpan):
- **Darpan's order tab** — a fold at its foot, *"डीलर को वापसी (n)"*: **+ वापसी जोड़ें** (medicine search → its batch, which names the
  dealer → whole packs → one reason: एक्सपायरी पास · नहीं बिकती · गलत माल आया · टूटी / ख़राब · ज़्यादा आ गया) → *"वापसी के डिब्बे में रखी"*;
  each open return with its lines (✕, two taps) and **वापसी पर्ची प्रिंट करें (A5)**.
- **Reception's order screen** (`/finance/porders/s454/order`) — a fold *"Dealer ko wapsi — parchi (n)"*, each return with **Parchi print (A5)**.
- **His Purchase orders page** — *Returns to dealers* under the system order: chips, every line (slip · dealer · medicine · batch · exp ·
  qty · value · reason · by), **Print slip**, **Withdraw** (two taps), **✕** a line, **+ Record a return**; withdrawn in the last 60 days.
- **The slip** `/finance/porders/preturn/<R-nnnn>/slip` — A5 portrait, one page: the number, the dealer, the batch's bill reference,
  item · batch · exp · qty · rate · value · reason, the total at the purchase rate, two signature lines. `?print=1` opens the print dialog.
  Printing stamps the first print (who, when) and counts reprints; nothing else.
- One open return per dealer gathers its lines (R-nnnn); the last line off withdraws it. The value is the batch's own bill rate (PURC.).
- **Part 2 (next kit):** the signed slip read from its scan (picked up), Amir's card, Marg's purchase return claimed, the credit by S740's
  roads, the month rule (B: a credit awaited does not hold the NEFT); **part 3:** the return box on Stock check and the order engine.

**Files** (FROM → TO in `TO_PINS.md5`): NEW `/root/finance/purchase_return.py` · `/root/finance/order_flow.py` f81e9f11 (an appended
block: the doors mounted, his section, reception's fold — each by wrapping a view; `porders_s454.py` and `owner_body` untouched) ·
`/root/finance/darpan_kal.html` 8a391458 (one script before `</body>`: `renderOrder` / `loadOrder` wrapped). Read only, pinned:
`order_today.py` 34a09f4e · `porders.py` 13552087 · `porders_s454.py` 25d9767d. Tables (made at the first request): `preturn`,
`preturn_line`, `preturn_audit`; setting `preturn.on` (1). No crontab line.

**Proof:** `walk_s1014.py` on a copy of the database (57/57 with node; 55 without — the two script parses skipped, said so), the
control on the FROM files red at A0; `js_s1014.js` (Darpan's tab in jsdom, 13/13) and `js_s1014_owner.js` (his section, 5/5) — node +
jsdom, run at the build (the server has no node); `rehearse_s1014.sh` on a made-up root. The slip rendered to PDF: one A5 page.

**First install (16:1x IST):** stopped itself after placing -- the installer asked the doors' healthz for 200, but the finance gate
answers 302 to every path not signed in; everything was put back (finance 200). The installer now judges the doors by 404/000/5xx only
(the module load and the log prove the mount), and the rehearsal's stand-in health answers 302 like the real gate.

**Install:** `cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1014kit && \cp -rp /root/deploy/repo/deploy_kits/S1014_RETURNS_DESK /tmp/s1014kit && bash /tmp/s1014kit/install_S1014_RETURNS_DESK.sh`
**Undo:** `bash undo_s1014.sh` (the two files back, purchase_return.py aside) or `preturn.on = 0`.
