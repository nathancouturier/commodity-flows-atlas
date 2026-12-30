#!/bin/bash
# waits for tonight's scheduled run of the weekly PortWatch job, follows it to its end, then prints its jobs
R=repos/nathancouturier/commodity-flows-atlas; id=
for i in $(seq 1 110); do
  if [ -z "$id" ]; then
    id=$(gh api "$R/actions/workflows/update-portwatch.yml/runs?per_page=3" --jq '[.workflow_runs[] | select(.created_at > "2026-12-30T19:10:00Z")] | last | .id // empty' 2>/dev/null)
    [ -n "$id" ] && echo "run $id found at $(date -u +%H:%M:%S)"
  fi
  if [ -n "$id" ]; then
    st=$(gh api "$R/actions/runs/$id" --jq '[.status,(.conclusion // "-")] | @tsv' 2>/dev/null)
    case "$st" in completed*) echo "ended $(date -u +%H:%M:%S): $st"; gh api "$R/actions/runs/$id/jobs" --jq '.jobs[] | [.name,.status,(.conclusion // "-"),.started_at,(.completed_at // "-")] | @tsv'; exit 0;; esac
  fi
  sleep 65
done
echo "not ended after two hours; last state: $id $st"
