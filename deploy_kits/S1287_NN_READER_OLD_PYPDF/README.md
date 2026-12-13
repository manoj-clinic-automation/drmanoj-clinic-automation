# S1287_NN_READER_OLD_PYPDF — Scan App S689, 13-Dec-2026

The Nagar Nigam receipt reader (S1285) missed the property number, the year and the tax on his two December receipts on the box:
its pypdf is older and runs words together ('...418RRampur', 'Pincode-2430012026-2027'). One appended block in
`/root/assetapp/licences.py` f7ad61da defines `parse_receipt` again; nothing else changes (no table, no data, no cron).

**Install** — `cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1287kit && \cp -rp /root/deploy/repo/deploy_kits/S1287_NN_READER_OLD_PYPDF /tmp/s1287kit && bash /tmp/s1287kit/install_S1287_NN_READER_OLD_PYPDF.sh`

**Undo** — `bash /root/deploy/repo/deploy_kits/S1287_NN_READER_OLD_PYPDF/undo_s1287.sh`

**Proof** — tested on his three real receipts with pypdf 3.17 and 5.1 (scratch only): the two portal PDFs read whole on both; the
scanned 2025-26 one gives what its text holds (number, year, receipt, ward) and asks for the rest. Walk 23/23 (S1285's whole walk +
the old layout); control on S1285's file: only the old-layout check red (O2 guards the new rule, green on both); 2 mutants red; cold review SAFE WITH SHOULDS (both applied); the earlier walks the same; rehearsal on a made-up root.
