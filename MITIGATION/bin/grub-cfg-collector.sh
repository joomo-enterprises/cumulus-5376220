#!/usr/bin/env bash
# grub-cfg-collector.sh — node_exporter textfile collector for grub.cfg health.
#
# Reads the boot configuration under a SHARED lock, so it cannot overlap a
# `boot-next` run through boot-next-safe.sh (which takes the same lock
# exclusively). This is the serialisation half of the #5376220 mitigation: the
# writer and the reader no longer race, because they no longer run together.
#
# Install:
#   sudo install -m 0755 grub-cfg-collector.sh /usr/local/bin/
#   # root cron every minute, writing to the node_exporter textfile dir
#   * * * * * root /usr/local/bin/grub-cfg-collector.sh \
#       --out /var/lib/prometheus/node-exporter/grub_cfg.prom
#
# Metrics:
#   grub_cfg_parse_ok            1 = grub-script-check passed, 0 = failed
#   grub_cfg_present             1 = file exists
#   grub_cfg_menuentry_count     number of menuentry blocks
#   grub_cfg_size_bytes          file size
#   grub_cfg_mtime_seconds       mtime, unix seconds
#   grub_cfg_sha256_match        1 = matches baseline, 0 = differs, -1 = no baseline
#   grub_cfg_scrape_skipped      1 = lock busy, read skipped (written to
#                                <out>.skip.prom; main metrics left untouched)
set -Eeuo pipefail

GRUB_CFG="${GRUB_CFG:-/boot/grub/grub.cfg}"
BASELINE="${GRUB_BASELINE:-/var/lib/owlman-grub/baseline.sha256}"
LOCK="${GRUB_LOCK:-/run/owlman-grub.lock}"
OUT=""
LOCK_WAIT=2
PREFIX="grub_cfg"

log() { printf '%s %s\n' "$(date -u +%H:%M:%SZ)" "$*" >&2; }
die() { local rc="$1"; shift; printf 'ERROR: %s\n' "$*" >&2; exit "$rc"; }

while [ $# -gt 0 ]; do
  case "$1" in
    --out)      OUT="${2:?--out needs a path}"; shift ;;
    --grub-cfg) GRUB_CFG="${2:?--grub-cfg needs a path}"; shift ;;
    --baseline) BASELINE="${2:?--baseline needs a path}"; shift ;;
    --lock)     LOCK="${2:?--lock needs a path}"; shift ;;
    --wait)     LOCK_WAIT="${2:?--wait needs seconds}"; shift ;;
    -h|--help)  sed -n '2,30p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *)          die 1 "unknown argument: $1" ;;
  esac
  shift
done
[ -n "$OUT" ] || die 1 "--out is required (textfile collector directory)"

# Shared lock: many collectors may run together, but none may run during a
# boot-next wrapper's exclusive section.
SKIP_OUT="${OUT%.prom}.skip.prom"
exec 8>"$LOCK" 2>/dev/null || die 2 "cannot open lock $LOCK"
if ! flock -s -w "$LOCK_WAIT" 8; then
  # Do not read while a writer holds the lock. Touch ONLY a separate skip
  # file: the last good metric set stays in $OUT, so alerts keep their values.
  tmp="$(mktemp "${SKIP_OUT}.XXXXXX")"
  printf '# HELP %s_scrape_skipped read skipped because a writer held the lock\n' "$PREFIX" > "$tmp"
  printf '# TYPE %s_scrape_skipped gauge\n' "$PREFIX" >> "$tmp"
  printf '%s_scrape_skipped 1\n' "$PREFIX" >> "$tmp"
  mv "$tmp" "$SKIP_OUT"
  log "lock busy; read skipped, previous metrics left in place"
  exit 0
fi

present=0; parse_ok=0; menu=0; size=0; mtime=0; match=-1
if [ -f "$GRUB_CFG" ]; then
  present=1
  size="$(stat -c %s "$GRUB_CFG")"
  mtime="$(stat -c %Y "$GRUB_CFG")"
  menu="$(grep -c '^[[:space:]]*menuentry' "$GRUB_CFG" || true)"
  [ -n "$menu" ] || menu=0
  if command -v grub-script-check >/dev/null 2>&1; then
    if grub-script-check "$GRUB_CFG" >/dev/null 2>&1; then parse_ok=1; fi
  fi
  if [ -f "$BASELINE" ] && command -v sha256sum >/dev/null 2>&1; then
    base="$(awk '{print $1}' "$BASELINE" | head -1)"
    cur="$(sha256sum "$GRUB_CFG" | awk '{print $1}')"
    if [ "$base" = "$cur" ]; then match=1; else match=0; fi
  fi
fi

tmp="$(mktemp "${OUT}.XXXXXX")"
{
  printf '# HELP %s_parse_ok grub.cfg passes grub-script-check (1) or not (0)\n' "$PREFIX"
  printf '# TYPE %s_parse_ok gauge\n' "$PREFIX"
  printf '%s_parse_ok %s\n' "$PREFIX" "$parse_ok"
  printf '# HELP %s_present grub.cfg exists\n' "$PREFIX"
  printf '# TYPE %s_present gauge\n' "$PREFIX"
  printf '%s_present %s\n' "$PREFIX" "$present"
  printf '# HELP %s_menuentry_count menuentry blocks in grub.cfg\n' "$PREFIX"
  printf '# TYPE %s_menuentry_count gauge\n' "$PREFIX"
  printf '%s_menuentry_count %s\n' "$PREFIX" "$menu"
  printf '# HELP %s_size_bytes grub.cfg size\n' "$PREFIX"
  printf '# TYPE %s_size_bytes gauge\n' "$PREFIX"
  printf '%s_size_bytes %s\n' "$PREFIX" "$size"
  printf '# HELP %s_mtime_seconds grub.cfg mtime, unix seconds\n' "$PREFIX"
  printf '# TYPE %s_mtime_seconds gauge\n' "$PREFIX"
  printf '%s_mtime_seconds %s\n' "$PREFIX" "$mtime"
  printf '# HELP %s_sha256_match baseline comparison: 1 match, 0 differ, -1 no baseline\n' "$PREFIX"
  printf '# TYPE %s_sha256_match gauge\n' "$PREFIX"
  printf '%s_sha256_match %s\n' "$PREFIX" "$match"
} > "$tmp"
mv "$tmp" "$OUT"

# Clear a stale skip marker from a previous locked run.
tmp2="$(mktemp "${SKIP_OUT}.XXXXXX")"
printf '# HELP %s_scrape_skipped read skipped because a writer held the lock\n' "$PREFIX" > "$tmp2"
printf '# TYPE %s_scrape_skipped gauge\n' "$PREFIX" >> "$tmp2"
printf '%s_scrape_skipped 0\n' "$PREFIX" >> "$tmp2"
mv "$tmp2" "$SKIP_OUT"
