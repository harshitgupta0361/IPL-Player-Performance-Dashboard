# IPL Player Performance Dashboard

An end-to-end Indian Premier League (IPL) cricket analytics project covering **17 seasons (2008–2024)**, **1,095 matches**, and **260,920 ball-by-ball deliveries**. The project combines a reproducible Python data cleaning and statistical aggregation pipeline, an exploratory Jupyter notebook, an Oracle SQL relational schema and analytical query layer, a Power BI star schema specification with DAX measures, and an automated `pytest` suite.

---

## Table of Contents

1. [Project Objectives](#project-objectives)
2. [Dataset Source & Scope](#dataset-source--scope)
3. [Technologies Used](#technologies-used)
4. [Project Structure](#project-structure)
5. [Data Cleaning Workflow](#data-cleaning-workflow)
6. [Python Statistical Analysis & Verification](#python-statistical-analysis--verification)
7. [Oracle SQL Implementation](#oracle-sql-implementation)
8. [Power BI Data Model & Dashboard](#power-bi-data-model--dashboard)
9. [Setup & Execution Instructions](#setup--execution-instructions)
10. [Known Limitations & Future Improvements](#known-limitations--future-improvements)

---

## Project Objectives

- Validate and standardize raw IPL match and ball-by-ball delivery CSVs while preserving structural nulls and Super Over records.
- Compute accurate career batting and bowling statistics using official cricket scoring rules (Super Over exclusion, wide/no-ball handling, bowler-credited wicket kinds, and `retired hurt` exclusions).
- Provide an Oracle Database 12c+ relational schema, SQL*Loader mappings, reusable views, and analytical queries for season-wise and career leaderboards.
- Define a Power BI star schema (`Power Query M` + `DAX` measure library) for interactive overview, player deep-dive, and head-to-head comparison dashboards.

---

## Dataset Source & Scope

- **Raw Files**: `data/raw/matches.csv` (`1,095` rows, `20` columns) and `data/raw/deliveries.csv` (`260,920` rows, `17` columns).
- **Date Range**: `2008-04-18` to `2024-05-26` (`17` seasons: `2008`–`2024`).
- **Match Coverage**: `1,095` matches (`14` Super Over ties, `5` no-result matches, `21` D/L method matches).
- **Delivery Coverage**: `260,759` regular-innings deliveries (`inning` 1–2) and `161` Super Over deliveries (`inning` 3–6).
- **Players & Teams**: `15` standardized franchises, `677` batters, `529` bowlers, and `740` distinct players across all match/delivery roles.

---

## Technologies Used

- **Python** (`requirements.txt`): `pandas`, `numpy`, `matplotlib`, `seaborn`, `plotly`, `jupyter`, `ipykernel`, `openpyxl`, `pytest`
- **Database**: Oracle SQL (`Oracle Database 12c / 19c / 21c / 23ai`), SQL\*Loader, SQL\*Plus / SQLcl
- **BI & Modeling**: Power BI Desktop, Power Query M, DAX

---

## Project Structure

```text
IPL_Player_Performance_Dashboard/
├── data/
│   ├── raw/
│   │   ├── deliveries.csv                  # Raw ball-by-ball dataset (260,920 rows)
│   │   └── matches.csv                     # Raw match-level dataset (1,095 rows)
│   └── clean/
│       ├── batting_stats.csv               # Career batting summary (677 players)
│       ├── bowling_stats.csv               # Career bowling summary (529 players)
│       ├── deliveries_clean.csv            # Standardized ball-by-ball data (260,920 rows)
│       └── matches_clean.csv               # Standardized match data (1,095 rows)
├── docs/                                   # Reserved documentation directory
├── notebooks/
│   └── ipl_analysis.ipynb                  # Exploratory & visual analysis (2008–2024)
├── powerbi/
│   ├── README.md                           # Power BI star schema & 3-page layout spec
│   ├── dax_measures.dax                    # Complete DAX measure library (39 measures)
│   └── power_query_m.pq                    # Power Query M queries (6 star-schema tables)
├── reports/
│   ├── data_quality_report.md              # Raw-to-clean validation & missingness report
│   └── player_statistics_verification.md   # Independent stats audit & cross-layer notes
├── sql/
│   ├── README.md                           # Oracle SQL execution guide
│   ├── 01_schema_ddl.sql                   # Tables, PKs, FK, check constraints, indexes
│   ├── 02_load_data.sql                    # SQL*Loader / SQLcl load & verification queries
│   ├── 03_views.sql                        # Analytical views (regular deliveries, seasons, teams)
│   ├── 04_analytical_queries.sql           # Top-10, Orange/Purple Cap, comparisons, team stats
│   └── loader/
│       ├── ipl_batting_stats.ctl
│       ├── ipl_bowling_stats.ctl
│       ├── ipl_deliveries.ctl
│       └── ipl_matches.ctl
├── src/
│   ├── analysis.py                         # Career batting & bowling stats generator
│   └── clean_data.py                       # Raw data validation, cleaning & report generator
├── tests/
│   ├── conftest.py                         # Shared pytest fixtures & path configuration
│   ├── test_analysis.py                    # Unit tests for cricket scoring & business rules
│   ├── test_clean_data.py                  # Unit tests for cleaning, mapping & validation
│   └── test_cleaned_datasets.py            # Integration tests for data/clean/*.csv
├── README.md
└── requirements.txt
```

---

## Data Cleaning Workflow

Implemented in `src/clean_data.py` and documented in `reports/data_quality_report.md`:

1. **Validation (`validate_raw_data`)**: Checks exact duplicates, duplicate `id` / `(match_id, inning, over, ball)` keys, ISO date parsing, orphaned `match_id`s, team validity, run sum consistency (`batsman_runs + extra_runs == total_runs`), over/ball bounds, wicket flag consistency, and Super Over counts (`0` duplicates and `0` orphans found).
2. **Whitespace Trimming (`strip_string_columns`)**: Strips leading/trailing whitespace on string columns without altering `NaN`s.
3. **Season Normalization**: Maps split-year season labels (`2007/08` → `2008`, `2009/10` → `2010`, `2020/21` → `2020`) to `int`.
4. **Standardizations**:
   - **Teams (`TEAM_NAME_MAP`)**: `Rising Pune Supergiants` → `Rising Pune Supergiant`, `Delhi Daredevils` → `Delhi Capitals`, `Kings XI Punjab` → `Punjab Kings`, `Royal Challengers Bangalore` → `Royal Challengers Bengaluru`.
   - **Cities (`CITY_NAME_MAP`)**: `Bangalore` → `Bengaluru` (`65` matches).
   - **Players (`PLAYER_NAME_MAP`)**: `NA Saini` → `Navdeep Saini` (`15` deliveries); distinct homonyms (e.g., `N Saini` vs `Navdeep Saini`) are preserved separately.
5. **Missing Value Preservation**: Structural nulls (`city` in 51 UAE matches, `winner`/`player_of_match` in 5 no-result matches, `method`, non-extra/non-wicket fields) are preserved without imputation.

---

## Python Statistical Analysis & Verification

Implemented in `src/analysis.py` and verified against `data/clean/deliveries_clean.csv` in `reports/player_statistics_verification.md`:

- **Regular Innings Only**: Excludes Super Over deliveries (`inning > 2`; `161` deliveries across `14` matches) via `filter_regular_innings`.
- **Batting (`compute_batting_stats`)**:
  - `innings`: Distinct `(match_id, inning)` appearances across `batter`, `non_striker`, and non-null `player_dismissed`.
  - `balls_faced`: Regular deliveries where `extras_type != 'wides'` (`noballs`, `byes`, `legbyes`, `penalty`, and normal balls are included).
  - `dismissals`: Regular-innings wickets excluding `retired hurt` (`15` events treated as not out); `run out`, `retired out`, `obstructing the field`, and bowler dismissals count as dismissals.
  - `not_outs`: `innings - dismissals`.
  - `average` / `strike_rate`: Rounded to 2 decimal places (`numpy.round`), returning `NaN` when the denominator is `0`.
- **Bowling (`compute_bowling_stats`)**:
  - `legal_balls`: Regular deliveries where `extras_type` is not in `{'wides', 'noballs'}`.
  - `runs_conceded`: `batsman_runs` + all `extra_runs` on `wides` + `min(extra_runs, 1)` on `noballs` + `0` extra runs on `byes`, `legbyes`, and `penalty`.
  - `wickets`: Regular-innings wickets where `dismissal_kind` is in `{'caught', 'bowled', 'lbw', 'caught and bowled', 'stumped', 'hit wicket'}` (`run out`, `retired hurt`, `retired out`, and `obstructing the field` are excluded).
  - `economy` / `bowling_average` / `bowling_strike_rate`: Rounded to 2 decimal places (`numpy.round`), returning `NaN` when the denominator is `0`.
- **Notebook (`notebooks/ipl_analysis.ipynb`)**: Explores top 10 batters/bowlers, season-wise Orange/Purple Cap leaders (`2008`–`2024`), franchise win percentages, and career efficiency scatter plots.

---

## Oracle SQL Implementation

Located in `sql/` and `sql/loader/` (see `sql/README.md` for full details):

- **`sql/01_schema_ddl.sql`**: Creates `ipl_matches`, `ipl_deliveries` (with composite PK `(match_id, inning, over_no, ball)` and FK to `ipl_matches`), `ipl_batting_stats`, `ipl_bowling_stats`, check constraints, and analytical indexes. Maps CSV `id` → `match_id`, `date` → `match_date`, and `over` → `over_no` to avoid Oracle reserved words.
- **`sql/02_load_data.sql` & `sql/loader/*.ctl`**: SQL\*Loader control files pointing to `data/clean/*.csv` and post-load row-count/integrity verification queries (`1,095`, `260,920`, `677`, `529`).
- **`sql/03_views.sql`**: Defines `vw_regular_deliveries`, `vw_season_batting_summary`, `vw_season_bowling_summary`, and `vw_team_performance`.
- **`sql/04_analytical_queries.sql`**: Queries for Top 10 batsmen/bowlers (`RANK`/`DENSE_RANK`), season-wise Orange/Purple Cap leaders, all-rounder/peer comparisons, and franchise win rates / toss conversion / scoring rate trends.

> **Verification Status**: Oracle SQL scripts have **not** been executed against a live Oracle Database instance in this repository; treat them as specification/implementation scripts pending database execution.

---

## Power BI Data Model & Dashboard

Defined in `powerbi/power_query_m.pq`, `powerbi/dax_measures.dax`, and `powerbi/README.md`. No `.pbix` binary is included in the repository because Power BI Desktop cannot be operated headlessly via CLI.

### Star Schema Data Model (`powerbi/power_query_m.pq`)
Queries must be created in dependency order using a `ProjectRootPath` text parameter:
1. `DimMatch` (`1,095` rows from `data/clean/matches_clean.csv`, `id` renamed to `match_id`)
2. `DimSeason` (`17` distinct seasons: `2008`–`2024`)
3. `DimTeam` (`15` standardized teams from `team1` ∪ `team2`)
4. `FactDeliveries` (`260,920` rows from `data/clean/deliveries_clean.csv` + calculated columns: `MatchInningKey`, `IsRegularInning`, `IsBallFaced`, `IsLegalBall`, `BowlerRunsConceded`, `IsBowlerWicket`, `IsDismissalCounted`, `IsFour`, `IsSix`, `OverNumber`)
5. `DimPlayer` (`740` distinct players across `batter`, `bowler`, `non_striker`, `player_dismissed`, `fielder`, `player_of_match`)
6. `DimPlayerCompare` (disconnected copy of `DimPlayer` with column `ComparePlayer` for Page 3 head-to-head deltas)

**Relationships**:
- **Active (`1:*`, Single)**: `DimSeason[season] -> DimMatch[season]`, `DimMatch[match_id] -> FactDeliveries[match_id]`, `DimTeam[Team] -> FactDeliveries[batting_team]`, `DimPlayer[Player] -> FactDeliveries[batter]`
- **Inactive (`1:*`, Single)**: `DimTeam[Team] -> FactDeliveries[bowling_team]`, `DimPlayer[Player] -> FactDeliveries[bowler]`, `DimPlayer[Player] -> FactDeliveries[player_dismissed]`, `DimPlayer[Player] -> FactDeliveries[non_striker]` (activated via `USERELATIONSHIP` paired with `CROSSFILTER(..., NONE)` on interfering active relationships)

**Hierarchies**:
- **Tournament Hierarchy** (`DimMatch`): `season` → `match_type` → `venue` → `match_id`
- **Innings Phase Hierarchy** (`FactDeliveries`): `inning` → `OverNumber` → `ball`

### DAX Measure Library (`powerbi/dax_measures.dax`, `_Measures` table)
- **Overview & Match KPIs**: `Total Matches`, `Total Deliveries (Regular)`, `Total League Runs`, `Total Dismissals (All Kinds)`, `League Legal Balls`, `League Run Rate`
- **Batting Measures**: `Batting Runs`, `Balls Faced`, `Batting Innings`, `Dismissals`, `Not Outs`, `Batting Average`, `Batting Strike Rate`, `Fours`, `Sixes`, `Boundary Runs %`, `Highest Score`, `Fifties`, `Hundreds`, `Batting Runs Rank`
- **Bowling Measures**: `Bowling Innings`, `Bowler Wickets`, `Legal Balls Bowled`, `Overs Bowled (Decimal)`, `Runs Conceded`, `Bowling Economy`, `Bowling Average`, `Bowling Strike Rate`, `Bowling Wickets Rank`
- **Team Performance Measures**: `Team Match Appearances`, `Team Completed Appearances`, `Team Unique Matches`, `Team Unique Completed Matches`, `Team Wins`, `Team Win %`
- **Player Comparison (Page 3)**: `Player 2 Batting Runs`, `Player 2 Batting Average`, `Player 2 Batting Strike Rate`, `Player 2 Bowler Wickets`, `Player 2 Bowling Economy`, `Runs Diff (P1 - P2)`, `Wickets Diff (P1 - P2)`

### Dashboard Pages (`powerbi/README.md`)
1. **Overview**: League KPI cards, Top 10 Run Scorers, Top 10 Wicket Takers, Season Scoring & Run Rate Trend (with Tournament Hierarchy drill-down), and Team Win % Leaderboard.
2. **Player Analysis**: Batting & Bowling KPI cards, Season-Wise Batting & Bowling Trajectories, Over-by-Over Performance (Innings Phase Hierarchy drill-down), and Detailed Season Breakdown Matrix.
3. **Player Comparison**: Head-to-head KPI delta cards (`DimPlayer` vs `DimPlayerCompare`), Multi-Player Comparison Matrix, Batting & Bowling Efficiency Scatter Plots, and Season-by-Season Head-to-Head Line Chart.

> **Verification Status**: Power BI Desktop `.pbix` assembly and DAX measure evaluation have **not** been executed in Power BI Desktop in this repository.

---

## Setup & Execution Instructions

Run all commands from the project root directory (`IPL_Player_Performance_Dashboard/`).

### 1. Python Environment Setup
```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS/Linux:
# source .venv/bin/activate

pip install -r requirements.txt
```

### 2. Run Data Cleaning & Statistical Aggregation
```bash
python src/clean_data.py
python src/analysis.py
```
- `src/clean_data.py` reads `data/raw/*.csv` and writes `data/clean/matches_clean.csv`, `data/clean/deliveries_clean.csv`, and `reports/data_quality_report.md`.
- `src/analysis.py` reads `data/clean/deliveries_clean.csv` and writes `data/clean/batting_stats.csv` and `data/clean/bowling_stats.csv`.

### 3. Run the Automated Test Suite
```bash
pytest -v
```
*(Note: `pytest` execution requires installing Python and the dependencies in `requirements.txt`; tests in `tests/` have not been executed in an environment without Python.)*

### 4. Launch the Jupyter Notebook
```bash
jupyter notebook notebooks/ipl_analysis.ipynb
```

### 5. Load & Query in Oracle Database
From SQL\*Plus or SQLcl:
```sql
@sql/01_schema_ddl.sql
```
Load `ipl_matches` before `ipl_deliveries` using SQL\*Loader:
```bash
sqlldr userid=<user>/<password>@<tns_alias> control=sql/loader/ipl_matches.ctl       log=sql/loader/ipl_matches.log
sqlldr userid=<user>/<password>@<tns_alias> control=sql/loader/ipl_deliveries.ctl    log=sql/loader/ipl_deliveries.log
sqlldr userid=<user>/<password>@<tns_alias> control=sql/loader/ipl_batting_stats.ctl log=sql/loader/ipl_batting_stats.log
sqlldr userid=<user>/<password>@<tns_alias> control=sql/loader/ipl_bowling_stats.ctl log=sql/loader/ipl_bowling_stats.log
```
Verify loads, create views, and run analytical queries:
```sql
@sql/02_load_data.sql
@sql/03_views.sql
@sql/04_analytical_queries.sql
```

### 6. Build the Power BI Dashboard
Follow the step-by-step instructions in [powerbi/README.md](powerbi/README.md):
1. Create a `ProjectRootPath` Text parameter in Power Query Editor pointing to your local `IPL_Player_Performance_Dashboard` folder.
2. Create the 6 queries from `powerbi/power_query_m.pq` in dependency order (`DimMatch`, `DimSeason`, `DimTeam`, `FactDeliveries`, `DimPlayer`, `DimPlayerCompare`).
3. Configure the 8 star-schema relationships and 2 drill-down hierarchies in Model View.
4. Create an empty `_Measures` table and add the measures from `powerbi/dax_measures.dax`.

---

## Known Limitations & Future Improvements

### Known Limitations
- **No `.pbix` Binary Committed**: Power BI artifacts are provided as `Power Query M`, `DAX`, and build specifications (`powerbi/README.md`) rather than a compiled `.pbix` file.
- **Unexecuted Oracle SQL & Power BI Layers**: Oracle SQL scripts and Power BI DAX measures have been reviewed statically and cross-checked against `deliveries_clean.csv`, but have not been executed in live Oracle Database or Power BI Desktop instances.
- **Boundary Approximation**: `deliveries_clean.csv` lacks an explicit `non_boundary` column, so `fours`, `sixes`, and `Boundary Runs %` treat all `batsman_runs = 4` or `6` deliveries as boundaries.
- **Venue Naming Variants**: Raw venue strings (e.g., `M Chinnaswamy Stadium` vs `M.Chinnaswamy Stadium` vs `M Chinnaswamy Stadium, Bengaluru`) are preserved as-is in `matches_clean.csv`.
- **SQL Query 1B Innings Scope**: Query 1B in `sql/04_analytical_queries.sql` computes `innings_batted_at_crease` by grouping on `d.batter` only, which omits non-striker-only appearances included in `batting_stats.csv` (`181` of `677` batters differ; see `reports/player_statistics_verification.md`).
- **Halfway Rounding Differences**: `src/analysis.py` uses `numpy.round` (round-half-to-even), whereas Oracle `ROUND(..., 2)` rounds halves away from zero (`22` exact `.xx5` ties in the career CSVs differ by `0.01`).
- **Penalty Row Legal-Ball Edge Case**: In `match_id = 729309` (`over = 4`), a separate `penalty` row (`extras_type = 'penalty'`) is counted as a legal ball / ball faced under the project's uniform `extras_type not in {'wides', 'noballs'}` rule.

### Possible Future Improvements
- Execute the `pytest` suite in a Python environment and add CI workflow automation.
- Run and benchmark the `sql/` scripts against an Oracle Database instance and store sample query outputs.
- Build and commit a `.pbix` file in `powerbi/` following `powerbi/README.md`, and remove hardcoded example local paths in `sql/README.md`, `powerbi/README.md`, and `powerbi/power_query_m.pq` comments.
- Normalize venue names into a canonical `DimVenue` mapping if venue-level aggregations are expanded.
