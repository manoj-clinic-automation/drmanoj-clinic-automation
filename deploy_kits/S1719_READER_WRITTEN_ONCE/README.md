# S1719_READER_WRITTEN_ONCE — the Scan App, session 806, 29-Dec-2026

**Why.** Plan card c2e, tidy-up 5 of 8 (S724 kit 5). `claude_reader.py` (the paper reader; Sanjeevni's S1439 patched it, told on the
board first: `planned_S806_reader`, `messages/scanapp_S806_to_sanjeevni_reader`) had grown by layers: `clean` defined four times,
`clean_summary` three, `_post`, `clean_pharmacy`, `read_pharmacy` twice, each later one calling the earlier under a saved name;
`PROMPT` and `SUMMARY_PROMPT` re-built from themselves.

**What he sees.** Nothing changes — every paper is read with the same words to the reader and kept the same way.

**File.** `/root/assetapp/claude_reader.py` 7cb4ede6 → TO (1,550 → 1,542 lines): the five functions bound once — each earlier body
now carries the name its next layer already called (`_clean_before_s835`, `_clean_before_s973`, `_clean_before_s1017`,
`_clean_summary_before_s754`, `_clean_summary_before_s1091`, `_post_before_s783`, `_clean_pharmacy_before_s783`,
`_read_pharmacy_before_s1439`), the saving lines gone; `PROMPT`'s first text under `_S835_PROMPT_BEFORE` (the name S835 already
gave it), `PROMPT` bound once at S835; `SUMMARY_PROMPT`'s first text under `_S754_SUMMARY_BEFORE`, bound once at S754. **Left as it
is, by decision:** the pharmacy prompt's chain (`PHARMACY_PROMPT`, `_S783_PROMPT_BEFORE`, `S841_READY`, `S973_READY`, `S1017_READY`)
— three of its steps are guarded (each leaves the prompt as it was if its anchor is missing, and moves the max-tokens fallback in
step); writing it once would remove those guards, a behaviour change, not a clean-up. `claude_free_pass.py` not touched.
`VERSION` unchanged (S550.3); a new `FOLDED = "S1719"`.

**Proof.** `eq_s1719.py`: the live module beside the kit's — 65 functions with the same byte code, constants, names, arguments and
defaults; every value equal, every prompt's text byte for byte (PROMPT, PHARMACY_PROMPT, SUMMARY_PROMPT, CHECK_PROMPT, the fallback,
the second look); new names only FOLDED and `_S754_SUMMARY_BEFORE`; none gone. `walk_s1719.py`: the reader run twice live and once
as the kit's, the network replaced by a made-up reader (nothing leaves the machine): the desk's reader, the statement reader, the
pharmacy reader with its S783 fallback and S1439's second look, refusals (key, credit, busy, a missing model, max tokens, junk),
every clean* on 15 answers, the phone check, the selftest — 168 answers, every request sent and the database after each, all equal.
`walk_s1719_app.py` (S1717's app walk with this file): 463 answers equal. Control (`control_s1719.py`: the second look dropped) red;
`mut_s1719.py` 9/9 fold mistakes red. Rehearsed on a made-up box-shaped root.

## Install (the owner)
After the publish, on the phone: `publish S1719`. Or the PC fallback:
`cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1719_READER_WRITTEN_ONCE/install_S1719_READER_WRITTEN_ONCE.sh`

## Undo
`bash /root/deploy/repo/deploy_kits/S1719_READER_WRITTEN_ONCE/undo_s1719.sh`

check: crawl -- no address changes; the reader's watch (reader_watch.py) and the doctor see the reader as before.
