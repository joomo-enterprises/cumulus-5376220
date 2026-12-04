#!/usr/bin/env bash
# boot-next-safe.sh — run `nv action boot-next system image ...` without the
# #5376220 race: quiesce the image-inventory reader, run, verify, abort on fail.
#
# Cumulus Linux 5.18.x. MITIGATION ONLY — there is no vendor fix for #5376220.
#
# Usage:
#   sudo ./boot-next-safe.sh --dry-run
#   sudo ./boot-next-safe.sh --yes
#   sudo ./boot-next-safe.sh --yes --image rollback
#   sudo ./boot-next-safe.sh --yes --expect-target "5.18.3"
#
# Exit codes: 0 ok · 1 usage · 2 precondition · 3 action failed · 4 verify failed
set -Eeuo pipefail

GRUB_CFG="${GRUB_CFG:-/boot/grub/grub.cfg}"
BASELINE="${GRUB_BASELINE:-/var/lib/owlman-grub/baseline.sha256}"
LOCK="/run/owlman-grub.lock"   # shared with grub-cfg-collector.sh
EXPORTER_UNIT="prometheus-node-exporter"
IMAGE="other"
ASSUME_YES=0
DRY_RUN=0
SKIP_EXPORTER_STOP=0
KEEP_QUIET=0
EXPECT_TARGET=""
ACTION_TIMEOUT=300
STOPPED_EXPORTER=0
VERIFY_OK=0

log()  { printf '%s %s\n' "$(date -u +%H:%M:%SZ)" "$*"; }
die()  { local rc="$1"; shift; printf 'ERROR: %s\n' "$*" >&2; exit "$rc"; }
need() { command -v "$1" >/dev/null 2>&1 || die 2 "required command not found: $1"; }

usage() {
  sed -n '2,18p' "$0" | sed 's/^# \{0,1\}//'
  exit "${1:-0}"
}

while [ $# -gt 0 ]; do
  case "$1" in
    --yes|-y)            ASSUME_YES=1 ;;
    --dry-run|-n)        DRY_RUN=1 ;;
    --image)             IMAGE="${2:?--image needs other|rollback}"; shift ;;
    --baseline)          BASELINE="${2:?--baseline needs a path}"; shift ;;
    --exporter-unit)     EXPORTER_UNIT="${2:?--exporter-unit needs a name}"; shift ;;
    --action-timeout)    ACTION_TIMEOUT="${2:?--action-timeout needs seconds}"; shift ;;
    --expect-target)     EXPECT_TARGET="${2:?--expect-target needs a string}"; shift ;;
    --lock)              LOCK="${2:?--lock needs a path}"; shift ;;
    --skip-exporter-stop) SKIP_EXPORTER_STOP=1 ;;
    --keep-quiet)        KEEP_QUIET=1 ;;
    -h|--help)           usage 0 ;;
    *)                   die 1 "unknown argument: $1 (try --help)" ;;
  esac
  shift
done

case "$IMAGE" in other|rollback) ;; *) die 1 "--image must be other or rollback" ;; esac
[ "$(id -u)" -eq 0 ] || die 2 "run as root"
need nv
need grub-script-check
need sha256sum

cleanup() {
  local rc=$?
  if [ "$STOPPED_EXPORTER" -eq 1 ] && [ "$KEEP_QUIET" -eq 0 ]; then
    if [ "$VERIFY_OK" -eq 1 ] || [ "$DRY_RUN" -eq 1 ]; then
      log "restarting $EXPORTER_UNIT"
      systemctl start "$EXPORTER_UNIT" || log "WARNING: could not restart $EXPORTER_UNIT"
    else
      log "leaving $EXPORTER_UNIT stopped: verification failed, keep the switch quiet"
      log "after restoring a good grub.cfg, run: systemctl start $EXPORTER_UNIT"
    fi
  fi
  exit "$rc"
}
trap cleanup EXIT

parse_ok() {
  grub-script-check "$GRUB_CFG" >/dev/null 2>&1
}

menuentry_count() {
  grep -c '^[[:space:]]*menuentry' "$GRUB_CFG" 2>/dev/null || true
}

hash_cfg() { sha256sum "$GRUB_CFG" | awk '{print $1}'; }

save_baseline() {
  local h="$1"
  install -d -m 0755 "$(dirname "$BASELINE")"
  printf '%s  %s\n' "$h" "$GRUB_CFG" > "$BASELINE"
  log "baseline written to $BASELINE"
}

log "=== boot-next-safe: image=$IMAGE dry_run=$DRY_RUN ==="

# ---------------------------------------------------------------- 0. lock
exec 9>"$LOCK"
if ! flock -n 9; then
  die 2 "another boot-next-safe run (or a collector) holds $LOCK"
fi
log "lock acquired: $LOCK"

# ---------------------------------------------------------------- 1. preflight
[ -f "$GRUB_CFG" ] || die 2 "$GRUB_CFG does not exist"
if ! parse_ok; then
  die 2 "$GRUB_CFG already fails grub-script-check — repair before any image action"
fi

PRE_HASH="$(hash_cfg)"
PRE_MENU="$(menuentry_count)"
[ "${PRE_MENU:-0}" -ge 1 ] || die 2 "no menuentry blocks in $GRUB_CFG"
log "pre-check OK: hash=$PRE_HASH menuentries=$PRE_MENU"

