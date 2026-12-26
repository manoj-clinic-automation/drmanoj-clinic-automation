T=$(mktemp -d); M=$HOME/s781/k2/mirror_s1639.sh
mkrc() { printf '#!/bin/sh\ncase "$1" in version) echo "rclone v1.60.1";; lsd) [ -n "$BADTOK" ] && echo "Failed to lsd: couldn'"'"'t fetch token: invalid_client: abcdefghijklmnopqrstuvwxyz0123" >&2 && exit 1; exit 0;; esac\n' > "$1"; chmod +x "$1"; }
base() { rm -rf $T/*; mkdir -p $T/bin $T/cron $T/cfg $T/opt; echo "[healthmirror]" > $T/cfg/rclone.conf
  printf '30 2 * * * /bin/echo ran >> %s/ran.log 2>&1 ; /bin/true health_mirror.py $? # HEALTH_MIRROR\n' $T > $T/ct; }
E() { env MIRROR_MADE=$T/made RCLONE_CONF=$T/cfg/rclone.conf CRONTAB_CMD="cat $T/ct" RCLONE_LINK=$T/bin/rclone CRON_PATH=$T/bin RCLONE_CANDIDATES="$T/opt/rclone" "$@"; }
echo "== 1 rclone elsewhere: linked, sign-in answers, started"; base; mkrc $T/opt/rclone; E APT_CMD=false bash $M; echo "exit=$?"; sleep 1; cat $T/ran.log 2>/dev/null; ls -l $T/bin | tail -1
echo "== 2 undo"; E bash $M --undo; ls $T/bin
echo "== 3 nowhere, apt fails"; base; E APT_CMD=false bash $M; echo "exit=$?"
echo "== 4 nowhere, apt puts it in"; base; printf '#!/bin/sh\n' > $T/apt; echo "cat $T/opt/rc.tpl > $T/bin/rclone; chmod +x $T/bin/rclone" >> $T/apt; chmod +x $T/apt; mkrc $T/opt/rc.tpl; E APT_CMD=$T/apt bash $M; echo "exit=$?"
echo "== 5 the sign-in is gone"; base; mkrc $T/opt/rclone; : > $T/cfg/rclone.conf; E APT_CMD=false bash $M; echo "exit=$?"
echo "== 6 the sign-in refused (retired client)"; base; mkrc $T/opt/rclone; E APT_CMD=false BADTOK=1 bash $M; echo "exit=$?"
echo "== 7 dry"; base; mkrc $T/opt/rclone; E APT_CMD=false MIRROR_DRY=1 bash $M; echo "exit=$?"
rm -rf $T
