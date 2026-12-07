#!/bin/sh
set -eu

vault="${WORK_OS_VAULT:-/vault}"
export WORK_OS_VAULT="$vault"

if [ -n "${GITHUB_TOKEN:-}" ] && [ -n "${GITHUB_REPO:-}" ] && [ ! -d "${vault}/.git" ]; then
  case "$GITHUB_REPO" in
    */*) ;;
    *) echo "GITHUB_REPO must be owner/name" >&2; exit 1 ;;
  esac
  case "$GITHUB_REPO" in
    *..*|*" "*|*"@"*|*"?"*|*"#"*) echo "GITHUB_REPO is not a repository name" >&2; exit 1 ;;
  esac
  askpass="$(mktemp)"
  cat > "$askpass" << 'EOF'
#!/bin/sh
case "$1" in
  *[Uu]sername*) printf '%s\n' "x-access-token" ;;
  *) printf '%s\n' "$GITHUB_TOKEN" ;;
esac
EOF
  chmod 700 "$askpass"
  GIT_ASKPASS="$askpass" GIT_TERMINAL_PROMPT=0 \
    git clone "https://github.com/${GITHUB_REPO}.git" "$vault"
  rm -f "$askpass"
  unset GIT_ASKPASS
fi

exec python -m workos_telegram
