#!/bin/bash
# Build a complete HEC-RAS 2D geometry HDF headless: mesh, associations, BC line, property tables.
# usage: ras_geom.sh <station dir> <Name> <cellsize> <terrain hdf rel. to ras> [geom no.] [land-cover folder] [infiltration folder, default = land-cover folder]
set -e
B='\'
D="$1"; NAME="$2"; CS="$3"; TER="$4"; GN="${5:-01}"; LC="${6:-Land Classification}"; INF="${7:-$LC}"
R="${HECRAS_DIR:-/c/Program Files (x86)/HEC/HEC-RAS/7.0.2}/RasProcess.exe"   # HECRAS_DIR: HEC-RAS 7.0.2 install folder
W="${D}${B}ras"
G="${W}${B}${NAME}.g${GN}.hdf"
U="$(cygpath -u "$D")/ras"
rm -f "$U/$NAME.g$GN.hdf"
"$R" CreateGeometry GeometryFilename="$G" Title="$NAME 2D ${CS}m" UnitSystem=SI | grep -v PROGRESS || true
"$R" GenerateMesh GeometryFilename="$G" PerimeterFilename="${D}${B}inputs${B}perimeter.shp" CellSize=$CS Name=$NAME | grep -v PROGRESS | tail -1
LCN=$(ls "$U/$LC" | grep -m1 "^LandCover.*\.hdf$"); INN=$(ls "$U/$INF" | grep -m1 "^InfiltrationSCS.*\.hdf$")
"$R" SetGeometryAssociation GeometryFilename="$G" TerrainFilename="${W}${B}${TER}" NValueFilename="${W}${B}${LC}${B}${LCN}" InfiltrationFilename="${W}${B}${INF}${B}${INN}" | grep -v PROGRESS
"${H5PY_PYTHON:-python}" "$(dirname "$0")/ras_bc_text.py" "$U" "$NAME" "$GN"
printf '<Command Type="CompleteGeometry">\n  <GeometryFilename>%s</GeometryFilename>\n</Command>\n' "$G" > "$U/cg.xml"
"$R" -CommandFile="${W}${B}cg.xml" 2>&1 | grep -v "PROGRESS\|^ *#\|major\|minor\|HDF5-DIAG"
