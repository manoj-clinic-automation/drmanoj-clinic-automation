# S1464_LAB_FIND_ANYTHING -- NK Pathology, session 734, 18-Dec-2026

His 13:38, with "analyse the live page for any other issues".

- The test search (`/finance/lab/test`) held 66 tests: no CBC, no vitamin. It now opens the Enquiry's list: every test of the master, the packages, the localities. `?old=1` = the older page.
- No outside lab's name on it; the number for the form stays. Our own lab's staff still see the lab, because they send the sample.
- The Estimate: its search stands first; the MKA sets and the packages are folded under the estimate; CBC, CRP, RA factor, vit D and Hindi words are found; a test that Labmate holds
  twice is shown once; names as in the test master. No item, code or rate changes.
- One locality, many spellings (Shahamatganj, Shyamganj, Shamganj, ...): `lab_home_rule.SPELT` and a sound key; the booking keeps the list's own name.

Install: `bash /root/deploy/repo/deploy_kits/S1464_LAB_FIND_ANYTHING/install_S1464_LAB_FIND_ANYTHING.sh`
Undo: `bash /root/deploy/repo/deploy_kits/S1464_LAB_FIND_ANYTHING/undo_s1464.sh`
