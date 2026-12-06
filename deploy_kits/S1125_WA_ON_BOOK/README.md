# S1125_WA_ON_BOOK — Sanjeevni session 628, 06-Dec-2026 (plan v2 step 4, K4b-1 page 'wa'; his 12:05 + 12:16 on mock-up v2)

The dealer's WhatsApp order text, from the order book:
    Sanjeevni Medicos, G 15 Rampur Garden, Bareilly
    Order 07-12-2026:

    1. TYRO BR — 30 strips
    ...

    Pichhle order (03-12-2026) ka baaki maal:
    • DFO 4X GEL — 12 tubes

    Kripya maal dopahar 3 se shaam 6 baje ke beech, ya subah 11 baje tak bhejein.
The pending section is the book's lines of that dealer not yet come, placed before today, not on this order — a reminder, never added to
the quantities; none when the book is older than 6 hours. One file: /root/finance/order_sheet.py 563e3e9c -> TO (one appended block).
The switch: setting book.pages ('wa' in it = on); the install adds it, the undo takes it out.

Install (one line, on the server):
    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1125kit && \cp -rp /root/deploy/repo/deploy_kits/S1125_WA_ON_BOOK /tmp/s1125kit && bash /tmp/s1125kit/install_S1125_WA_ON_BOOK.sh
Undo: `bash /root/deploy/repo/deploy_kits/S1125_WA_ON_BOOK/undo_s1125.sh`
