#!/bin/bash
# nodesuite.sh LABEL CLONE   the site's node tests: the two long files side by side, then all the others two at a time
S=/tmp/claude-0/s/448338169709/scratchpad; L=$S/runs/$1; rm -rf $L; mkdir -p $L; cd $S/clones/$2/web
s=$(date +%s)
node --test scripts/validate-data.test.mjs > $L/validate-data.log 2>&1 & p1=$!
( node --test scripts/years.test.mjs > $L/years.log 2>&1; echo $? > $L/years.rc ) & p2=$!
node --test --test-concurrency=2 $(ls scripts/*.test.mjs | grep -v -e validate-data.test.mjs -e years.test.mjs) > $L/others.log 2>&1; echo $? > $L/others.rc
wait $p1; echo $? > $L/validate-data.rc; wait $p2
for x in validate-data years others; do echo "$x rc=$(cat $L/$x.rc) $(grep -E '^# (tests|pass|fail|skipped)' $L/$x.log | tr '\n' ' ')"; done; echo "$(( $(date +%s)-s ))s"
