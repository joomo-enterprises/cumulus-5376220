#!/usr/bin/env bash
# grub-cfg-baseline.sh — back up /boot/grub/grub.cfg, record its SHA-256 and
# prove it parses. The countermeasure to #5376220's silent, deferred damage.
#
# Usage:
#   sudo ./grub-cfg-baseline.sh --save [--note "before 5.18.3 upgrade"]
#   sudo ./grub-cfg-baseline.sh --verify
#   sudo ./grub-cfg-baseline.sh --list
#   sudo ./grub-cfg-baseline.sh --restore /var/lib/owlman-grub/archive/grub.cfg.<stamp>
#
# Exit codes: 0 ok · 1 usage · 2 missing file · 3 parse failed · 4 baseline mismatch
set -Eeuo pipefail

GRUB_CFG="${GRUB_CFG:-/boot/grub/grub.cfg}"
STORE="${GRUB_STORE:-/var/lib/owlman-grub}"
BASELINE="$STORE/baseline.sha256"
ARCHIVE="$STORE/archive"
NOTE=""
MODE=""

log() { printf '%s %s\n' "$(date -u +%H:%M:%SZ)" "$*"; }
die() { local rc="$1"; shift; printf 'ERROR: %s\n' "$*" >&2; exit "$rc"; }

usage() {
  sed -n '2,12p' "$0" | sed 's/^# \{0,1\}//'
  exit "${1:-0}"
}

while [ $# -gt 0 ]; do
  case "$1" in
    --save)     MODE="save" ;;
    --verify)   MODE="verify" ;;
    --list)     MODE="list" ;;
    --restore)  MODE="restore"; RESTORE_FROM="${2:?--restore needs a file}"; shift ;;
    --note)     NOTE="${2:?--note needs text}"; shift ;;
    --grub-cfg) GRUB_CFG="${2:?--grub-cfg needs a path}"; shift ;;
    -h|--help)  usage 0 ;;
    *)          die 1 "unknown argument: $1 (try --help)" ;;
  esac
  shift
done
[ -n "$MODE" ] || usage 1

need() { command -v "$1" >/dev/null 2>&1 || die 2 "required command not found: $1"; }
need grub-script-check
need sha256sum

stamp() { date -u +%Y%m%dT%H%M%SZ; }

check_parse() {
  local f="$1"
  if grub-script-check "$f" >/dev/null 2>&1; then
    return 0
  fi
  return 1
}

case "$MODE" in
  save)
    [ "$(id -u)" -eq 0 ] || die 2 "run as root"
    [ -f "$GRUB_CFG" ] || die 2 "$GRUB_CFG not found"
    check_parse "$GRUB_CFG" || die 3 "$GRUB_CFG does not parse; refusing to baseline a broken file"

    install -d -m 0755 "$STORE" "$ARCHIVE"
    TS="$(stamp)"
    DEST="$ARCHIVE/grub.cfg.$TS"
    cp -a "$GRUB_CFG" "$DEST"
    HASH="$(sha256sum "$GRUB_CFG" | awk '{print $1}')"
    SIZE="$(stat -c %s "$GRUB_CFG")"
    MENU="$(grep -c '^[[:space:]]*menuentry' "$GRUB_CFG" || true)"

    printf '%s  %s\n' "$HASH" "$GRUB_CFG" > "$BASELINE"
    {
      printf 'saved_utc=%s\n' "$TS"
      printf 'source=%s\n' "$GRUB_CFG"
      printf 'sha256=%s\n' "$HASH"
      printf 'size=%s\n' "$SIZE"
      printf 'menuentry_count=%s\n' "${MENU:-0}"
      printf 'note=%s\n' "$NOTE"
      printf 'archive=%s\n' "$DEST"
    } > "$STORE/latest.meta"

    log "saved $GRUB_CFG -> $DEST"
    log "sha256=$HASH size=$SIZE menuentries=${MENU:-0}"
    log "baseline: $BASELINE"
    ;;

  verify)
    [ -f "$GRUB_CFG" ] || die 2 "$GRUB_CFG not found"
    check_parse "$GRUB_CFG" || die 3 "PARSE FAILED: $GRUB_CFG is not valid — do not reboot"
    HASH="$(sha256sum "$GRUB_CFG" | awk '{print $1}')"
    MENU="$(grep -c '^[[:space:]]*menuentry' "$GRUB_CFG" || true)"
    log "parse OK; sha256=$HASH menuentries=${MENU:-0}"
    if [ -f "$BASELINE" ]; then
      BASE="$(awk '{print $1}' "$BASELINE" | head -1)"
      if [ "$BASE" = "$HASH" ]; then
        log "matches baseline $BASE"
        exit 0
      fi
      log "MISMATCH: baseline=$BASE current=$HASH"
      log "A changed hash is expected after a boot-next (the pending target changed)."
      log "It is not expected without a change record: compare the archive copies."
      exit 4
    fi
    log "no baseline recorded yet ($BASELINE missing)"
    ;;

  list)
    [ -d "$ARCHIVE" ] || die 2 "no archive directory at $ARCHIVE"
    ls -1t "$ARCHIVE"/grub.cfg.* 2>/dev/null | while read -r f; do
      printf '%s  %s  %s\n' "$(sha256sum "$f" | awk '{print $1}')" "$(stat -c %s "$f")" "$f"
    done
    if [ -f "$STORE/latest.meta" ]; then
      echo "--- current baseline ---"
      cat "$STORE/latest.meta"
    fi
    ;;

  restore)
    [ "$(id -u)" -eq 0 ] || die 2 "run as root"
    [ -f "$RESTORE_FROM" ] || die 2 "$RESTORE_FROM not found"
    check_parse "$RESTORE_FROM" || die 3 "$RESTORE_FROM does not parse; refusing to install it"
    install -d -m 0755 "$ARCHIVE"
    cp -a "$GRUB_CFG" "$ARCHIVE/grub.cfg.pre-restore.$(stamp)" 2>/dev/null || true
    cp -a "$RESTORE_FROM" "$GRUB_CFG"
    check_parse "$GRUB_CFG" || die 3 "restored file does not parse; the switch is in the same state"
    HASH="$(sha256sum "$GRUB_CFG" | awk '{print $1}')"
    printf '%s  %s\n' "$HASH" "$GRUB_CFG" > "$BASELINE"
    log "restored $RESTORE_FROM -> $GRUB_CFG"
    log "sha256=$HASH; verify with --verify before rebooting"
    ;;
esac
