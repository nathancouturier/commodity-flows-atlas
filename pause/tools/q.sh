#!/bin/bash
# q.sh ISO3 n,n,n   the quotes of the numbered facts, short
S=/tmp/claude-0/s/448338169709/scratchpad
/home/user/commodity-flows-atlas/.venv/bin/python -I $S/tools/brief.py $1 --frozen --q $2 | grep -v "^PAGES" | cut -c1-${3:-520}
