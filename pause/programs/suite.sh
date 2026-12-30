#!/bin/bash
# The whole Python suite on one commit: three clones, one shared list (the longest files first), one process a file. Prints the files that fail, the totals and the time.
# usage: suite.sh <commit> <folder for the clones and the logs>
R=/home/user/commodity-flows-atlas; COMMIT=$1; C=$2; T0=$(date +%s)
rm -rf "$C"; mkdir -p "$C/log"
for i in 1 2 3; do git clone -q "$R" "$C/c$i" && git -C "$C/c$i" checkout -q "$COMMIT" && ln -s "$R/web/node_modules" "$C/c$i/web/node_modules" || exit 2; done
first="test_monthly_trade.py test_monthly_step_stops.py test_census_first_load.py test_clean.py test_census_foreign.py test_census_imports.py test_lanes.py test_census_volume.py test_counted_twice.py"
( for f in $first; do echo "$f"; done; cd "$C/c1/pipeline/tests" && ls test_*.py | grep -vxF "$(for f in $first; do echo "$f"; done)" ) > "$C/list"
echo 0 > "$C/next"
worker() {
  while :; do
    n=$( ( flock 9; n=$(( $(cat "$C/next") + 1 )); echo "$n" > "$C/next"; echo "$n" ) 9> "$C/lock" )
    f=$(sed -n "${n}p" "$C/list"); [ -z "$f" ] && return
    ( cd "$C/c$1" && "$R/.venv/bin/python" -W ignore -m unittest discover -s pipeline/tests -p "$f" > "$C/log/$f.txt" 2>&1; echo "exit $?" >> "$C/log/$f.txt" )
  done
}
for i in 1 2 3; do worker $i & done; wait
echo "files $(wc -l < "$C/list"), logs $(ls "$C/log" | wc -l), tests $(grep -h '^Ran ' "$C"/log/*.txt | awk '{s+=$2} END {print s}'), $(( $(date +%s) - T0 )) s"
grep -L '^exit 0$' "$C"/log/*.txt | while read -r x; do echo "FAILED $(basename "$x" .txt): $(grep -E '^(FAIL|ERROR):' "$x" | head -5 | tr '\n' ';')"; done
echo "end of the list of failures"
