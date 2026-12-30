#!/bin/bash
# The repository's own checks, split into independent parts that run at the same time, each on its own snapshot of the tree.
#   fast.sh web        type check, every node test file (the slow one in 4 parts), data validator, build + size + static pages
#   fast.sh py [glob]  every Python test module (or those matching the globs), 4 at a time, each worker on its own copy
# Nothing is written in the repository.
set -u
R=/home/user/commodity-flows-atlas
SRC=${REPO:-$R}   # another working copy of the same commit may be checked: REPO=<folder> fast.sh web
S=/tmp/claude-0/s/976777888693/scratchpad
MODE=$1; shift
# every background command is a group of its own that gets an equal share of the processors, whatever its nice: the checks get more
echo -7 > /proc/$$/autogroup 2>/dev/null || true
# one run of a kind at a time: a second one waits for the first (they would share the folder)
exec 8>"$S/run-$MODE.lock"; flock 8
RUN=$S/run-$MODE; rm -rf "$RUN"; mkdir -p "$RUN/out"
snap() { # snap <dir>
  mkdir -p "$1"
  tar -C "$SRC" --exclude=./.git --exclude=./web/node_modules --exclude=./web/dist --exclude=./.venv --exclude=./raw --exclude=__pycache__ -cf - . | tar -C "$1" -xf -
  # the git folder of the copy that is checked when it has its own: some tests ask git which files are tracked
  local G="$R"; [ -d "$SRC/.git" ] && G="$SRC"
  tar -C "$G" -cf - ./.git | tar -C "$1" -xf -
  ln -sfn "$R/web/node_modules" "$1/web/node_modules"
}
T0=$(date +%s)
if [ "$MODE" = web ]; then
  snap "$RUN/t"
  cd "$RUN/t/web"
  # the slow test file, cut in 4 by the index of its steps: each step edits its own copy of the data, runs the validator and undoes the edit
  python3 - <<'E'
import re
p='scripts/validate-data.test.mjs'
t=open(p).read()
old="const ok = (name, fn) => {\n  fn();\n  n++;"
assert t.count(old)==1, 'the ok() helper of validate-data.test.mjs changed'
new="const SH = process.env.SHARD.split('/').map(Number); let idx = 0;\nconst ok = (name, fn) => {\n  if (idx++ % SH[1] !== SH[0]) return;\n  fn();\n  n++;"
open('scripts/validate-data.shard.mjs','w').write(t.replace(old,new)+"\nconsole.log(`steps seen: ${idx}`);\n")
E
  others=$(ls scripts/*.test.mjs | grep -v 'validate-data.test.mjs')
  ( npm run typecheck; echo "exit $?" ) > "$RUN/out/typecheck.txt" 2>&1 &
  ( node --test $others; echo "exit $?" ) > "$RUN/out/node.txt" 2>&1 &
  for i in 0 1 2 3; do ( SHARD=$i/4 node scripts/validate-data.shard.mjs; echo "exit $?" ) > "$RUN/out/vd$i.txt" 2>&1 & done
  ( npm run validate && npm run build && npm run check-size && node scripts/validate-pages.mjs dist; echo "exit $?" ) > "$RUN/out/build.txt" 2>&1 &
  wait
  echo "== typecheck: $(tail -1 $RUN/out/typecheck.txt)"
  echo "== node tests: $(grep -E '^# (tests|pass|fail|skipped)' $RUN/out/node.txt | tr '\n' ' ') $(tail -1 $RUN/out/node.txt)"
  grep -E '^\s*not ok' "$RUN/out/node.txt" | head -20
  for i in 0 1 2 3; do echo "== validate-data part $i: $(grep -E 'checks passed|steps seen' $RUN/out/vd$i.txt | tr '\n' ' ') $(tail -1 $RUN/out/vd$i.txt)"; [ "$(tail -1 $RUN/out/vd$i.txt)" = "exit 0" ] || tail -25 "$RUN/out/vd$i.txt"; done
  echo "== validate/build/size/pages: $(tail -1 $RUN/out/build.txt)"; [ "$(tail -1 $RUN/out/build.txt)" = "exit 0" ] || tail -30 "$RUN/out/build.txt"
else
  for w in 0 1 2 3; do snap "$RUN/w$w" & done; wait
  cd "$SRC/pipeline/tests"
  if [ $# -gt 0 ]; then ls $@ > "$RUN/list"; else ls test_*.py > "$RUN/list"; fi
  # the longest first, from the durations of the last runs
  python3 - "$RUN/list" "$S/tools/durations.json" <<'E'
import json,sys,os
l=[x.strip() for x in open(sys.argv[1]) if x.strip()]
d=json.load(open(sys.argv[2])) if os.path.exists(sys.argv[2]) else {}
l.sort(key=lambda m:-d.get(m, os.path.getsize(''+os.environ.get("REPO","/home/user/commodity-flows-atlas")+'/pipeline/tests/'+m)/2000))
open(sys.argv[1],'w').write('\n'.join(l)+'\n')
E
  worker() {
    cd "$RUN/w$1"
    while :; do
      m=$( ( flock 9; head -1 "$RUN/list"; sed -i 1d "$RUN/list" ) 9>"$RUN/lock" )
      [ -n "$m" ] || break
      a=$(date +%s.%N)
      "$R/.venv/bin/python" -m unittest discover -s pipeline/tests -p "$m" > "$RUN/out/$m.txt" 2>&1; c=$?
      b=$(date +%s.%N)
      echo "$m $c $(echo "$b $a" | awk '{printf "%.1f",$1-$2}') $(grep -E '^Ran ' "$RUN/out/$m.txt" | awk '{print $2}') $(tail -1 "$RUN/out/$m.txt")" >> "$RUN/results"
    done
  }
  for w in 0 1 2 3; do worker $w & done; wait
  python3 - "$RUN/results" "$S/tools/durations.json" <<'E'
import json,sys,os
d=json.load(open(sys.argv[2])) if os.path.exists(sys.argv[2]) else {}
bad=[];n=0;k=0
for l in open(sys.argv[1]):
    m,c,s,t,*r=l.split()
    d[m]=float(s); n+=int(t) if t.isdigit() else 0; k+=1
    if c!='0': bad.append(l.strip())
json.dump(d,open(sys.argv[2],'w'),indent=1)
print(f'{k} modules, {n} tests, {len(bad)} modules failed')
for b in bad: print('FAILED',b)
E
fi
echo "took $(( $(date +%s) - T0 )) s"
