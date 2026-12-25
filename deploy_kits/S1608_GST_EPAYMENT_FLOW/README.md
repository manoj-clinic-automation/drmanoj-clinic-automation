# S1608_GST_EPAYMENT_FLOW — pay the GST challan on the portal itself (the parent, S767, 25-Dec-2026)

His word 08:21 IST: "Tax payment is done at portal itself mostly when challan is generated, add flow". On
https://followup.dr-manoj.in/finance/packs/gst the guide's steps now read:

* **2 · Create the challan — E-Payment**: … Payment Modes **E-Payment** → **GENERATE CHALLAN** (the CPIN; the payment page opens). NEFT/RTGS named as the other way.
* **3 · Pay on the portal by net banking**: **Net Banking** → the bank → terms → **MAKE PAYMENT** → the bank's page with the amount → log in, OTP →
  back on the portal, the receipt with the **CIN**. The NEFT way (mandate form, beneficiary GST / CPIN / RBI) kept below it.
* **4 · The CIN — the challan shows Paid**: at once by net banking, hours by NEFT; Challan History.
* **The payment**: a Yes Bank **net banking** debit SMS of the total is seen as well as an NEFT one (it says which); Hemant's message says "Payment".

| file | from | to |
|---|---|---|
| /root/finance/gst_draft.py | 59bb240e (S1607) | see TO_PINS.md5 |

The step keys (login, challan, neft, cin, file, close) are unchanged, so a step already ticked stays ticked. Nothing else changes.
Proof: walk_s1608 (S1607's 38 + 7) green, red on S1607's file (the control); the page driven at 1366/1920/390 px, open/late/done (126/126);
installer rehearsed.

Install: `publish S1608`, or after PUBLISH_ALL.bat:
`cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/S1608_GST_EPAYMENT_FLOW/install_S1608_GST_EPAYMENT_FLOW.sh`
Undo: `bash /root/deploy/repo/deploy_kits/S1608_GST_EPAYMENT_FLOW/install_S1608_GST_EPAYMENT_FLOW.sh --undo`
