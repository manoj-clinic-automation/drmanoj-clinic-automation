# S1358_OWN_ENTRY_MONEY_PAIR (the parent, S712, 15-Dec-2026)
- **His own entries (D1441), slip_adjust.py:** a discount, Free, refund or radd written by the owner's login (setting slips.money_owner,
  default manoj -- the one the parchi desk already reads) is approved in the same transaction (made_by = checked_by, audited). Staff's
  entries wait as before; Shavez's desk limits unchanged. Data step: his entries waiting from before are settled.
- **The money match (D1442), clinic_money.py:** after equal amounts, what is left is paired by sums (one UPI = several entries, one entry =
  several UPIs, the same patient first, his entry written as cash included). The counter sheet's own UPI is the second witness: when it is
  exactly what the bank has, a left-over is a wrong mode in Docterz, not missing money; otherwise only as far as the counter sheet's
  difference goes. Money in the bank no bill explains reaches him after two banking days, with the pharmacy bill of exactly that amount
  named when there is one; what he already wrote on the pharmacy's day (owner_day_entry) is explained.
- **His page /finance/clinic/money:** each bank flag has one-tap answers (the mode, 'paired with ...', the pharmacy bill); opening the page
  reads those days again. Cron 11:10 daily (# S1358_MONEY_SYNC) writes the last ten days' bank flags: since S641 nobody opens the match
  card, so no flag had been written after 05-Dec.
- **Dr Bhawna's alerts, bhawna_home.py:** the time reads "14-Dec 20:20".
Proof offline: walk_s1358.py 23/23 (control 4/23); on the 15-Dec database copy 74 days, 32 with flags -> 5; S998 49/0; S1004 73/1 (W9
expects his own discount to wait -- changed by D1441); S846 36/42 (two more than today's four: the counter sheet now counts as a witness).
Reads Sanjeevni's sale_bill and owner_day_entry (read only). make_s1358.py <from> <to> remakes the files.

**The one line (VPS):**

    cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1358_OWN_ENTRY_MONEY_PAIR/install_S1358_OWN_ENTRY_MONEY_PAIR.sh
