#!/bin/bash
# undo_s1039.sh · kit S1039_SEPT_PHOTOS -- every answer S1039 wrote and nobody has changed since is put back (the photos return to
# the X-ray check screen); an answer someone gave since stays theirs.
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; VPY="${VPY:-/root/wa/venv/bin/python3}"
cd /tmp && FINANCE_DB="${DBF:-/root/finance/finance.db}" S1039_AUDIT="${S1039_AUDIT:-/root/finance/logs/xray_sept_S1039.json}" "$VPY" -B "$KDIR/s1039_sept.py" --undo
