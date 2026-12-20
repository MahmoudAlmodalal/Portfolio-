#!/usr/bin/env bash
# Run on the disposable Linux visual-QA runner, after pip installs Playwright.
set -euo pipefail

case "${1:-}" in
  renders) browsers=(chromium) ;;
  focused|focused-journeys|focused-journeys-b|interactions) browsers=(chromium firefox webkit) ;;
  *) echo "Unknown portfolio browser test group: ${1:-<missing>}" >&2; exit 2 ;;
esac

dependencies=(python -m playwright install-deps)
if [[ "${2:-}" == "--hosted-ubuntu" ]]; then
  # GitHub's Ubuntu 24.04 runner also includes optional third-party indexes.
  # Scope APT to Ubuntu's signed archives for this subprocess only.
  qa_apt_dir="$(mktemp -d)"
  trap 'rm -rf -- "$qa_apt_dir"' EXIT
  mkdir "$qa_apt_dir/sources.list.d"
  cat > "$qa_apt_dir/sources.list.d/ubuntu.sources" <<'APT_SOURCES'
Types: deb
URIs: https://archive.ubuntu.com/ubuntu/
Suites: noble noble-updates noble-backports
Components: main restricted universe multiverse
Signed-By: /usr/share/keyrings/ubuntu-archive-keyring.gpg

Types: deb
URIs: https://security.ubuntu.com/ubuntu/
Suites: noble-security
Components: main restricted universe multiverse
Signed-By: /usr/share/keyrings/ubuntu-archive-keyring.gpg
APT_SOURCES
  printf 'Dir::Etc::sourcelist "/dev/null";\nDir::Etc::sourceparts "%s";\n' \
    "$qa_apt_dir/sources.list.d" > "$qa_apt_dir/apt.conf"
  echo "Installing browser libraries from signed Ubuntu archives only."
  dependencies=(sudo env "APT_CONFIG=$qa_apt_dir/apt.conf" "$(command -v python)" -m playwright install-deps)
elif [[ -n "${2:-}" ]]; then
  echo "Unknown browser installation option: $2" >&2
  exit 2
fi

# Keep failures visible; the same signed sources are used if a transient
# issue occurs. Browser binaries themselves are installed as the runner user.
if ! "${dependencies[@]}" "${browsers[@]}"; then
  echo "::warning title=Browser dependencies::First install attempt failed. Retrying once in 10 seconds."
  sleep 10
  "${dependencies[@]}" "${browsers[@]}"
fi
python -m playwright install "${browsers[@]}"
