# S1292_WA_SWITCH_WORDS — Scan App S689, 13-Dec-2026

His 23:04 'do 2 now'. The Switches card still described `renewal_wa.on` as S1262 left it ('Insurance WhatsApp to Namit', scooty and
bike); since S1279 it also sends the indemnity WhatsApps. One appended block in `/root/assetapp/licences.py` bec4d08b sets the words:
**Insurance WhatsApp to the agents** — scooty, bike and Dr Bhawna's indemnity to Namit (Variety Stationers), 1 month and 7 days
before; his indemnity to Rajesh (HICL), 1 month before; cars stay on the Renewals list. Set after every mount and once more before
the first request (renewals_one's own register would otherwise restore the old words). The switch's state is not touched.

**Install** — `cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1292kit && \cp -rp /root/deploy/repo/deploy_kits/S1292_WA_SWITCH_WORDS /tmp/s1292kit && bash /tmp/s1292kit/install_S1292_WA_SWITCH_WORDS.sh`

**Undo** — `bash /root/deploy/repo/deploy_kits/S1292_WA_SWITCH_WORDS/undo_s1292.sh`

**Proof** — walk 5/5 on the real app (the month page's card), control 3 red on the live file, a mutant (no second pass) red; the
earlier walks (S1229 … S1287) the same; live shape: the card on a copy of the live database; rehearsal on a made-up root.
