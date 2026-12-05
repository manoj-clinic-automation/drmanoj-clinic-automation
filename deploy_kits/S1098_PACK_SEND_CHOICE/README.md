# S1098_PACK_SEND_CHOICE — every accountant-pack item goes only when ticked (the parent, S606, 05-Dec-2026)

**His words (05-Dec, 22:54 IST):** "in my accountant pack i want to make sending the various sheets and scanned bundles optional, default being unticked, and I shd be able to select whatever i want to."

**What changes:** on https://followup.dr-manoj.in/finance/packs every item of the accountant pack carries a **send** tick: the sheets, each statement, the card papers, the digest, the NEFT papers and the scanned-bill bundles. Every tick starts **off** each month. Only ticked items are attached to the mail, and only those are named in it. Two links, **tick every ready item** and **clear all ticks**, each work in one tap. **Send** with nothing ticked sends nothing and says "Nothing is ticked to send". The physical hand-over lines (lab register, receipt book) are unchanged. A bundle's tick is still S875's own `send8:<lane>`.

| file | owner | FROM | TO |
|---|---|---|---|
| /root/finance/packs.py | the parent | 223c85b1 (S1097) | TO_PINS.md5. One appended block: `pack_rows` gives every item a send tick (pack_tick `send:<key>`) and drops unticked files; `send_pack` refuses when nothing is ticked; the new route `/finance/packs/api/sendopt` (owner only) sets one tick or all. |
| /root/finance/packs.html | the parent | 2d54a6df (S1097) | TO_PINS.md5. A tick box per item in place of S875's keep-back button; "Ticked to go:" with the two links; `sendOpt()` and `sendAll()`. |

**Proof (device VM, the 05-Dec copy, November's real pack):** walk_s1098 13/13 on these points: nothing attached by default; Send refused when nothing is ticked; one tick sends exactly that item; the mail names only it; tick-all; a bundle keeps its own tick; clear-all; a bad key refused; hand-over lines untouched; S1097 intact; the page script parses. The control on the FROM goes red (4/13), and 5 mutants are killed. The installer repeats the walk and the control on a copy of the live database before it places anything. **S1097 must be installed first.**

**Install:** `cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1098kit && \cp -rp /root/deploy/repo/deploy_kits/S1098_PACK_SEND_CHOICE /tmp/s1098kit && bash /tmp/s1098kit/install_S1098_PACK_SEND_CHOICE.sh` · **Undo:** `bash /tmp/s1098kit/install_S1098_PACK_SEND_CHOICE.sh --undo`
