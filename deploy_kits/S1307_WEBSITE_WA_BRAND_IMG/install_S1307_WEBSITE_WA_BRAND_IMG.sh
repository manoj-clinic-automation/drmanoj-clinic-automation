#!/bin/bash
# =============================================================================
#  install_S1307_WEBSITE_WA_BRAND_IMG.sh · kit S1307 (session S697, the parent, 14-Dec-2026)
#
#  One line on the VPS:
#    cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1307_WEBSITE_WA_BRAND_IMG/install_S1307_WEBSITE_WA_BRAND_IMG.sh
#  DRY=1 before bash: says what it would do, changes nothing.   --undo at the end: takes it out again.
#
#  THE OWNER, 06:07 IST 14-Dec: "the website one, do it". The website's WhatsApp chat widget (api-wa.co, widget aaauuj)
#  shows its brand picture from drmanojagarwal.in, which is not being renewed (D422). This puts ONE small must-use plugin
#  file on drmanojagarwal.com that shows the same picture from drmanojagarwal.com (the file is already there).
#  Nothing else on the website is touched: no database row, no theme, no other plugin. No program is restarted.
#  Safety: the PHP file is checked by the box's own PHP before it is placed; after placing, the home page must answer
#  200 and carry the new line -- if the home page breaks, the file is taken out again at once, by itself.
# =============================================================================
set -u
KIT="S1307_WEBSITE_WA_BRAND_IMG"
KDIR="$(cd "$(dirname "$0")" && pwd)"
SITE="${S1307_SITE:-/home/drmanojagarwal.com/public_html}"
URL="${S1307_URL:-https://drmanojagarwal.com/}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
SRC="$KDIR/to/s1307-wa-brand-img.php"
NAME="s1307-wa-brand-img.php"
MARK="s1307-wa-brand-img"
DRY="${DRY:-0}"
UNDO=0; [ "${1:-}" = "--undo" ] && UNDO=1
PLACED=0
HAVE_LOCK=0
on_exit() { [ "$HAVE_LOCK" = 1 ] && rm -rf "$LOCK"; }
trap on_exit EXIT
stop() { echo "!! STOPPED: $1"; echo "   Send a photo of this screen to Claude."; exit 1; }
echo "== $KIT ==$( [ "$DRY" = 1 ] && echo ' (DRY: nothing will be changed)')$( [ "$UNDO" = 1 ] && echo ' (UNDO)')"

echo "[1/6] the kit"
cd "$KDIR" || stop "kit folder not found"
md5sum -c SUMS.md5 --quiet >/dev/null 2>&1 || stop "the kit's files do not match SUMS.md5 -- nothing was changed"
WANT="$(md5sum "$SRC" | cut -c1-32)"
if [ "$DRY" != 1 ]; then
  [ -d "$(dirname "$LOCK")" ] || stop "the folder $(dirname "$LOCK") is missing -- nothing was changed"
  mkdir "$LOCK" 2>/dev/null || stop "another install is running (lock $LOCK). Wait 5 minutes and run the line again -- nothing was changed"
  HAVE_LOCK=1
fi
echo "      ok (plugin file ${WANT:0:8})"

echo "[2/6] the website"
[ -f "$SITE/wp-config.php" ] || stop "the website's wp-config.php is not at $SITE -- nothing was changed"
WPC="$SITE/wp-content"
[ -d "$WPC" ] || stop "no wp-content folder at $SITE -- nothing was changed"
OWN="$(stat -c '%U:%G' "$WPC")"
MU="$WPC/mu-plugins"
T="$MU/$NAME"
echo "      ok ($SITE, files owned by ${OWN%%:*})"

WP=""
for w in "${S1307_WP:-}" /usr/local/bin/wp /usr/bin/wp; do [ -n "$w" ] && [ -x "$w" ] && { WP="$w"; break; }; done
purge() {   # as the site's own user first (files it writes stay theirs), then as root
  local out
  if [ -n "$WP" ]; then
    if command -v runuser >/dev/null 2>&1 && out="$(runuser -u "${OWN%%:*}" -- "$WP" litespeed-purge all --path="$SITE" 2>&1)"; then
      echo "      page cache cleared (LiteSpeed, as ${OWN%%:*})"; return 0
    fi
    if out="$(HOME=/root "$WP" litespeed-purge all --path="$SITE" --allow-root 2>&1)"; then echo "      page cache cleared (LiteSpeed)"; return 0; fi
    echo "      the cache clear said: $(printf '%s' "$out" | tr '\n' ' ' | cut -c1-160)"
  fi
  echo "      (the page cache could not be cleared here; cached pages refresh by themselves within 7 days)"
  return 0
}
home_ok() {   # $1 = want the mark (1) or not (0). Prints the status; returns 0 when as wanted.
  local f code n
  f="$(mktemp)"
  code="$(curl -s -L -m 25 -o "$f" -w '%{http_code}' "${URL}?s1307=$(date +%s%N)")"
  n="$(grep -c "$MARK" "$f" 2>/dev/null)"
  if grep -q -i -E "critical error|Fatal error|Parse error" "$f"; then code="ERR"; fi
  rm -f "$f"
  echo "      home page: HTTP $code, new line present: $( [ "${n:-0}" -gt 0 ] && echo yes || echo no )"
  [ "$code" = "200" ] || return 1
  if [ "$1" = 1 ]; then [ "${n:-0}" -gt 0 ]; else [ "${n:-0}" -eq 0 ]; fi
}

