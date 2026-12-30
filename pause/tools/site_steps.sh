#!/bin/bash
# The builders that follow a change of the infrastructure files, on a copy of the repository. Usage: site_steps.sh <root> <log folder>
R=$1; L=$2; PY=/home/user/commodity-flows-atlas/.venv/bin/python; mkdir -p "$L"; cd "$R" || exit 1
step() { local n=$1; shift; local t=$SECONDS; if "$@" > "$L/$n.log" 2>&1; then echo "$n ok $((SECONDS-t)) s | $(tail -1 "$L/$n.log" | cut -c1-170)"; else echo "$n FAILED $((SECONDS-t)) s"; tail -6 "$L/$n.log" | cut -c1-300; exit 1; fi; }
step 01_lane_ports_report $PY -I pipeline/infrastructure/lane_ports.py --report
step 02_port_limits $PY -I pipeline/infrastructure/port_limits.py
step 03_extract_wpi $PY -I pipeline/infrastructure/extract_wpi.py
step 04_wpi_limits $PY -I pipeline/infrastructure/wpi_limits.py
step 05_port_index $PY -I pipeline/freight/build_port_index.py
step 06_freight $PY -I pipeline/freight/build_freight.py
step 07_alerts $PY -I pipeline/freight/build_alerts.py --strict
step 08_coverage $PY -I pipeline/commodities/build_coverage.py
step 09_profiles $PY -I pipeline/commodities/build_profiles.py
step 10_notice $PY -I pipeline/common/notice_lists.py
echo "all steps done in $SECONDS s"; git status --short | head -20
