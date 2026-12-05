#!/usr/bin/env bash
# 아침 보고 전에 수집 워크플로를 수동 실행하고 끝날 때까지(최대 25분) 기다린다.
# 정기 cron이 몇 시간씩 늦게 도는 날이 있어서 보고 직전에 최신값을 만든다. (2026-12-06)
set -u
REPO="huh0303-cmyk/-WP-QWEN-autobot"
WFS="daily-google-metrics-snapshot.yml daily-site-traffic.yml blogger-total-pageviews-sync.yml"
START=$(date -u +%Y-%m-%dT%H:%M:%SZ)
for wf in $WFS; do
  gh api -X POST "repos/$REPO/actions/workflows/$wf/dispatches" -f ref=main >/dev/null 2>&1 \
    && echo "dispatched $wf" || echo "dispatch failed $wf"
done
sleep 60
for i in $(seq 1 24); do
  pending=0
  for wf in $WFS; do
    st=$(gh api "repos/$REPO/actions/workflows/$wf/runs?per_page=1&created=>=$START" --jq '.workflow_runs[0].status // "none"' 2>/dev/null)
    [ "$st" = "completed" ] || [ "$st" = "none" ] || pending=$((pending+1))
  done
  [ "$pending" -eq 0 ] && break
  sleep 60
done
for wf in $WFS; do
  echo "$wf: $(gh api "repos/$REPO/actions/workflows/$wf/runs?per_page=1&created=>=$START" --jq '.workflow_runs[0] | (.status // "none") + " " + (.conclusion // "")' 2>/dev/null)"
done
sleep 20  # 커밋 반영 여유
