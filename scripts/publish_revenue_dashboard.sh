#!/usr/bin/env bash
# Rebuild docs/revenue_dashboard.json on top of the newest main and push it.
# Run after a workflow has pushed its own data. The file is generated, so it is
# always rebuilt from main rather than merged (several workflows refresh it).
set -u
git config user.name "${GIT_BOT_NAME:-korea365-revenue-bot}"
git config user.email "actions@users.noreply.github.com"
for attempt in 1 2 3; do
  git fetch -q origin main && git reset -q --hard origin/main || { sleep 5; continue; }
  python scripts/revenue_dashboard.py || exit 1
  git add docs/revenue_dashboard.json
  if git diff --cached --quiet; then echo "Revenue dashboard unchanged"; exit 0; fi
  git commit -q -m "data: refresh revenue S/A/B dashboard [skip ci]"
  if git push -q origin HEAD:main; then echo "Revenue dashboard pushed (attempt $attempt)"; exit 0; fi
  echo "Push rejected, retrying on newer main"; sleep $((attempt * 5))
done
echo "Revenue dashboard not pushed after 3 attempts"; exit 1
