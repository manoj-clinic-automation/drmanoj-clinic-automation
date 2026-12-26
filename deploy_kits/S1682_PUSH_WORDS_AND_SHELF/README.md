# S1682_PUSH_WORDS_AND_SHELF — the parent, S799, 26-Dec-2026

**What (D12 §3 B and H; F-2493):** the pushes' own outcome lines stop saying "sent 4, failed 0" when a login heard nothing.

| file | from → to | change |
|---|---|---|
| `/root/portal/callback_clock.py` | 450c0651 → TO_PINS | `send()` answers a `Sent`: the same `(sent, failed, ntfy)` for every caller, plus `.bare` (logins no device reached); `words(res)` |
| `/root/finance/evening_check.py` | e0ddb1c9 → TO_PINS | its three outcome lines add ` · no device: <logins>` (`_nodev`) |
| `/root/finance/register_push.py` | b7834202 → TO_PINS | its outcome line the same |
| `/root/portal/tile_grants.json` | 7b856a01 (v60) → v61 | arjundev masks 'Meri attendance' until D835 (his biometric enrolment) — the daily login-walk S2 stops |

The day check still reads every outcome line (`sent N, failed F, ntfy K` stays first). **Not in this kit:** the Zerodha
securities / funds PDFs on the statement shelf (packs.py's identification needs those papers read first — a later session).

**Proof:** `walk_s1682.py` 17/17 (the live files 7/17); S1631's walk 39/39 on the new callback_clock (= live); rehearsed.
Install: `publish S1682` (Termius) — or after the double-click:
`cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/S1682_PUSH_WORDS_AND_SHELF/install_S1682_PUSH_WORDS_AND_SHELF.sh`
Undo: `bash /root/deploy/repo/deploy_kits/S1682_PUSH_WORDS_AND_SHELF/install_S1682_PUSH_WORDS_AND_SHELF.sh --undo`
**check: staff-push, logins.**
