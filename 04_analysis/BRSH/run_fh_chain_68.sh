#!/bin/bash
# Runs the Fay-Herriot model chain in two parallel lanes (one INLA thread each).

L="$(cd "$(dirname "$0")" && pwd)"; SC="$L/../../01_scripts"; RS="${RSLOT:-env}"; cd "$SC"; T=BRSH; RC="$L/run_fh_rc.log"; LG="$L/logs_fh"; mkdir -p "$LG"
export ST_GRAPH="$L/graph_593.graph" ST_THREADS=1 ST_VER=std3 SK_RSLOTS=2
wl(){ while :; do l=$(sysctl -n vm.loadavg | awk '{print $2}'); awk -v l="$l" 'BEGIN{exit !(l<=12)}' && break; sleep 60; done; }
job(){ local nm="$1"; shift; wl; local s=$(date '+%F %T'); env "$@" Rscript 81fh_brsh_68.R $T > "$LG/$nm.log" 2>&1; local rc=$?; echo "$s $(date '+%T') rc=$rc $nm" >> "$RC"; return 0; }
bash -n "$0" || exit 1; Rscript -e "invisible(parse('$SC/81fh_brsh_68.R'))" || { echo "$(date '+%F %T') rc=1 precheck_parse" >> "$RC"; exit 1; }
echo "$(date '+%F %T') rc=0 precheck" >> "$RC"
job S7spec ST_FH_ONLY=S7 ST_MV_STOP=1
( job main ST_FH_ONLY=S0,S2,S3
  job sensA ST_FH_ONLY=S4,S5,S6,S8,S9,S10
  job sensA2 ST_FH_ONLY=S11,S12,S13
  job mv_101-150 ST_FH_ONLY=S7 ST_MV_RANGE=101-150 ) & P1=$!
( job mv_1-50 ST_FH_ONLY=S7 ST_MV_RANGE=1-50
  job mv_51-100 ST_FH_ONLY=S7 ST_MV_RANGE=51-100
  job sensB ST_FH_ONLY=S14,S16,S18,S19,S20
  job mv_151-200 ST_FH_ONLY=S7 ST_MV_RANGE=151-200 ) & P2=$!
wait "$P1" "$P2"
job final ST_FH_ONLY=S7,S17,S44
job posthoc ST_FH_ONLY=S50
job posthoc2 ST_FH_ONLY=S51
echo "$(date '+%F %T') ALLDONE" >> "$RC"
