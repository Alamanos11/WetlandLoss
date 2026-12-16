# Wetland loss and design floods in five Grand River basins (Ontario, Canada)

Supplementary material: model settings, wetland-loss scenarios, results and figures of a two-dimensional rain-on-grid study (HEC-RAS 7.0.2) of how wetland loss changes 24 h design floods in five gauged basins of the Grand River watershed.

Input datasets are public and are not redistributed. HEC-RAS model and result files are not included because of size; the model settings are summarised in `model/` and the quantities used from the results are provided in `results/`.

## Sites

| Station | Site | Model area (km²) | Wetland (ha, % of model) | 2D cells (about 30 m) | Simulation (h) | LiDAR survey |
|---|---|---|---|---|---|---|
| 02GA024 | Laurel Creek at Waterloo | 63.3 | 611 (9.6 %) | 67,398 | 48 | OMAFRA 2016–18 |
| 02GA040 | Speed River near Armstrong Mills | 186.2 | 4,217 (22.6 %) | 201,732 | 48 | OMAFRA 2016–18, gaps from DEDSFM 2025 |
| 02GA041 | Grand River near Dundalk | 73.1 | 1,754 (24.0 %) | 78,586 | 48 | DEDSFM 2025 |
| 02GB006 | Horner Creek near Princeton | 176.9 | 2,536 (14.3 %) | 190,543 | 48 | OMAFRA 2016–18 |
| 02GB010 | McKenzie Creek near Caledonia | 179.5 | 2,559 (14.3 %) | 191,635 | 96 | OMAFRA 2016–18 |

## Contents

| Folder | Contents | Size |
|---|---|---|
| `model/` | Per site (`<station>_<site>/`): model settings (`model_settings.csv`), land-cover layers used and what each changes, with converted wetland area and mean Manning's n and curve number (`land_cover_layers.csv`), and the 24 h design hyetographs (`hyetographs/`). Shared: Manning's n and curve numbers by land-cover class (`landcover_parameters_OLC.csv`) and the IDF_CC rainfall tables (`design_storms_IDF_CC/`) | 0.1 MB |
| `gis/` | `grand_river_wetland_sites.gpkg` (EPSG:26917): model domains, gauged basins, outlet boundary lines, and the 1,274 wetland patches with the scenarios that remove each one | 3 MB |
| `results/` | `run_summary.csv` (runs, completion, volume accounting and checks per site); `hydrographs/` (outlet hydrograph of every run, 15 min); `compute_logs/` (HEC-RAS compute messages of every run); `sites/` (per-site scenario results); `synthesis/` and `robustness/` (cross-site tables); `gauge_flood_frequency.csv`; `flood_maps/` (T100 maximum depth, baseline, all wetland lost and change, 10 m GeoTIFF, cm) | 12 MB |
| `figures/` | Cross-site figures (`synthesis/`) and per-site figures (`sites/`) | 9 MB |

## Runs and scenarios

The 295 runs comprise 259 main runs, 34 robustness runs and 2 simulation-length tests (`results/run_summary.csv`). Each run is identified by its HEC-RAS plan number, which the scenario tables (`results/sites/*/scen_results_<storm>.csv`) and robustness tables (`results/robustness/`) link to its storm and scenario; the hydrograph columns are named `<plan>_<short id>`. The baseline plans not listed there are p01 (100-year storm, terrain without stream burning), p04 (2-year baseline at Horner and McKenzie Creeks) and p05 (100-year storm under SSP2-4.5).

Storms: IDF_CC 24 h alternating-block design storms, 15 min blocks, for return periods of 2, 25 and 100 years (`T2`, `T25`, `T100`) and the 100-year storm under SSP2-4.5 for 2041–2070 (`T100_SSP245`).

Wetland is Ontario Land Cover 2020 classes 31–38 inside the model domain, as 8-connected patches. Loss steps of 25, 50, 75 and 100 % convert patches in a fixed random order (seed 1), so each step contains the previous one. `wetland_loss_pct` is the nominal step and `wetland_loss_in_model_pct` the share of the in-model wetland area actually converted.

| Scenario | Change to the converted wetland patches |
|---|---|
| `base` | None (baseline) |
| `unburned` | None; baseline on terrain without stream burning |
| `LC` | Land cover set to cropland (OLC 53): Manning's n and curve number |
| `n_only`, `CN_only` | Manning's n only; curve number only |
| `storage` | Depression storage removed (terrain raised to its depression-filled level); land cover unchanged |
| `combined` | `LC` and `storage` together |
| `riparian`, `non_riparian` | `LC` for patches within 30 m of a watercourse; for all other patches |
| `upper_half`, `lower_half` | `LC` for the half of the wetland area farther from; nearer to the outlet |
| `base_n010`, `base_n015`, `LC_n010`, `LC_n015` | Baseline and `LC` with cropland n 0.10 and 0.15 (standard 0.06) |
| `wetn008_base`, `wetn016_base` | Baseline with swamp n 0.08 and 0.16 (OLC 31–35) |
| `LC_seed2` | `LC` with a second random order |
| `LC_urban` | Converted to the urban land-cover mix of the Laurel model instead of cropland |
| `slope0.001_*`, `slope0.02_*` | Outlet normal-depth slope 0.001 and 0.02 (standard 0.005) |
| `SWE_*` | Full-momentum equations (SWE-ELM) instead of diffusion wave |
| `AMC3_*` | Curve numbers for wet antecedent conditions (CN III) |
| `mesh15_*` | 15 m mesh (standard 30 m) |
| `window_test_48h`, `window_test_144h` | McKenzie T100 baseline simulated for 48 h and 144 h (standard 96 h) |

Metrics in `results/sites/*/scen_results_<storm>.csv`: outlet peak (`peak_m3s`) and its timing (`t_peak_h`), outflow volume over the model area (`runoff_mm`), area with maximum depth above 0.1 and 0.3 m on the 2 m terrain (`flooded_km2_d01`, `flooded_km2_d03`) and, at Laurel Creek, the peak of the delayed upper-basin flood wave between 17.5 and 26 h (`wave2_m3s`). Columns `d_*_pct` give the change from the baseline of the same storm and parameters, in percent.

## Input data (publicly available)

- Ontario Digital Terrain Model (lidar-derived): OMAFRA Lidar Lake Erie 2016–18 and DEDSFM Upper Thames–Grand River 2025 (Land Information Ontario)
- Ontario Land Cover, Version 1.0, 2020 baseline (Land Information Ontario)
- Ontario Hydro Network, watercourses (Land Information Ontario)
- Soils layer with drainage class (Grand River Conservation Authority)
- National hydrometric basin polygons and HYDAT annual maxima (Water Survey of Canada)
- IDF_CC tool, version 9.5 (Western University); the exported tables are included in `model/design_storms_IDF_CC/`

## Licence

All files: CC BY 4.0 ([`LICENSE.md`](LICENSE.md)). Input datasets remain under their providers' licences (Open Government Licence – Ontario, Open Government Licence – Canada, GRCA and IDF_CC terms).
