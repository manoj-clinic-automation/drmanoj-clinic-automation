# S1294_TAX_EPAY_LINK — the parent, S695, 13-Dec-2026

**His word (23:19 IST):** add the Income Tax e-Pay Tax pre-login page as a link for tax payment on his income tax page, in addition to the existing one.

**What changes:** `/root/finance/income_tax.py` a6b69145 (S1280's TO) → TO (see TO_PINS.md5). Five exact pieces, remade on the box from the live bytes by `make_s1294.py`:
- `EPAY_URL` — the e-Pay Tax pre-login page (his link);
- the header: a second button **e-Pay Tax (without login) ↗** beside **Pay on the Income Tax site ↗**;
- each person's card: **e-Pay Tax ↗** beside **Pay ↗**;
- the state door carries `epay_url`;
- `VERSION` S1294.

Nothing else: no data, no cron change, the old links stay. `clinic-finance` restarted.

**Proof:** `walk_s1294.py` — S1280's own walk 24/24 on the new file, then the page on a made-up database: both buttons in the header, 3 + 3 on the cards, his link 4 times, the old link still 4 times, the state door. 7/7; control on today's file 2/7. Rehearsed on a made-up root: dry · install · again · undo · undo when not installed · red at 4 and 5 · drift · corrupt SUMS · install.

**Install (one line, after his publish):**
```
cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1294_TAX_EPAY_LINK/install_S1294_TAX_EPAY_LINK.sh
```
**Undo:** the same script with `--undo`.
