# S1525_PAY_STEPS — Vendor payments in one order

Sanjeevni session 749 · 21-Dec-2026 · his "start" (09:08 IST) on `S718_VENDOR_PAYMENTS_PLAN` (asked 18-Dec 06:20, "add the proposed build
for Sunday onwards" 06:50): "page lock button is buried, page allowed cheque details before lock, and printing of bank letter etc also,
and the payment message of 17th December is not updating".

**What changes on `/finance/purchase/page/pay/<month>`**
- Five steps at the top: Marg reports in and agreeing · Lock the month (the real button, two taps, no dialog; the same lock gate; its
  reasons shown in place) · Cheque and bank papers (print, the file for the email, the letter alone) · Bank SMS · Suppliers told.
  The old "3 · Lock it" card points up to it; the top print bar is folded into step 3.
- Before the lock, on the server: `POST /api/pay-letter`, `POST /api/cheque` (a new cheque of that month) and
  `GET /page/pay/<M>/advice.xlsx` answer 409 "not locked yet". The pack and the letter alone open as previews with DRAFT across every
  paper and never print by themselves. Handing over or voiding a cheque already on the register is not closed. A reopened month closes
  them again; what was typed is kept.
- A lock looks back: the pay account's stored Yes Bank NEFT debits of the last 60 days that no NEFT event holds are matched to the
  finalised months with no event (exact amount, dated after the month) — the usual provisional row, so Needs you asks
  "matched to <Month>. OK?" as before (audited `s1525_sms_lookback`). One that nothing takes is in Needs you:
  "NEFT of ₹X seen on <date> from the pay account — seen, <Month> not locked" (or "no pay month matches it").
- The pay account: setting `neft.pay_acct_tail`, else the one account tail of the SMS the NEFT events already hold (1923 today).

**Unchanged:** every figure of the sheet; the suppliers are told only after his OK; "NEFT done" stays; one NEFT per month.

**Proof:** walk 24/24 on a copy of the 21-Dec database (the newest locked month reopened with its NEFT event taken away, two made-up SMS
that must never be taken); the old files 18 red; mutants 12/12 killed; Python 3.9; rehearsal dry · red at 4 and 5 · install · again ·
undo · drift.

**Undo:** `bash /root/deploy/repo/deploy_kits/S1525_PAY_STEPS/undo_s1525.sh`
