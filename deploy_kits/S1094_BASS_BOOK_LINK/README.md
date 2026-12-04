# S1094_BASS_BOOK_LINK — Bass Pharma's number reaches row 7 (Sanjeevni S612, 04-Dec-2026)
His 14:20 IST: Bass Pharma's number was saved in the phone book (13:21, row "BASS PHARMA DISTRIBUTORS") but the summaries said "number missing".
Marg names the firm "BASS PHARMA DISTRIBUTORS PVT LTD" (and "… PVT"); no link joined them. Two link rows in `purchase_vendor_alias`
(the S263 table that already links 14 such pairs). Database only — no code, no restart. Among the 29 dealers billed since June this was the
only Marg name with a phone-book row under another spelling; the three others with no row have no number anywhere.
Install: `cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1094kit && \cp -rp /root/deploy/repo/deploy_kits/S1094_BASS_BOOK_LINK /tmp/s1094kit && bash /tmp/s1094kit/install_S1094_BASS_BOOK_LINK.sh`
Undo: `bash /tmp/s1094kit/undo_s1094.sh`. Proven on the 04-Dec copy with the number put on the row as he did (a made-up one).
