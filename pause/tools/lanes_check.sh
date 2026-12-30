#!/bin/bash
# lanes_check.sh CLONE   waits for the other builders of that clone, then runs build_lanes.py and lists what it changed
S=/tmp/claude-0/s/448338169709/scratchpad; cd $S/clones/$1 || exit 1
while pgrep -f "tools/rebuild.sh $1" > /dev/null; do sleep 5; done
echo "before: $(git status --short | wc -l) changed files"; s=$(date +%s)
.venv/bin/python -I pipeline/freight/build_lanes.py > $S/runs/lanes-$1.log 2>&1; echo "build_lanes rc=$? $(( $(date +%s)-s ))s"
git status --short | head -40; tail -5 $S/runs/lanes-$1.log
