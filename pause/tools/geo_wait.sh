#!/bin/bash
# runs the given lists one after the other, once the lookups under way have ended
S=/tmp/claude-0/s/448338169709/scratchpad
while pgrep -f "tools/geo.py" > /dev/null; do sleep 5; done
for n in "$@"; do timeout 1500 /home/user/commodity-flows-atlas/.venv/bin/python -I $S/tools/geo.py $S/research/$n.txt > $S/research/$n.out 2>&1; done
grep -c '^##' $(for n in "$@"; do echo $S/research/$n.out; done)
