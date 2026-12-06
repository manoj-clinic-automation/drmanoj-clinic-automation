# S1100_PACK_PARTS_2_4 — the packs page's cadence statements and every clinic group's scans (the parent, S606, 06-Dec-2026)

**His word (06-Dec, 00:43 IST):** "Ok" to the rest of the packs mock-up (https://claude.ai/artifact/T2EM9D7nAFHDqco2sbyJeR, parts 2 and 4).

**What changes:** on https://followup.dr-manoj.in/finance/packs, two new open sections sit under the accountant pack.

- **Statements on their own cadence.** One line each, every month, for SBI savings and loans (quarterly), PPF and Union Bank (half-yearly) and Zerodha (quarterly). Each line shows the last period (on the shelf, or missing with what to do), then the next period and the date it is due. Missing lines come first. In the month a period ends, the statements are also lines of the bank statements in the pack, ticked to go.
- **Scanned bills of the month — every clinic group.** One line each for procedure-room consumables, X-ray films, stationery & packaging, other clinic consumables, construction not marked for the accountant, and repair & maintenance. Each line shows its bills, challans and slips and what is left (e.g. "the vendor's bill for the 2 challans"). Groups with bills get a **send** tick, off by default. A ticked group goes as its own numbered bundle with an index, as 8.1–8.4 do, and the mail names it.

The asset app's database (the Scan App's) is only read, never written. Part 3 of the mock-up (Marg → Tally, GST CMP-08, GSTR-4) needs uploads and comes in a later kit.

| file | owner | FROM | TO |
|---|---|---|---|
| /root/finance/packs.py | the parent | db4eac74 (S1099) | TO_PINS.md5. One appended block: `s1100_cadence`, `s1100_lanes` (read only), `pack_rows` (a ticked group's bundle; a row only while ticked, so the counts stay as they were), and the read-only route `/finance/packs/api/s1100` (owner only). |
| /root/finance/packs.html | the parent | 255c5e00 (S1099) | TO_PINS.md5. Two sections, drawn by `s1100Cad()` / `s1100Lanes()`; part 1 leaves the groups' rows out. |

**Proof (device VM):** walk_s1100 passed 11/11. It used the 05-Dec copy for the real shelf (15 cadence lines: 11 quarterly, 4 half-yearly) and a made-up asset database (13 papers, made-up vendors):

- the groups read right; rejected, last-month and pharmacy papers are left out, and the accountant's construction bill stays with 8.4;
- in December, a quarter not yet over reads "not due";
- with nothing ticked, the pack is byte-for-byte as before;
- a ticked X-ray group is the only bundle that goes, and the mail names it;
- the asset app out of reach is told, not an error;
- the page script parses, and node draws both tables.

The control on the FROM goes red (1/11). 4 mutants were killed; 1 is equivalent (the early return). The installer repeats the walk and the control on a copy of the live database before it places anything. **S1099 must be installed first.**

**Install:** `cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1100kit && \cp -rp /root/deploy/repo/deploy_kits/S1100_PACK_PARTS_2_4 /tmp/s1100kit && bash /tmp/s1100kit/install_S1100_PACK_PARTS_2_4.sh` · **Undo:** `bash /tmp/s1100kit/install_S1100_PACK_PARTS_2_4.sh --undo`