if [ -f "$BASELINE" ]; then
  BASE_HASH="$(awk '{print $1}' "$BASELINE" | head -1)"
  if [ "$BASE_HASH" != "$PRE_HASH" ]; then
    log "WARNING: current grub.cfg differs from baseline $BASE_HASH"
    log "         this may be an earlier unchecked write; investigate before proceeding"
    [ "$ASSUME_YES" -eq 1 ] || die 2 "hash differs from baseline; re-run with --yes only after review"
  else
    log "matches baseline $BASE_HASH"
  fi
else
  log "no baseline at $BASELINE (run grub-cfg-baseline.sh --save while healthy)"
fi

nv show system image || log "WARNING: 'nv show system image' failed; continuing with file checks only"

if [ "$DRY_RUN" -eq 1 ]; then
  log "dry run: would stop $EXPORTER_UNIT, run 'nv action boot-next system image $IMAGE', then verify"
  exit 0
fi

if [ "$ASSUME_YES" -ne 1 ]; then
  printf 'Proceed with boot-next %s on this switch? [yes/no] ' "$IMAGE"
  read -r answer
  [ "$answer" = "yes" ] || die 1 "aborted by operator"
fi

# ---------------------------------------------------------------- 2. quiesce reader
if [ "$SKIP_EXPORTER_STOP" -eq 1 ]; then
  log "WARNING: --skip-exporter-stop set; the inventory reader may still race the write"
else
  if systemctl list-unit-files 2>/dev/null | grep -q "^${EXPORTER_UNIT}\.service"; then
    if systemctl is-active --quiet "$EXPORTER_UNIT"; then
      log "stopping $EXPORTER_UNIT"
      systemctl stop "$EXPORTER_UNIT"
      STOPPED_EXPORTER=1
    else
      log "$EXPORTER_UNIT already inactive"
    fi
    if systemctl is-active --quiet "$EXPORTER_UNIT"; then
      die 2 "$EXPORTER_UNIT is still active; refusing to write grub.cfg"
    fi
  else
    log "WARNING: unit $EXPORTER_UNIT not found; confirm the inventory reader name"
  fi
fi

# Confirm no process still holds the file. Missing fuser/lsof is not fatal,
# but a listed holder is.
if command -v fuser >/dev/null 2>&1; then
  if fuser "$GRUB_CFG" >/dev/null 2>&1; then
    fuser -v "$GRUB_CFG" >&2 || true
    die 2 "a process still holds $GRUB_CFG; stop it before the action"
  fi
fi
if command -v lsof >/dev/null 2>&1; then
  if lsof "$GRUB_CFG" >/dev/null 2>&1; then
    lsof "$GRUB_CFG" >&2 || true
    die 2 "a process still holds $GRUB_CFG; stop it before the action"
  fi
fi
log "no open handles on $GRUB_CFG"

# Keep a copy of the pre-change file next to the baseline.
STORE="$(dirname "$BASELINE")"
install -d -m 0755 "$STORE/prechange"
cp -a "$GRUB_CFG" "$STORE/prechange/grub.cfg.$(date -u +%Y%m%dT%H%M%SZ)"

# ---------------------------------------------------------------- 3. run
if [ "$IMAGE" = "rollback" ]; then
  # NVIDIA syntax: nv action boot-next system image <partition-id> rollback
  NV_ARGS=(boot-next system image other rollback)
else
  NV_ARGS=(boot-next system image "$IMAGE")
fi
log "running: nv action ${NV_ARGS[*]}"
set +e
timeout "$ACTION_TIMEOUT" nv action "${NV_ARGS[@]}"
RC=$?
set -e
if [ "$RC" -ne 0 ]; then
  if [ "$RC" -eq 124 ]; then
    log "ACTION TIMED OUT. Do NOT rerun and do NOT reboot."
    log "Find the request id: grep 'ActionKey.*boot-next' /var/log/nvued.log"
    log "Resolve the action state before any further write."
  fi
  die 3 "nv action failed with exit $RC"
fi
log "action returned success (completion, not validity — verifying)"

# ---------------------------------------------------------------- 4. verify
sleep 1
VERIFY_OK=0
if parse_ok; then
  POST_HASH="$(hash_cfg)"
  POST_MENU="$(menuentry_count)"
  log "post-check: hash=$POST_HASH menuentries=$POST_MENU"
  if [ "${POST_MENU:-0}" -lt 1 ]; then
    log "FAIL: no menuentry blocks after the action"
  elif [ "${POST_MENU:-0}" -lt "${PRE_MENU:-0}" ]; then
    log "FAIL: menuentry count dropped from $PRE_MENU to $POST_MENU"
  elif ! grep -q '^[[:space:]]*linux' "$GRUB_CFG"; then
    log "FAIL: no linux line in grub.cfg"
  else
    VERIFY_OK=1
  fi
else
  log "FAIL: grub-script-check rejects $GRUB_CFG after the action"
fi

if [ -n "$EXPECT_TARGET" ]; then
  if nv show system image 2>/dev/null | grep -qi -- "$EXPECT_TARGET"; then
    log "pending target contains '$EXPECT_TARGET'"
  else
    log "FAIL: 'nv show system image' does not mention '$EXPECT_TARGET'"
    VERIFY_OK=0
  fi
fi

if [ "$VERIFY_OK" -ne 1 ]; then
  log "=== VERIFICATION FAILED — DO NOT REBOOT ==="
  log "A pre-change copy is in $STORE/prechange/"
  log "Restore with: grub-cfg-baseline.sh --restore <copy>"
  die 4 "grub.cfg did not pass verification after boot-next"
fi

log "=== VERIFIED: grub.cfg parses and still has its kernel entries ==="
log "Reboot only in a controlled window with console access (config/reboot-window.md)."
exit 0
