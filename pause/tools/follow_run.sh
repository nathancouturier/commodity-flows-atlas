#!/bin/bash
# waits for one run of GitHub Actions to end and prints its jobs
ID=$1
while :; do
  s=$(gh api "repos/nathancouturier/commodity-flows-atlas/actions/runs/$ID" --jq '"\(.status) \(.conclusion)"' 2>/dev/null)
  case "$s" in completed*) echo "run $ID: $s $(date -u +%H:%M:%S)"; gh api "repos/nathancouturier/commodity-flows-atlas/actions/runs/$ID/jobs?per_page=50" --jq '.jobs[] | "\(.name): \(.conclusion) \(.started_at) \(.completed_at)"'; exit 0;; esac
  sleep 30
done
