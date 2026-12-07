#!/bin/sh
# Install the wheel and run the documented quickstart against a local remote.
set -eu

ROOT=$(CDPATH= cd -- "$(dirname "$0")/.." && pwd)
WORK=$(mktemp -d)
cleanup() {
  rm -rf "$WORK"
}
trap cleanup EXIT

python3 -m venv "$WORK/venv"
"$WORK/venv/bin/python" -m pip install --quiet --upgrade pip
"$WORK/venv/bin/python" -m pip install --quiet "$ROOT"
WORKOS="$WORK/venv/bin/workos"
test -x "$WORKOS"

VAULT="$WORK/vault"
BARE="$WORK/origin.git"
"$WORKOS" init --vault "$VAULT"
"$WORKOS" capture \
  --vault "$VAULT" \
  --operation task \
  --text "Name the first ten manuals." \
  --event-id task-1001 \
  --channel cli
"$WORKOS" validate --vault "$VAULT"

git init -b main "$VAULT" >/dev/null
git init --bare -b main "$BARE" >/dev/null
git -C "$VAULT" remote add origin "$WORK/missing.git"
if "$WORKOS" sync --vault "$VAULT" --message "initial vault" --initial --push; then
  echo "first push to a missing remote succeeded" >&2
  exit 1
fi
test "$(git -C "$VAULT" rev-list --count HEAD)" = "1"
git -C "$VAULT" ls-tree -r --name-only HEAD | grep -q "06_Templates/Template - Daily Note.md"
git -C "$VAULT" ls-tree -r --name-only HEAD | grep -q "01_Daily/.gitkeep"
git -C "$VAULT" remote set-url origin "$BARE"
"$WORKOS" sync --vault "$VAULT" --message "initial vault" --initial --push
test "$(git --git-dir="$BARE" rev-list --count main)" = "1"

printf '\nchanged\n' >> "$VAULT/06_Templates/Template - Daily Note.md"
if "$WORKOS" sync --vault "$VAULT" --message "initial vault" --initial --push; then
  echo "template change was accepted on the initial retry" >&2
  exit 1
fi
git -C "$VAULT" checkout -- "06_Templates/Template - Daily Note.md"
test "$(git --git-dir="$BARE" rev-list --count main)" = "1"

git clone "$BARE" "$WORK/clone" >/dev/null
"$WORKOS" validate --vault "$WORK/clone"
"$WORKOS" capture \
  --vault "$WORK/clone" \
  --operation note \
  --text "A capture on the fresh clone." \
  --event-id note-2002 \
  --channel cli
"$WORKOS" validate --vault "$WORK/clone"
echo "quickstart smoke: ok"
