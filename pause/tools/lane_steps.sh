#!/bin/bash
# The builders that follow a change of the lanes, in the order of docs/UPDATING.md, on a copy of the repository. Usage: lane_steps.sh <root> <log folder>
R=$1; L=$2; PY=/home/user/commodity-flows-atlas/.venv/bin/python; mkdir -p "$L"; cd "$R" || exit 1
echo ${GROUP_NICE:-0} > /proc/$$/autogroup 2>/dev/null || true
step() { local n=$1; shift; local t=$SECONDS; if "$@" > "$L/$n.log" 2>&1; then echo "$n ok $((SECONDS-t)) s | $(tail -1 "$L/$n.log" | cut -c1-170)"; else echo "$n FAILED $((SECONDS-t)) s"; tail -12 "$L/$n.log" | cut -c1-300; exit 1; fi; }
step 01_sources $PY -I pipeline/common/sources_table.py
step 02_arrivals $PY -I pipeline/freight/build_port_arrivals.py
step 03_lanes $PY -I pipeline/freight/build_lanes.py
step 04_port_index $PY -I pipeline/freight/build_port_index.py
step 05_lane_ports $PY -I pipeline/infrastructure/lane_ports.py --report
step 06_freight $PY -I pipeline/freight/build_freight.py
step 07_alerts $PY -I pipeline/freight/build_alerts.py --strict
step 08_coverage $PY -I pipeline/commodities/build_coverage.py
step 09_profiles $PY -I pipeline/commodities/build_profiles.py
step 10_notice $PY -I pipeline/common/notice_lists.py
step 11_record $PY pipeline/tests/test_fncf.py --record-pairs
echo "all steps done in $SECONDS s"
