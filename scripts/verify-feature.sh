#!/usr/bin/env sh
# Local diagnostic runner. It deliberately does not record sensor state or Gate results.
# Usage: sh scripts/verify-feature.sh [feature-id]     (default: the in_progress feature)
# Env:   SKIP_SENSORS="ios"   skip a platform explicitly (result is incomplete, exit 3)
# Exit:  1 local check failed | 3 incomplete OR diagnostics passed without authoritative CI verification
set -eu
cd "$(dirname "$0")/.."
# shellcheck disable=SC1091
. ./harness.env

FEATURE_ID="${1:-}"
SKIP_SENSORS="${SKIP_SENSORS:-}"

step() { printf '\n==> %s\n' "$1"; }

step "1/5 Harness integrity and contract budgets"
python3 scripts/validate-harness.py
python3 .agents/hooks/check-contract-size.py
python3 scripts/scan-secrets.py

step "2/5 Forbidden local IDE / OS artifacts"
if find . -path ./.git -prune -o \( -name '*.xcuserstate' -o -name '.DS_Store' -o -name 'Thumbs.db' \) -print | grep -q .; then
  echo "ERROR: forbidden IDE/OS files found. Run: make clean-ide" >&2
  exit 1
fi
echo "clean"

step "3/5 Resolve feature"
if [ -z "$FEATURE_ID" ]; then
  FEATURE_ID="$(python3 scripts/feature.py next --active-only)"
fi
if [ -z "$FEATURE_ID" ]; then
  echo "No in_progress feature. Harness checks passed; nothing else to verify."
  exit 0
fi
echo "feature: $FEATURE_ID"

step "4/5 Spec sanity"
python3 scripts/feature.py check "$FEATURE_ID"

step "5/5 Platform sensors"
FAILED=""
PARTIAL=""
for p in $(python3 scripts/feature.py platforms "$FEATURE_ID"); do
  case " $SKIP_SENSORS " in
    *" $p "*) echo "SKIPPED (explicit): $p"; PARTIAL="$PARTIAL $p"; continue ;;
  esac
  rc=0
  sh scripts/sensor.sh "$p" || rc=$?
  case "$rc" in
    0) echo "LOCAL DIAGNOSTIC PASSED: $p (not authoritative)" ;;
    3) PARTIAL="$PARTIAL $p" ;;
    *) FAILED="$FAILED $p" ;;
  esac
done

printf '\n============================================\n'
if [ -n "$FAILED" ]; then
  echo "LOCAL DIAGNOSTICS FAILED:$FAILED. Fix and re-run."
  exit 1
fi
if [ -n "$PARTIAL" ]; then
  echo "LOCAL DIAGNOSTICS INCOMPLETE:$PARTIAL. No authoritative result was produced."
  exit 3
fi
echo "LOCAL DIAGNOSTICS PASSED for $FEATURE_ID."
echo "This is NOT an authoritative Gate and does not update feature state."
echo "Authoritative verification must be obtained from trusted CI for the exact commit."
exit 3
