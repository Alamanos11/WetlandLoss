#!/bin/bash
# Builds the scenario geometries g03-g24 of a site (same numbering at every site; see catalogue.py) and checks CN.
# usage: build_geoms.sh <station> [first last]   e.g. build_geoms.sh 02GA040 3 24
S=$1; A=${2:-3}; Z=${3:-24}; ROOT="${WETLAND_ROOT:-$(cd "$(dirname "$0")/.." && pwd)}"; SC="$(cd "$(dirname "$0")" && pwd)"
D=$(cygpath -w "$ROOT/models/$S"); U="$ROOT/models/$S/ras"
N=$(python -I -c "import json,sys;print(json.load(open(sys.argv[1]))['name'])" "$U/../site.json")
B='Terrain\LiDAR2016-18_2m_burn.hdf'; LC0='Land Classification'
declare -A T L I
for k in 1 2 3 4; do x=$((k*25)); g=$(printf %02d $((k+2))); T[$g]=$B; L[$g]=LC_rand$x
  g=$(printf %02d $((k+6))); T[$g]="Terrain\Burn_wfill$x.hdf"; L[$g]=$LC0
  g=$(printf %02d $((k+10))); T[$g]="Terrain\Burn_wfill$x.hdf"; L[$g]=LC_rand$x; done
T[15]=$B; L[15]=LC_rand100; I[15]=$LC0; T[16]=$B; L[16]=$LC0; I[16]=LC_rand100
T[17]=$B; L[17]=LC_rip; T[18]=$B; L[18]=LC_norip; T[19]=$B; L[19]=LC_upper; T[20]=$B; L[20]=LC_lower
T[21]=$B; L[21]=LC_base_crop010; T[22]=$B; L[22]=LC_base_crop015; T[23]=$B; L[23]=LC_rand100_crop010; T[24]=$B; L[24]=LC_rand100_crop015
cd $U
for n in $(seq $A $Z); do g=$(printf %02d $n)
  python -I $SC/geomtext.py "$U" $N $g "$N burned ${L[$g]} inf=${I[$g]:-${L[$g]}} ${T[$g]}"
  echo "== g$g terrain=${T[$g]} lc=${L[$g]} inf=${I[$g]:-${L[$g]}} $(date +%H:%M)"
  bash $SC/ras_geom.sh "$D" $N 30 "${T[$g]}" $g "${L[$g]}" "${I[$g]:-${L[$g]}}" 2>&1 | grep -v -E "LAYER|PROGRESS" | tail -4
done
"${H5PY_PYTHON:-python}" $SC/cncheck.py $N.g02.hdf $(for n in $(seq $A $Z); do printf "$N.g%02d.hdf " $n; done)
