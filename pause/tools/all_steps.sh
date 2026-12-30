#!/bin/bash
# Every builder that a change of the warnings touches, in order, on a copy of the repository. Usage: all_steps.sh <root> <log folder>
R=$1; L=$2; PY=/home/user/commodity-flows-atlas/.venv/bin/python; mkdir -p "$L"; cd "$R" || exit 1
echo ${GROUP_NICE:-0} > /proc/$$/autogroup 2>/dev/null || true
step() { local n=$1; shift; local t=$SECONDS; if "$@" > "$L/$n.log" 2>&1; then echo "$n ok $((SECONDS-t)) s | $(tail -1 "$L/$n.log" | cut -c1-170)"; else echo "$n FAILED $((SECONDS-t)) s"; tail -12 "$L/$n.log" | cut -c1-300; exit 1; fi; }
step 01_lanes $PY -I pipeline/freight/build_lanes.py
step 02_port_index $PY -I pipeline/freight/build_port_index.py
step 03_freight $PY -I pipeline/freight/build_freight.py
step 04_alerts $PY -I pipeline/freight/build_alerts.py --strict
step 05_commodities $PY -I pipeline/commodities/build_commodities.py
step 06_coverage $PY -I pipeline/commodities/build_coverage.py
step 07_profiles $PY -I pipeline/commodities/build_profiles.py
step 08_sources $PY -I pipeline/common/sources_table.py
step 09_notice $PY -I pipeline/common/notice_lists.py
step 10_record $PY pipeline/tests/test_fncf.py --record-pairs
step 11_ports $PY -I pipeline/infrastructure/lane_ports.py --report
echo "all steps done in $SECONDS s"
