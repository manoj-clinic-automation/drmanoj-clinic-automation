# S993_XRAY_INCOME_TAX — income tax as an X-ray cost (the parent, S555, 29-Nov-2026)

**His words:** 13:53 "Income tax as per 44ada tax rule, so income tax liability at 30% slab on xray, another expense"; 13:58 "Gross receipts and total income <50 lacs, and add tax in cost".

| file | owner | FROM | TO |
|---|---|---|---|
| /root/finance/xray_place.py | the parent | c7bce39b (S992) | see TO_PINS.md5 |

**What changes:** one more VARIABLE line in the X-ray costs on Today and Income & costs — **Income tax · 50% of income at 30% + 4% cess (44ADA)** = the month's X-ray income × 50 % × 30 % × 1.04 (15.6 % of income; no surcharge — receipts and total income under Rs 50 lakh). Its three rates are boxes in **My X-ray costs** (taxed share 50, slab 30, cess 4), seeded once on the store S992 left (audited 'seed'); a month with no income carries no tax line. Being variable, the tax lowers what each X-ray brings towards the fixed costs, so the break-even rises.

**November (a whole month, the control):** income Rs 89,400 · tax Rs 13,946 · variable Rs 26,464 · fixed Rs 33,053 · all Rs 59,517 · **Rs 361 an X-ray** · **break-even 87** · net Rs 29,883.

**Built** from S988's bytes (base/, 374139dd) by make_s993.py with src/ (S992's pieces + the tax); the installed FROM is S992's TO (from/, c7bce39b). **Proof (device VM, the 29-Nov copy):** S985's walk 35/35; check_s993 55/55 at the real date and at 30-Nov (control red 42/61 on S992's file) — S992's 48 checks with the tax in the plain-arithmetic rework, plus X1 the November tax, X2 no tax without income, X3 the three keys seeded once on an S992 store with his own figures untouched, X4 a slab over 50 % refused, X5 a page opened before the install saves without wiping the tax rates or the items, X6 "30%" read as 30, X7 a month whose income cannot be read says the tax is left out; js_s993 20/20 on the 30-Nov pages; rehearsal 11/11 on an S992-seeded store.

**Install (any hour):** `cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s993kit && \cp -rp /root/deploy/repo/deploy_kits/S993_XRAY_INCOME_TAX /tmp/s993kit && bash /tmp/s993kit/install_S993_XRAY_INCOME_TAX.sh`
**Undo:** `bash /tmp/s993kit/install_S993_XRAY_INCOME_TAX.sh --undo`
