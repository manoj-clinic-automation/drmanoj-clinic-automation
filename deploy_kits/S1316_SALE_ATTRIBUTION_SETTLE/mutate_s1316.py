#!/usr/bin/env python3
"""S1316 mutants: each breaks ONE rule; the walk must turn red. python mutate_s1316.py <to finance_ingest.py> <out dir>"""
import os, sys
src = open(sys.argv[1]).read(); out = sys.argv[2]; os.makedirs(out, exist_ok=True)
M = {
 "m1_family_first": ("    given = [h for h in hits if name and M.given_name_agrees(name, h[1])]\n    if len(given) == 1:\n",
                     "    given = [h for h in hits if name and M.given_name_agrees(name, h[1])]\n    if len(given) == 1 and len({h[2] for h in hits}) > 1:\n"),
 "m2_no_cid_guard": ("adapter == \"sarvam_ocr\" or (ln.get(\"clinic_id\") or \"\").strip() or not s1316_on(con)",
                     "adapter == \"sarvam_ocr\" or not s1316_on(con)"),
 "m3_any_visit": ("    seen = [k for k, ms in fams.items() if _s1316_last_visit(con, [m[0] for m in ms], lo, hi)]\n",
                  "    seen = [k for k, ms in fams.items() if _s1316_last_visit(con, [m[0] for m in ms])]\n"),
 "m4_no_booking": ("    con.execute(\n        \"INSERT INTO sale_item (day_entry_id, ingest_batch_id, unit, patient_ref_id, service, \"\n        \"description, amount_p, gross_p, disc_p, mode, home_med, source, source_ref, confidence) \"\n        \"VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)\",\n        (eid,",
                   "    (lambda *a: None)(\n        \"INSERT INTO sale_item (day_entry_id, ingest_batch_id, unit, patient_ref_id, service, \"\n        \"description, amount_p, gross_p, disc_p, mode, home_med, source, source_ref, confidence) \"\n        \"VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)\",\n        (eid,"),
 "m5_no_switch": ("        return (_setting(con, \"ingest.s1316_settle\", \"1\") or \"1\") not in (\"0\", \"\", \"no\")\n", "        return True\n"),
}
for k, (a, b) in M.items():
    assert src.count(a) == 1, k
    open(os.path.join(out, k + ".py"), "w").write(src.replace(a, b))
print("mutants:", " ".join(sorted(M)))
