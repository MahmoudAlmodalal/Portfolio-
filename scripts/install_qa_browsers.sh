#!/usr/bin/env bash
# Run on the disposable Linux visual-QA runner, after pip installs Playwright.
set -euo pipefail

case "${1:-}" in
  renders) browsers=(chromium) ;;
  focused|focused-journeys|interactions) browsers=(chromium firefox webkit) ;;
  *) echo "Unknown portfolio browser test group: ${1:-<missing>}" >&2; exit 2 ;;
esac

# An intermittent APT mirror error should not require rerunning a whole suite.
# Keep failures visible; a second failure still stops the job before any tests.
if ! python -m playwright install-deps "${browsers[@]}"; then
  echo "::warning title=Browser dependencies::First install attempt failed. Retrying once in 10 seconds."
  sleep 10
  python -m playwright install-deps "${browsers[@]}"
fi
python -m playwright install "${browsers[@]}"
