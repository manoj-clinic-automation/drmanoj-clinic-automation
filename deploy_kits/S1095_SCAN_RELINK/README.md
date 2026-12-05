# S1095_SCAN_RELINK — two November bills get their right scans (Sanjeevni S615, 05-Dec-2026)
His 15:33 IST: "yuvika scan 272 is the corrected one"; 15:34: Saisun 377 dated 27-11 came late, scanned 01-Dec, the system says bill missing; 15:39: "ok".
- **YUVIKA 803 (06-Nov):** B-0262 (06-Nov, "Duplicate Copy", XL 2 + XXL 1 = Rs 1,380) is the dealer's old paper; B-0272 (08-Nov, "Original Copy",
  XL 1 + XXL 2 = Rs 1,410) is the corrected bill, and Marg now carries Rs 1,410. The bill was paired with B-0262 and B-0272 set aside, so row 2 asked
  Amir for Rs 1,380. Now: paired with B-0272 (the owner's own pair door `s749_pair`, Undo on his page); B-0262 its second scan, its old reading off.
- **SAISUN IP009290 (27-Nov, Rs 4,774):** B-0377 (01-Dec) was set aside as a "second scan" of IP007443 (07-Oct, also Rs 4,774) and confirmed so. Now: the
  set-aside answer off, the bill paired with B-0377.
Database only — no code, no restart. The installer checks the rows are as found, walks the whole change on a COPY (14 checks + undo; the untouched copy
must show the faults), then applies. Before-rows kept in `/root/finance/logs/s1095_before.json`.
Install: `cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1095kit && \cp -rp /root/deploy/repo/deploy_kits/S1095_SCAN_RELINK /tmp/s1095kit && bash /tmp/s1095kit/install_S1095_SCAN_RELINK.sh`
Undo: `bash /tmp/s1095kit/undo_s1095.sh`.
The rule that set B-0377 aside (a different number and date with the same amount read as a double) is the Scan App's / the pass's; told at the close.
