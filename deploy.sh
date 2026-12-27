#!/usr/bin/env bash
set -euo pipefail
REPO_NAME="${1:-hindi-shorts-autopilot}"
VISIBILITY="${2:---public}"

gh auth status >/dev/null 2>&1 || gh auth login --web --git-protocol https
if [ ! -d ".git" ]; then
  git init -b main
  git add -A
  git commit -m "Initial Hindi Shorts Autopilot setup"
fi

OWNER="$(gh api user --jq .login | tr -d '\r\n')"
FULL="$OWNER/$REPO_NAME"
if ! gh repo view "$FULL" >/dev/null 2>&1; then
  gh repo create "$REPO_NAME" "$VISIBILITY" --source . --remote origin --push
else
  git remote get-url origin >/dev/null 2>&1 || git remote add origin "https://github.com/$FULL.git"
  git push -u origin main
fi

gh api -X POST "repos/$FULL/pages" -f source[branch]=main -f source[path]="/docs" >/dev/null 2>&1 || \
  gh api -X PUT "repos/$FULL/pages" -f source[branch]=main -f source[path]="/docs" >/dev/null 2>&1 || true

echo "Repo : https://github.com/$FULL"
echo "Phone: https://$OWNER.github.io/$REPO_NAME/"
