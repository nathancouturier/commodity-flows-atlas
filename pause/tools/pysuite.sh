#!/bin/bash
# pysuite.sh LABEL CLONE...   the whole Python suite: one process per test file, the clones share one list (longest first)
S=/tmp/claude-0/s/448338169709/scratchpad; L=$S/runs/$1; shift; rm -rf $L; mkdir -p $L
first=$S/clones/$1
( cd $first/pipeline/tests; for f in test_monthly_trade.py test_monthly_step_stops.py; do [ -f $f ] && echo $f; done; ls -S test_*.py | grep -v -x -e test_monthly_trade.py -e test_monthly_step_stops.py ) > $L/queue
: > $L/results
worker() { local d=$S/clones/$1
  while :; do
    f=$(flock $L/lock bash -c "head -1 $L/queue; sed -i 1d $L/queue"); [ -z "$f" ] && break
    s=$(date +%s); (cd $d && PYTHONDONTWRITEBYTECODE=1 timeout 1500 .venv/bin/python -m unittest discover -s pipeline/tests -p $f > $L/${f%.py}.log 2>&1); rc=$?
    n=$(grep -o '^Ran [0-9]* test' $L/${f%.py}.log | grep -o '[0-9]*'); sk=$(grep -o 'skipped=[0-9]*' $L/${f%.py}.log | tail -1)
    flock $L/lock2 bash -c "echo '$rc $f ran=${n:-0} ${sk} $(( $(date +%s)-s ))s' >> $L/results"
  done; }
for c in "$@"; do worker $c & done; wait
awk '{r+=($1!=0); split($3,a,"="); t+=a[2]} END{print NR" files, "t" tests, "r" files failed"}' $L/results; grep -v '^0 ' $L/results; exit 0
