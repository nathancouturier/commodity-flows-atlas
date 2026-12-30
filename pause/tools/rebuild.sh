#!/bin/bash
# rebuild.sh CLONE   the builders that read the sites, in the order of the documents; prints what each one changed
S=/tmp/claude-0/s/448338169709/scratchpad; cd $S/clones/$1 || exit 1; L=$S/runs/rebuild-$1; mkdir -p $L
P=".venv/bin/python -I"
step() { n=$1; shift; s=$(date +%s); "$@" > $L/$n.log 2>&1; rc=$?; echo "$n rc=$rc $(( $(date +%s)-s ))s changed since the start: $(git status --short | wc -l) files"; }
step extract_wpi $P pipeline/infrastructure/extract_wpi.py
step wpi_limits $P pipeline/infrastructure/wpi_limits.py
step port_index $P pipeline/freight/build_port_index.py
step freight $P pipeline/freight/build_freight.py
step commodities $P pipeline/commodities/build_commodities.py
step coverage $P pipeline/commodities/build_coverage.py
step profiles $P pipeline/commodities/build_profiles.py
step notice $P pipeline/common/notice_lists.py
step sources $P pipeline/common/sources_table.py
git status --short | head -40
