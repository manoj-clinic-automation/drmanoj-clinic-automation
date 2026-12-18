# S1461_LAB_PAID_ON_CARDS -- NK Pathology, session 734, 18-Dec-2026

His 13:11: a report of today, at reception, was not under the Reception tab; and reception and Shavez should see what is paid or owed on the patient's card.

- `lab_journey_web.py`: `pay_chip` on every card of reception's Samples and Reports pages: Paid with the amount, Balance with the amount, DTH, or that no payment is written.
  The balance ledger leads, reception's own entry after it. Never on the lab staff's pages.
- `lab_bhawna_pages.py`: the Reception tab (his and Dr Bhawna's) shows today's reports at the counter above the earlier days'; its count is both. The home's "older reports" stays as it was.

Install: `bash /root/deploy/repo/deploy_kits/S1461_LAB_PAID_ON_CARDS/install_S1461_LAB_PAID_ON_CARDS.sh`
Undo: `bash /root/deploy/repo/deploy_kits/S1461_LAB_PAID_ON_CARDS/undo_s1461.sh`
