# Scripts

These scripts built, ran, audited and analysed the HEC-RAS 7.0.2 rain-on-grid models of the five Grand River basins, and drew the paper figures (`figures/`). The models were built and run without interactive editing: the scripts prepared the inputs and wrote the HEC-RAS project, geometry, plan and unsteady-flow files in their native formats, `RasProcess.exe` built the geometries and property tables, and `Ras.exe` computed the plans in batch. Every step has a counterpart in the HEC-RAS interface.

## Requirements

- Windows with HEC-RAS 7.0.2.
- A Python with GDAL/OGR, numpy and scipy (for example the Python that ships with QGIS) for raster and vector work; a Python with h5py, numpy and matplotlib for anything that reads or writes HEC-RAS HDF files, and for the plots; plain Python 3 for the rest.
- Bash with `cygpath` (Git Bash) for the two `.sh` files, and PowerShell for the two runners.

Environment variables (all optional):

| Variable | Meaning | Default |
|---|---|---|
| `WETLAND_ROOT` | Project root (layout below) | the folder above `scripts/` |
| `HECRAS_EXE` | `Ras.exe` used by `run_batch.ps1` | HEC-RAS 7.0.2 in `Program Files (x86)` |
| `HECRAS_DIR` | HEC-RAS folder used by `ras_geom.sh` (for `RasProcess.exe`) | as above |
| `H5PY_PYTHON` | Python with h5py, called by the runners and `ras_geom.sh` | `python` |

Layout expected under the project root:

```
models/landcover_parameters_OLC.csv     Manning's n and CN per land-cover class (written by tables.py)
models/<station>/site.json              site settings (below)
models/<station>/inputs/                perimeter, 2 m terrain, land cover, soil groups (prep.py, burn.py)
models/<station>/ras/                   HEC-RAS project
models/<station>/results/               plans.csv (catalogue.py) and the kept result HDFs
models/<station>/hyetographs/           24 h alternating-block design storms (tables.py)
hydro/<station>/ohn_watercourse.geojson Ontario Hydro Network watercourses
boundaries/sites.gpkg                   WSC drainage basins (layer basins_on)
landcover/raw/                          Ontario Land Cover 2020 geodatabase
soils/soil_lu.shp                       GRCA soil layer (hydrologic soil group from drainage class)
lidar/<station>/                        Ontario LiDAR DTM tiles (VRTs listed in site.json)
IDF/                                    IDF_CC v9.5 tables per station and scenario
hydat/<station>_annual_peaks.csv        WSC annual peak flows
synthesis/                              cross-site outputs
```

`site.json` holds the station, the HEC-RAS project and 2D-area name (`name`), `title`, the LiDAR VRTs (`lidar`), the wetland area inside the model (`wetland_ha`), the actual share removed at each loss step (`in_model_pct`), the share of wetland in each location class (`loc_pct`) and the window of the delayed wave (`wave2_h`, hours; `null` where there is none). The scenario scripts write the last three.

Input data sources and licences are listed in the repository README.

## Pipeline

Run in this order. `<station>` is the WSC station number (02GA024 Laurel Creek, 02GA040 Speed River, 02GA041 Grand River near Dundalk, 02GB006 Horner Creek, 02GB010 McKenzie Creek); `<site dir>` is `models/<station>`.

### 1. Sites and model inputs

| Script | What it does |
|---|---|
| `sitescreen.py <station>...` | Screens candidate WSC basins: area, land-cover shares, soil coverage and hydrologic soil groups, LiDAR coverage |
| `ffa.py <station>` | Flood frequency of the gauge annual peaks (GEV, log-Pearson III): the gauge T2/T25/T100 of the plausibility check |
| `prep.py <station>` | Model perimeter (basin buffered by 100 m), 2 m terrain, land-cover and soil-group rasters |
| `perim_smooth.py <station>` | Smooths a jagged perimeter on which mesh generation stalls (used at Dundalk and Horner Creek) |
| `burn.py <station>` | Stream conditioning of the 2 m terrain along the OHN watercourses (`terrain_2m_burn.tif`, `burn_depth.tif`) |
| `tables.py [station ...]` | Manning's n and CN (hydrologic soil groups A to D) per land-cover class, and the design hyetographs from the IDF tables |
| `lc1.py <station> <Name>`, `lc2.py <folder> [suffix]` | HEC-RAS land-cover and SCS infiltration layers: `lc1` writes the rasters and `tables.json`, `lc2` the HDFs. Give every scenario its own suffix |
| `wetstats.py <station>` | Wetland patches, area and classes inside the model perimeter |

### 2. HEC-RAS models

