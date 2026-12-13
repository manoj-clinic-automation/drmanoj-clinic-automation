# S1272_CONSOLE_K2B — the console, K2 part b (the parent, S690, 13-Dec-2026)

On his FINAL mock-up https://claude.ai/artifact/Gf3dwM8bLqctqmjaw7ZrU5 (boards Console and ConsoleFold). Plan: `claude/S682_CONSOLE_REVIEW.md`. Needs S1264 and S1269.

**What changes (the parent's files)**
- `/root/finance/owner_console.py` c993e18d — one appended block:
  - **Summary cards** across the top: Clinic and Sanjeevni (each with the bank's settlement SMS and the MPR email), Physio, and Staff (N of M in, who punched in and when, who is not in yet, Amir remote, Bhati no biometric). There is no "December so far" card.
  - The top bar's chips: System, and "N need you · M staff jobs late".
  - **Needs you**: "Sanjeevni days to approve" and "Darpan cash not marked received" sit at the bottom. Older lines fold under one grey line with a Show button.
  - **Clinic day** (was Money): the day's Docterz report lines move in here. Cash keyed as UPI reads "same total, not a gap", never a flag. The month-so-far line uses the month view's own figures, so its three parts add up to its total (F-2139).
  - **Yesterday at a glance** (new): patients seen / new / returning, X-rays, procedures, physio sessions, and calls & WhatsApp with two buttons (the tracked call list, the WhatsApp inbox).
  - **Sanjeevni**: no line that Needs you already shows; things to act on first; his pages and the for-information lines folded.
  - Waiting on staff: a link holding `{since}` now opens on that line's own date.
- `/root/finance/owner_console.html` e9bf5ce5 — the page, whole: the dark top bar, the cards, two columns on the laptop (one on the fold phone), the Show buttons, a second button on a line, and no yes/no pop-up anywhere (the staff-lists switch takes two taps).
- No crontab change and no restart.

**One line (the VPS):**
```
cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1272_CONSOLE_K2B/install_S1272_CONSOLE_K2B.sh
```
**Undo:** the same script with `--undo`.

**Proof:** walk 29/29 twice; control on today's files 1/29 (red, as it must be); a whole reading built on the 13-Dec database copy with the new files; the page run headless on that reading; a cold review by a separate reviewer (SAFE; its three improvements applied); rehearsed on a made-up root (dry, install, again, undo, drift, red at 4, red at 5).
