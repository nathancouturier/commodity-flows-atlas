#!/bin/bash
# mkclones.sh COMMIT NAME...   fresh clones of the work tree at COMMIT, with the links that the checks need
S=/tmp/claude-0/s/448338169709/scratchpad; R=/home/user/commodity-flows-atlas; c=$1; shift
for n in "$@"; do
  d=$S/clones/$n
  if [ -d $d/.git ]; then git -C $d fetch -q origin && git -C $d checkout -q -f --detach $c && git -C $d clean -q -fd
  else git clone -q --no-checkout $R $d && git -C $d checkout -q --detach $c; fi
  grep -q '^.venv$' $d/.git/info/exclude || printf '.venv\nweb/node_modules\n' >> $d/.git/info/exclude
  [ -e $d/web/node_modules ] || ln -s $R/web/node_modules $d/web/node_modules
  [ -e $d/.venv ] || ln -s $R/.venv $d/.venv
  if [ -d $R/raw ]; then mkdir -p $d/raw; for x in $R/raw/*; do [ -e $d/raw/$(basename $x) ] || ln -s $x $d/raw/$(basename $x); done; fi
  # files dated a day back: git compares by size and whole second here (see the project's notes on this container)
  (cd $d && git ls-files -z | xargs -0 touch -d yesterday 2>/dev/null; git status --short | head -3)
done
