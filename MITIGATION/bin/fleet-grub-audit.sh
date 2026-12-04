#!/usr/bin/env bash
# fleet-grub-audit.sh — read-only audit of /boot/grub/grub.cfg across a fleet.
#
# Answers three questions per switch:
#   1. does grub.cfg parse?
#   2. does its SHA-256 match the recorded baseline (if one is passed)?
#   3. how many menuentry blocks does it have, and what is the pending slot?
#
# It never writes to a switch, never reboots one and never runs boot-next.
#
# Usage:
#   ./fleet-grub-audit.sh --local
#   ./fleet-grub-audit.sh --inventory switches.txt --out audit.csv
#   ./fleet-grub-audit.sh --inventory switches.txt --baseline baseline.sha256
#
# Inventory format: one host per line; blank lines and # comments ignored.
#   leaf01
#   leaf02.example.net
#   admin@leaf03.example.net
#
# Exit codes: 0 all pass · 1 usage · 5 at least one failure
set -Eeuo pipefail

INVENTORY=""
OUT=""
BASELINE=""
LOCAL=0
SSH_USER=""
SSH_PORT="22"
TIMEOUT=12
PARALLEL=1

log() { printf '%s %s\n' "$(date -u +%H:%M:%SZ)" "$*" >&2; }
die() { local rc="$1"; shift; printf 'ERROR: %s\n' "$*" >&2; exit "$rc"; }

usage() {
  sed -n '2,20p' "$0" | sed 's/^# \{0,1\}//'
  exit "${1:-0}"
}

while [ $# -gt 0 ]; do
  case "$1" in
    --local)      LOCAL=1 ;;
    --inventory)  INVENTORY="${2:?--inventory needs a file}"; shift ;;
    --out)        OUT="${2:?--out needs a file}"; shift ;;
    --baseline)   BASELINE="${2:?--baseline needs a file}"; shift ;;
    --user)       SSH_USER="${2:?--user needs a name}"; shift ;;
    --port)       SSH_PORT="${2:?--port needs a number}"; shift ;;
    --timeout)    TIMEOUT="${2:?--timeout needs seconds}"; shift ;;
    --parallel)   PARALLEL="${2:?--parallel needs a number}"; shift ;;
    -h|--help)    usage 0 ;;
    *)            die 1 "unknown argument: $1 (try --help)" ;;
  esac
  shift
done

if [ "$LOCAL" -eq 0 ] && [ -z "$INVENTORY" ]; then
  die 1 "give --local or --inventory FILE"
fi
if [ "$LOCAL" -eq 1 ] && [ -n "$INVENTORY" ]; then
  die 1 "--local and --inventory are exclusive"
fi
[ -z "$INVENTORY" ] || [ -f "$INVENTORY" ] || die 1 "inventory not found: $INVENTORY"

BASE_HASH=""
if [ -n "$BASELINE" ]; then
  [ -f "$BASELINE" ] || die 1 "baseline not found: $BASELINE"
  BASE_HASH="$(awk '{print $1}' "$BASELINE" | head -1)"
fi

if [ -z "$OUT" ]; then
  OUT="grub-audit-$(date -u +%Y%m%dT%H%M%SZ).csv"
fi

REMOTE_CMD='set -u
cfg=/boot/grub/grub.cfg
if [ ! -f "$cfg" ]; then echo "MISSING|0|none|grub.cfg absent"; exit 0; fi
if command -v grub-script-check >/dev/null 2>&1; then
  if grub-script-check "$cfg" >/dev/null 2>&1; then parse=ok; else parse=fail; fi
else
  parse=unavailable
fi
menu=$(grep -c "^[[:space:]]*menuentry" "$cfg" 2>/dev/null || true)
hash=$(sha256sum "$cfg" | cut -d" " -f1)
pending=$(nv show system image 2>/dev/null | tr "\n" " " | sed "s/  */ /g" | cut -c1-160)
printf "%s|%s|%s|%s\n" "$parse" "${menu:-0}" "$hash" "$pending"'

printf 'host,status,parse,menuentries,sha256,baseline_match,detail\n' > "$OUT"

FAILURES=0
TOTAL=0

