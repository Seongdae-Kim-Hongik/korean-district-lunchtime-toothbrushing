# Lunchtime toothbrushing across Korean districts (2014–2024)

Archived version: https://doi.org/10.5281/zenodo.24573826

Analysis code for a study of lunchtime toothbrushing across Korean districts.
The code builds a district-year panel of the age–sex standardised prevalence of toothbrushing after lunch
(Korea Community Health Survey, 229 districts, 2014–2024), fits a spatio-temporal Fay–Herriot model with a BYM2
spatial term in R-INLA, and produces every number and figure reported in the paper.

No data are included. Source data are public aggregate statistics (Korea Community Health Survey table
DT_H_OR_BRUSH and the Korean Statistical Information Service, https://kosis.kr); the processed district-year
panel is available from the author on reasonable request.

## Inputs (set as environment variables)
| Variable | Content |
|---|---|
| `ST_GPT_DB` | SQLite file of the harmonised district-year research dataset (tables `region_year`, `disease_panel`), opened read-only |
| `ST_BRUSH_RAW` | Original KOSIS table `DT_H_OR_BRUSH` (CSV, two header rows) used to restore Sejong and correct Jeju |
| `ST_SHP` | District boundary shapefile with a `region` column (default `00_shp/final.shp`) |
| `02_panel/MASTER_시군구_연도_wide.parquet` | District-year master panel read by the panel builder (file name kept as distributed) |

## Order
```bash
python3 04_analysis/BRSH/gate/code/06_village_corrections.py      # village sports facility corrections
python3 01_scripts/99BR_brsh_fh_prep_68.py                         # outcome, standard errors, Sejong and Jeju corrections
python3 04_analysis/BRSH/build_pool_brsh_68.py                     # covariate pool
python3 04_analysis/BRSH/make_sets_brsh_68.py                      # prespecified covariate sets
ST_VER=std3 python3 01_scripts/80_build_disease_panel_v.py BRSH    # standardised panel and VIF screening
ST_GRAPH=04_analysis/BRSH/graph_593.graph ST_THREADS=1 bash 04_analysis/BRSH/run_fh_chain_68.sh   # Fay–Herriot models
python3 04_analysis/BRSH/90_brsh_numbers_68.py                     # numbers_brsh.json
python3 04_analysis/BRSH/figs68.py                                 # Fig. 1–3
```
Models were fitted with R 4.6.0 and R-INLA 25.10.19 (integrated nested Laplace approximation, https://www.r-inla.org), one thread.
Requirements: Python 3.9+ (pandas, numpy, geopandas, matplotlib, pillow, pyarrow), R 4.x with INLA, sf, spdep,
jsonlite, arrow and dplyr. INLA runs with one thread for reproducible WAIC.

## Korean identifiers
Some strings in the code are Korean because they are data identifiers: district and province names
(e.g. 세종시세종시, 제주도제주시), column labels of the original KOSIS table (응답자수, 조율, 표준화율, 소계, 시군구),
source column names of the master panel (e.g. `eloc__DT_1YL20701__남녀성비…`, `vil__계`), keywords read from
configuration text in `_st_config.py`, and the name of the master panel file. They are listed in
`hangul_identifiers.txt`.

## License
MIT. Author: Seongdae Kim, Hongik University (ORCID 0000-0002-1525-0091).
