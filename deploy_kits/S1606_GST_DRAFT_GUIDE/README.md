# S1606_GST_DRAFT_GUIDE — Sanjeevni's quarterly CMP-08: the draft, Marg's check, the portal guide (the parent, S767, 25-Dec-2026)

His words 05:52–07:31 IST: the quarter's GST worked out from the Marg sales the system already holds, Marg's report only as the cross-check,
a first draft on the 1st of the month the tax is paid, and the quarterly process automated as far as possible. He files and pays himself:
logs in, makes the challan, pays it by NEFT, files with EVC — and wants a proper flow for the GST portal (his photos of its screens, 07:22–07:24).
Once the payment is confirmed Hemant is told the details and his messages stop. 'Build it' 07:21.

| file | from | to |
|---|---|---|
| /root/finance/gst_draft.py | — (new) | see TO_PINS.md5 |
| /root/finance/aaj_kaam.py | 039f8105 (S1575) | see TO_PINS.md5 — one appended mount block, as S1575 |
| crontab | — | `# S1606_GST_TELL` at 10:20 and 19:20 (`gst_draft.py --tell`) |

* **The draft** (https://followup.dr-manoj.in/finance/packs/gst): the quarter's Marg sale bills (net of discount, credit notes taken off),
  1% of taxable turnover = 0.5% CGST + 0.5% SGST, whole rupees; 18% a year interest from the 19th of the due month if late. Running in the
  quarter, final from the 1st of the due month, frozen when the quarter is done. Days with no Marg bills named (Sundays as a count).
  Every sale counted taxable — the server holds no GST rate per medicine — so the draft is never under; Marg's report shows exempt sales.
* **Marg's check**: Marg's CMP-08 report uploaded on its line in the packs page's GST section (S1103's upload) is read (PDF, xlsx, text) and the
  draft's value, CGST and SGST looked for in it: a tick, or 'compare by eye' with the report's link.
* **The payment**: a Yes Bank NEFT debit SMS of the draft's total from the 1st of the due month is shown.
* **The guide**: six steps on the GST portal as his own screens show them — Dashboard → CREATE CHALLAN → Reason "Any other payment" →
  CGST(0005) / Uttar Pradesh SGST(0006) in the Tax column → NEFT/RTGS → GENERATE CHALLAN; the NEFT to the CPIN; the CIN; CMP-08 → Prepare
  Online → row 1 (goods incl. exempt, Notification 05/2026's table) → File with EVC; finish. Each figure with a Copy button, each step ticked
  as he goes (folded once done), a picture of each portal screen can be added to its step for next time.
* **Hemant, once**: when the quarter is done (the GST department's SMS or his mark, S1103), one WhatsApp to Hemant with the figures
  (supplier_msg kind 'gst', ref 3, one per quarter by the table's UNIQUE); S1103 already stops his reminders for a done line.
* **The packs page**: one link in the GST box (added to the page's HTML after the app answers; the page exactly as it was otherwise).
  packs.py and packs.html are NOT touched. Reads Sanjeevni's sale_bill and bank_sms_yes read-only.
* Undo: aaj_kaam.py back, gst_draft.py moved aside, the crontab line out; its tables (gst_guide_step, gst_guide_pic, gst_draft_snap,
  gst_told) stay.
* Proof in the build: walk_s1606 35/35 (made-up bills over a copy of the 25-Dec finance.db's shapes), control 0/1 red on the live files,
  12/12 mutants red; the browser walk look_s1606.py 45/45 at 1366, 1920 and 390 px, open, late and done (srv_s1606.py writes the made-up
  pages); two sub-agent looks, their points fixed; the rehearsal on a made-up root; DRY on a made-up root with today's database copy.