audit_one() {
  local target="$1"
  local dest="$target"
  local ssh_args=(-o BatchMode=yes -o StrictHostKeyChecking=accept-new -o ConnectTimeout="$TIMEOUT" -p "$SSH_PORT")
  if [ -n "$SSH_USER" ]; then dest="${SSH_USER}@${target}"; fi

  local raw
  if ! raw="$(ssh "${ssh_args[@]}" "$dest" "$REMOTE_CMD" 2>/dev/null)"; then
    printf '%s,UNREACHABLE,,,,,ssh failed or timed out\n' "$target"
    return 1
  fi

  local parse menu hash pending match status
  IFS='|' read -r parse menu hash pending <<< "$raw"
  [ -n "${parse:-}" ] || parse="unknown"
  [ -n "${menu:-}" ] || menu="0"
  [ -n "${hash:-}" ] || hash="none"
  match="n/a"
  status="PASS"
  if [ "$parse" = "fail" ]; then
    status="FAIL"
  elif [ "$parse" = "MISSING" ] || [ "$parse" = "unavailable" ]; then
    status="WARN"
  fi
  if [ -n "$BASE_HASH" ] && [ "$hash" != "none" ]; then
    if [ "$hash" = "$BASE_HASH" ]; then match="yes"; else
      match="no"
      [ "$status" = "PASS" ] && status="WARN"
    fi
  fi
  local detail
  detail="$(printf '%s' "${pending:-}" | tr ',' ';' | tr -d '"')"
  printf '%s,%s,%s,%s,%s,%s,"%s"\n' "$target" "$status" "$parse" "$menu" "$hash" "$match" "$detail"
  [ "$status" = "FAIL" ]
}

if [ "$LOCAL" -eq 1 ]; then
  TOTAL=1
  if ! raw="$(bash -c "$REMOTE_CMD" 2>/dev/null)"; then
    printf 'localhost,UNREACHABLE,,,,,local check failed\n' >> "$OUT"
    FAILURES=1
  else
    IFS='|' read -r parse menu hash pending <<< "$raw"
    match="n/a"
    if [ -n "$BASE_HASH" ]; then
      if [ "$hash" = "$BASE_HASH" ]; then match="yes"; else match="no"; fi
    fi
    status="PASS"
    case "$parse" in
      fail) status="FAIL" ;;
      MISSING) status="FAIL" ;;
      unavailable) status="WARN" ;;
    esac
    printf 'localhost,%s,%s,%s,%s,%s,"%s"\n' "$status" "${parse:-unknown}" "${menu:-0}" "${hash:-none}" "$match" "$(printf '%s' "${pending:-}" | tr ',' ';')" >> "$OUT"
    if [ "$status" = "FAIL" ]; then FAILURES=1; fi
  fi
else
  mapfile -t HOSTS < <(grep -vE '^[[:space:]]*(#|$)' "$INVENTORY")
  TOTAL="${#HOSTS[@]}"
  [ "$TOTAL" -gt 0 ] || die 1 "inventory has no hosts"

  if [ "$PARALLEL" -gt 1 ]; then
    TMPDIR_AUDIT="$(mktemp -d)"
    running=0
    for h in "${HOSTS[@]}"; do
      ( audit_one "$h" > "$TMPDIR_AUDIT/$(printf '%s' "$h" | tr '/:@' '___').row" 2>&1; echo $? > "$TMPDIR_AUDIT/$(printf '%s' "$h" | tr '/:@' '___').rc" ) &
      running=$((running + 1))
      if [ "$running" -ge "$PARALLEL" ]; then wait -n || true; running=$((running - 1)); fi
    done
    wait || true
    for f in "$TMPDIR_AUDIT"/*.row; do
      cat "$f" >> "$OUT"
      rc_file="${f%.row}.rc"
      if [ -f "$rc_file" ] && [ "$(cat "$rc_file")" != "0" ]; then FAILURES=$((FAILURES + 1)); fi
    done
    rm -rf "$TMPDIR_AUDIT"
  else
    for h in "${HOSTS[@]}"; do
      if ! audit_one "$h" >> "$OUT"; then FAILURES=$((FAILURES + 1)); fi
    done
  fi
fi

log "wrote $OUT ($TOTAL hosts, $FAILURES failing)"
if [ "$FAILURES" -gt 0 ]; then
  log "FAILURES: $FAILURES — inspect the rows marked FAIL/UNREACHABLE"
  exit 5
fi
exit 0
