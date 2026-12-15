# IPL Dataset Data Quality Report

## 1. Dataset Overview (Raw vs. Clean)

| Dataset | Raw Rows | Clean Rows | Columns | Exact Duplicates Dropped | Orphan Rows Dropped |
| --- | ---: | ---: | ---: | ---: | ---: |
| `matches` | 1,095 | 1,095 | 20 | 0 | 0 |
| `deliveries` | 260,920 | 260,920 | 17 | 0 | 0 |

- **Date Range**: `2008-04-18` to `2024-05-26`
- **Unparsed / Invalid Dates**: 0
- **Normalized Seasons (17)**: 2008 (58), 2009 (57), 2010 (60), 2011 (73), 2012 (74), 2013 (76), 2014 (60), 2015 (59), 2016 (60), 2017 (59), 2018 (60), 2019 (60), 2020 (60), 2021 (60), 2022 (74), 2023 (74), 2024 (71)

## 2. Duplicate, Reference & Validity Checks

| Check | Result |
| --- | ---: |
| `matches.csv` exact duplicate rows | 0 |
| `matches.csv` duplicate `id` values | 0 |
| `deliveries.csv` exact duplicate rows | 0 |
| `deliveries.csv` duplicate `(match_id, inning, over, ball)` | 0 |
| Orphan `deliveries.match_id` not in `matches.id` | 0 |
| Matches in `matches.csv` with 0 deliveries | 0 |
| Deliveries where `batting_team`/`bowling_team` not in match teams | 0 |
| Deliveries where `batting_team == bowling_team` | 0 |
| Matches with invalid `toss_winner` | 0 |
| Matches with invalid `winner` (when non-null) | 0 |
| Deliveries with negative run values | 0 |
| Deliveries where `batsman_runs + extra_runs != total_runs` | 0 |
| Deliveries with `over` outside `[0, 19]` | 0 |
| Deliveries with `ball < 1` | 0 |
| Deliveries with `is_wicket` not in `{0, 1}` | 0 |
| Deliveries with `is_wicket` vs `player_dismissed`/`dismissal_kind` mismatch | 0 |
| Deliveries with `extra_runs > 0` and null `extras_type` | 0 |
| Deliveries where `batter == non_striker` | 0 |
| Deliveries where `batter == bowler` | 0 |
| Super Over deliveries (`inning > 2`, across 14 `super_over == 'Y'` matches) | 161 |

## 3. Missing Values (Preserved Without Imputation)

Missing values reflect genuine structural attributes (e.g., `no result` matches have null `winner`/`player_of_match`; non-wicket balls have null dismissal fields; UAE 2014/2020 matches at Dubai/Sharjah lack `city` in the source CSV). No missing values were invented or imputed.

### `matches_clean.csv`

| Column | Dtype | Missing Count | Missing % |
| --- | --- | ---: | ---: |
| `id` | `int64` | 0 | 0.00% |
| `season` | `int64` | 0 | 0.00% |
| `city` | `str` | 51 | 4.66% |
| `date` | `str` | 0 | 0.00% |
| `match_type` | `str` | 0 | 0.00% |
| `player_of_match` | `str` | 5 | 0.46% |
| `venue` | `str` | 0 | 0.00% |
| `team1` | `str` | 0 | 0.00% |
| `team2` | `str` | 0 | 0.00% |
| `toss_winner` | `str` | 0 | 0.00% |
| `toss_decision` | `str` | 0 | 0.00% |
| `winner` | `str` | 5 | 0.46% |
| `result` | `str` | 0 | 0.00% |
| `result_margin` | `float64` | 19 | 1.74% |
| `target_runs` | `float64` | 3 | 0.27% |
| `target_overs` | `float64` | 3 | 0.27% |
| `super_over` | `str` | 0 | 0.00% |
| `method` | `str` | 1,074 | 98.08% |
| `umpire1` | `str` | 0 | 0.00% |
| `umpire2` | `str` | 0 | 0.00% |

### `deliveries_clean.csv`

| Column | Dtype | Missing Count | Missing % |
| --- | --- | ---: | ---: |
| `match_id` | `int64` | 0 | 0.00% |
| `inning` | `int64` | 0 | 0.00% |
| `batting_team` | `str` | 0 | 0.00% |
| `bowling_team` | `str` | 0 | 0.00% |
| `over` | `int64` | 0 | 0.00% |
| `ball` | `int64` | 0 | 0.00% |
| `batter` | `str` | 0 | 0.00% |
| `bowler` | `str` | 0 | 0.00% |
| `non_striker` | `str` | 0 | 0.00% |
| `batsman_runs` | `int64` | 0 | 0.00% |
| `extra_runs` | `int64` | 0 | 0.00% |
| `total_runs` | `int64` | 0 | 0.00% |
| `extras_type` | `str` | 246,795 | 94.59% |
| `is_wicket` | `int64` | 0 | 0.00% |
| `player_dismissed` | `str` | 247,970 | 95.04% |
| `dismissal_kind` | `str` | 247,970 | 95.04% |
| `fielder` | `str` | 251,566 | 96.41% |

## 4. Standardizations Applied

- **Whitespace Trimming**: 0 cells in `matches`, 0 cells in `deliveries`.
- **Season Normalization** (`str` -> `int` year, verified against match `date`):
  - `2007/08` -> `2008`: 58 matches
  - `2009/10` -> `2010`: 60 matches
  - `2020/21` -> `2020`: 60 matches
- **Team Name Standardization** (cell replacements across `matches` / `deliveries`):
  - `Rising Pune Supergiants` -> `Rising Pune Supergiant`: 26 / 3,195
  - `Delhi Daredevils` -> `Delhi Capitals`: 308 / 37,511
  - `Kings XI Punjab` -> `Punjab Kings`: 363 / 45,129
  - `Royal Challengers Bangalore` -> `Royal Challengers Bengaluru`: 469 / 56,563
- **City Name Standardization** (non-null cells):
  - `Bangalore` -> `Bengaluru`: 65 matches
- **Player Name Standardization** (verified aliases only; distinct homonyms such as `N Saini` [2012 KXIP] vs `Navdeep Saini`, `K Yadav` vs `Kuldeep Yadav`, `R Bishnoi` vs `Ravi Bishnoi`, `C Green` vs `CJ Green`, `JM Sharma` vs `Joginder Sharma` are preserved separately):
  - `NA Saini` -> `Navdeep Saini`: 0 (`matches`) / 15 (`deliveries`)

## 5. Notes for Downstream Analysis

- **Super Overs**: `deliveries_clean.csv` preserves all 161 Super Over deliveries (`inning` 3–6 across 14 tied matches). Filter `inning <= 2` when computing official IPL season batting/bowling leaderboards.
- **No-Result & D/L Matches**: 5 `no result` matches have null `winner` and `player_of_match`; 19 matches (`14` ties + `5` no results) have null `result_margin`; 21 matches use `method == 'D/L'`.
- **Venue Naming Variants**: Raw `venue` labels include minor punctuation/city-suffix differences (e.g., `M Chinnaswamy Stadium` vs `M.Chinnaswamy Stadium` vs `M Chinnaswamy Stadium, Bengaluru`), which were left intact to preserve original venue strings.
