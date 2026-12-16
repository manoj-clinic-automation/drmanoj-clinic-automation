# S1420_TELECALLERS_OUT (the parent, S726, 16-Dec-2026) -- telecaller numbers off the missed calls, on his word of 17:37
Numbers of the telemarketing / service series (120.., 140.., 160..: ten digits, never a mobile's) are no patient's. Nobody rings them back, yet on 16-Dec every one of the
five missed calls on the staff page was one of them. Now such a call, **unless the number is in the patient list**, is 'telecaller, not a patient': on no staff list, no
missed-call line of the homes, no call-back alarm. It stays in the owner's own call log, in grey.
`/root/portal/telecaller.py` NEW . `calls_console.py` 50b8ba61 and `callback_clock.py` 44a07e71 -> TO_PINS. Setting PORTAL_TELECALLER_PREFIXES (default 120,140,160; `off` ends it).
**Not changed, still counts them:** the Patients page's monthly front-desk figures (`finance/patients_part2.py`).
**Proof:** walk_s1420.py 8/8 (the old files show them; landlines and a patient on a 120 number stay); installer rehearsed.

**The one line (VPS):** with S1421, see that kit; alone:

    cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1420_TELECALLERS_OUT/install_S1420_TELECALLERS_OUT.sh
