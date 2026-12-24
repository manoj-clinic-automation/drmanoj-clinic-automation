# S1591_SWITCHES_SHORT — the Switches card made short

Scan App chat, session S763, 24-Dec-2026. His words at 06:58 IST: "Review and revise the switches page, it's too cumbersome."

**What it does:** `/root/assetapp/switches.py` changes from de3b978b to 76e5721f, and nothing else changes. The card on the month page (and the front page) now shows:
- **OFF first:** the switches that are off, each with one tap. With nothing off, it says "Everything is on."
- **Every area folded** (Scanning & papers, Sorting desk, Stock & procedure room, Machines…, Licences…), each showing how many are on and off. Tap an area to open it.
- **One line per switch:** the name, and its description small on one line.
- **A tap changes the switch where it is.** The page does not reload or jump, and the counts update.
- **The finance app's switches and "What went out"** are folded too.
- **Unchanged:** the same keys, the same tap door (owner only), the switch net and the register.

It opens at:
```
https://followup.dr-manoj.in/scanapp/desk/month#s551switches
```

**Install:**
```
cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1591_SWITCHES_SHORT/install_S1591_SWITCHES_SHORT.sh
```

**Undo:**
```
bash /root/deploy/repo/deploy_kits/S1591_SWITCHES_SHORT/undo_s1591.sh
```

**Proof**

- `walk_s1591.py`: 15 checks green. The live file (the control) has 10 red.
- The tap in place was driven in jsdom: both copies of the switch flip and the counts update.
- Rehearsed on a made-up root.
