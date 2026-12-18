# S1456_LAB_SEND_WHATSAPP -- NK Pathology, session 734, 18-Dec-2026

A module of the staff's tools (D1522, C5 of the module list): a message to one patient who asked, written by the server, sent from the lab phone by the staff.

- NEW `lab_send.py`: `/finance/lab/tools/send` (a package, rates of chosen tests, all packages, how to prepare, address and hours), one line on the Estimate, and
  `/finance/lab/tools/sent` for him and Dr Bhawna (two weeks, last four digits; the address, hours and map line).
- `lab_door.py`: one mount (20).
- Only a device marked as the lab phone opens WhatsApp. From any other, the message waits on the lab phone's list.
- New table `lab_send` in lab.db, made at the first message. The whole number is wiped after 7 days.
- First given to Shivani, Alisha and Shavez (the tools' own default), changed on `/finance/lab/tools`. Nothing is sent by the server. Labmate is never written.

Install: `bash /root/deploy/repo/deploy_kits/S1456_LAB_SEND_WHATSAPP/install_S1456_LAB_SEND_WHATSAPP.sh`
Undo: `bash /root/deploy/repo/deploy_kits/S1456_LAB_SEND_WHATSAPP/undo_s1456.sh`