if [ "$UNDO" = 1 ]; then
  echo "[3/6] undo"
  if [ ! -e "$T" ]; then echo "      not installed -- nothing to take out"; exit 0; fi
  HAVE="$(md5sum "$T" | cut -c1-32)"
  [ "$HAVE" = "$WANT" ] || stop "$T is not this kit's file (${HAVE:0:8}) -- left as it is"
  [ "$DRY" = 1 ] && { echo "      DRY: would remove $T"; exit 0; }
  rm -f "$T" || stop "could not remove $T"
  echo "[4/6] removed $T"
  echo "[5/6] cache"; purge
  echo "[6/6] check"; home_ok 0 || stop "after the undo the home page is not as expected (see the line above)"
  echo "== $KIT UNDONE =="
  exit 0
fi

echo "[3/6] the PHP check"
# The website's own PHP (CyberPanel lsphp, newest first) is asked first, then any other. A PHP that crashes or will not
# start is skipped (14-Dec 06:30: /usr/bin/php crashed on the box); a PHP that runs and finds a fault in the file STOPS.
PHP=""; TRIED=""
for p in "${S1307_PHP:-}" $(ls -d /usr/local/lsws/lsphp*/bin/php 2>/dev/null | sort -V -r) "$(command -v php 2>/dev/null)"; do
  [ -n "$p" ] && [ -x "$p" ] || continue
  case " $TRIED " in *" $p "*) continue;; esac
  TRIED="$TRIED $p"
  out="$("$p" -l "$SRC" 2>&1)"; rc=$?
  if [ "$rc" != 0 ] && ! printf '%s' "$out" | grep -q -i -E "parse error|syntax error|fatal error"; then
    out="$("$p" -n -l "$SRC" 2>&1)"; rc=$?          # the same PHP without its extensions (a crash is usually one of them)
    [ "$rc" = 0 ] && { PHP="$p -n"; break; }
  fi
  if [ "$rc" = 0 ]; then PHP="$p"; break; fi
  if printf '%s' "$out" | grep -q -i -E "parse error|syntax error|fatal error"; then
    stop "the plugin file does not pass PHP's own check ($p): $(printf '%s' "$out" | tr '\n' ' ' | cut -c1-160) -- nothing was changed"
  fi
  echo "      ($p could not run the check, exit $rc -- trying the next PHP)"
done
[ -n "$PHP" ] || stop "no PHP on the box could run the check (tried:${TRIED:- none}) -- nothing was changed"
echo "      ok ($PHP)"

echo "[4/6] place the file"
if [ -e "$T" ]; then
  HAVE="$(md5sum "$T" | cut -c1-32)"
  if [ "$HAVE" = "$WANT" ]; then
    echo "      ALREADY INSTALLED ($T)"
    [ "$DRY" = 1 ] && { home_ok 1 || true; exit 0; }
  else
    stop "$T exists with other contents (${HAVE:0:8}) -- nothing was changed"
  fi
elif [ "$DRY" = 1 ]; then
  echo "      DRY: would place $T (owner $OWN, mode 644)$( [ -d "$MU" ] || echo ', making the mu-plugins folder')"
  home_ok 0 || true; exit 0
else
  if [ ! -d "$MU" ]; then
    mkdir "$MU" || stop "could not make $MU"
    chown "$OWN" "$MU"; chmod 755 "$MU"
    echo "      made $MU"
  fi
  cp "$SRC" "$T.s1307tmp" && chown "$OWN" "$T.s1307tmp" && chmod 644 "$T.s1307tmp" && mv -f "$T.s1307tmp" "$T" || { rm -f "$T.s1307tmp"; stop "could not place $T"; }
  echo "      placed $T"
  PLACED=1
fi

echo "[5/6] cache"; purge

echo "[6/6] check"
if ! home_ok 1; then
  sleep 5
  if ! home_ok 1; then
    [ "$PLACED" = 1 ] || stop "the file was already there before this run and is LEFT in place; the home page is not as expected (see the line above)"
    rm -f "$T"; purge
    echo "!! the home page did not come back right -- the file was TAKEN OUT again"
    home_ok 0 || true
    stop "S1307 not installed (the website is as before)"
  fi
fi
echo "== $KIT INSTALLED =="