| Script | What it does |
|---|---|
| `newsite.py <station>` | Project shell of a new site (`.prj`, `.rasmap`, projection, baseline plans), copied from the first model (02GA024) |
| `buildras.py <station>` | Text geometry (perimeter, 2D area, outlet boundary at the lowest perimeter point) and one unsteady-flow file per storm |
| `ras_geom.sh <site dir> <Name> <cell> <terrain> [gNN] [land-cover folder] [infiltration folder]` | Complete geometry HDF with `RasProcess.exe`: mesh, terrain, land-cover and infiltration associations, boundary line, property tables |
| `ras_bc_text.py` | Called by `ras_geom.sh`: writes the outlet boundary line into the geometry HDF and syncs the text geometry |
| `geomtext.py`, `build_geoms.sh <station> [first last]` | Scenario geometries g03 to g24 of a site, then a check of their curve numbers (`cncheck.py`) |
| `catalogue.py <site dir>` | Plan catalogue `results/plans.csv`: the same plan numbers at every site |
| `make_plans.py <site dir>` | Creates the plan files in the catalogue that do not exist yet |
| `fixprj.py <ras dir> <Name> [plan]` | Rewrites the project file list from the files present |

### 3. Wetland-loss scenarios

| Script | What it does |
|---|---|
| `scen_lc.py <station>` | Random cumulative removal of wetland patches (seed 1): 25, 50, 75 and 100% of the wetland area converted to cropland |
| `scen_terr.py <station>` | Storage component: depressions inside the removed patches filled (Wang and Liu fill of the conditioned terrain) |
| `scen_loc.py <outlet x> <outlet y> [station]` | Location scenarios: riparian (any part within 30 m of a watercourse) and isolated patches; upper and lower half by distance of the patch centroid to the outlet |
| `scen_ncrop.py`, `sens_ncrop.py <site dir>` | Cropland roughness 0.10 and 0.15: layers and the resulting effect |
| `scen_param.py <ras dir> <src folder> <tag> wetn <n> \| amc3` | Swamp roughness (0.08, 0.16) and wet antecedent conditions (AMC III) |
| `scen_lc_seed.py <station> <seed>` | Second random removal order |
| `scen_urban.py <station>` | Wetland converted to the urban mix of Laurel Creek instead of cropland |
| `robust_setup.py <site dir>` | Outlet slope (0.001, 0.02) and full-momentum plans |

### 4. Runs

| Script | What it does |
|---|---|
| `run_batch.ps1 -M <site dir> -plans p42-p53 -storms T25,T100` | Runs a batch of plans in one `Ras.exe` pass, files each result under `results/` as it is written, restores the project file and rebuilds the tables and plots |
| `run_queue.ps1 -M <site dir> -queue "p06-p17\|T100;p18-p29\|T25"` | Runs several batches one after another |

### 5. Results and audit

| Script | What it does |
|---|---|
| `cellcenters.py <site dir>`, `cellidx.py <site dir>` | Mesh-cell index of every 2 m pixel, used to map depths on the 2 m terrain |
| `scen_analyze.py <site dir> <storm>`, `scen_plot.py` | Loss-response table per storm: peak, timing, delayed wave, outlet volume and flooded area, as % change against the baseline of the same storm |
| `attrib_plot.py <site dir>` | Roughness-versus-CN and location experiments (`attribution_location.csv`) |
| `audit_results.py <site dir>`, `audit_physics.py <site dir>` | Independent audit of every kept result HDF: plan, geometry and flow identity, completion, mass balance, storm totals, the cells each scenario changed; recomputed SCS rainfall excess and recomputed peaks |
| `synthesis.py` | Cross-site synthesis from the audited per-site tables |
| `robust_all.py`, `robust_compare.py`, `order_compare.py` | Robustness tests, read from the raw result HDFs |

### 6. Repository exports

| Script | What it does |
|---|---|
| `export_results.py <out dir>` | Outlet hydrographs, compute messages and the run inventory from every kept result HDF |
| `export_gis.py <out.gpkg>` | GeoPackage of model domains, basins, outlet boundary lines and wetland patches with their scenario membership |
| `export_maps.py wse <work>`, then `export_maps.py maps <work> <repo>` | T100 maximum-depth maps (baseline, all wetland lost, change) |
| `export_summaries.py <repo> <run_inventory.csv>` | Model settings, land-cover layer summaries and the run summary |

## Known issue

The hyetograph builder in `tables.py` leaves the first 15 min block of each storm empty and drops one of the smallest blocks of its tail, so every applied storm is 0.16% (about 0.2 mm) below its IDF depth. The shortfall is the same in the baseline and every scenario of a storm and cancels in all relative changes (Supplementary Material, Section S2.2). The code is kept as it was run; the comment in `tables.py` gives the fix for new work.

## Not included

Data download helpers, inspection and one-off QA scripts, and housekeeping scripts are not needed to reproduce the results and are left out.
