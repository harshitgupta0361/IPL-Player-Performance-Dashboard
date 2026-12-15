# IPL Player Statistics Verification Report

## 1. Scope & Verification Method

This report documents an independent validation of player batting and bowling statistics in the IPL Player Performance Dashboard project against the cleaned delivery-level dataset (`data/clean/deliveries_clean.csv`) and match metadata (`data/clean/matches_clean.csv`).

### Files Inspected
- Python analysis & cleaning scripts: `src/analysis.py`, `src/clean_data.py`
- Cleaned datasets & summary CSVs: `data/clean/deliveries_clean.csv`, `data/clean/matches_clean.csv`, `data/clean/batting_stats.csv`, `data/clean/bowling_stats.csv`
- Downstream SQL, Power BI, and Notebook definitions: `sql/03_views.sql`, `sql/04_analytical_queries.sql`, `powerbi/power_query_m.pq`, `powerbi/dax_measures.dax`, `powerbi/README.md`, `notebooks/ipl_analysis.ipynb`

### Execution Transparency
- **Python runtime note**: No Python interpreter was installed/accessible in the execution environment, so `src/analysis.py` was inspected by source review and was **not** executed directly.
- **Independent verification run**: All delivery-level aggregations, edge-case audits, and full-table comparisons (all `677` rows of `data/clean/batting_stats.csv` and all `529` rows of `data/clean/bowling_stats.csv`) were independently computed from `data/clean/deliveries_clean.csv` and `data/clean/matches_clean.csv` using standalone Node.js verification scripts implementing the project's documented scoring definitions.
- **Oracle SQL & Power BI note**: Neither Oracle Database (`sql/*.sql`) nor Power BI Desktop (`powerbi/dax_measures.dax`, `powerbi/power_query_m.pq`) was executed; those layers were verified by static inspection against the delivery-level data.

---

## 2. Summary of Findings

| Check Area | Scope Checked | Result |
| --- | --- | --- |
| Full batting CSV validation | All `677` batters × `10` statistical columns in `data/clean/batting_stats.csv` | **0 discrepancies** against `src/analysis.py` rules |
| Full bowling CSV validation | All `529` bowlers × `7` statistical columns in `data/clean/bowling_stats.csv` | **0 discrepancies** against `src/analysis.py` rules |
| Regular vs. Super Over split | `260,920` deliveries (`260,759` regular, `161` Super Over) | Verified `inning` ∈ `{1, 2}` filter applied consistently |
| Extras & bowler runs conceded | `wides`, `noballs`, `byes`, `legbyes`, `penalty` | Verified against cricket scoring rules & `src/analysis.py` |
| Dismissals & run-out exclusions | `12,923` regular-innings wickets across 10 dismissal kinds | Verified (`12,908` batting dismissals; `11,795` bowler wickets) |
| Season Orange/Purple Cap leaders | `notebooks/ipl_analysis.ipynb` (`sec4-tables`) across `2008`–`2024` (17 seasons) | **0 discrepancies** vs. `deliveries_clean.csv` + `matches_clean.csv` |
| Cross-layer SQL/DAX consistency | Static review of `sql/03_views.sql`, `sql/04_analytical_queries.sql`, `powerbi/dax_measures.dax` | **2 cross-layer discrepancies/variants** & **5 ambiguities** documented in Section 6 |

---

## 3. Existing Project Definitions Verified

Across `src/analysis.py`, `sql/03_views.sql`, `powerbi/power_query_m.pq`, and `powerbi/dax_measures.dax`, the authoritative project definitions are:

- **Innings Scope**: Regular innings only (`inning` ∈ `{1, 2}`), excluding `161` Super Over deliveries (`inning` ∈ `{3, 4, 5, 6}` across `14` tied matches).
- **Batting Innings**: Count of distinct `(match_id, inning)` appearances across `batter`, `non_striker`, and non-null `player_dismissed`.
- **Batting Runs**: Sum of `batsman_runs` where `batter == player`.
- **Balls Faced**: Count of regular deliveries where `batter == player` and `extras_type != 'wides'` (includes `noballs`, `byes`, `legbyes`, `penalty`, and normal deliveries).
- **Batting Dismissals & Not Outs**: Count of regular deliveries where `is_wicket == 1`, `player_dismissed == player`, and `dismissal_kind != 'retired hurt'`. `not_outs = innings - dismissals`.
- **Batting Average & Strike Rate**: `round(runs / dismissals, 2)` (blank/`NaN` when `dismissals == 0`) and `round((runs / balls_faced) * 100, 2)` (blank/`NaN` when `balls_faced == 0`), rounded with `numpy.round` (IEEE-754 half-to-even) in `src/analysis.py`.
- **Fours & Sixes**: Count of regular deliveries where `batter == player` and `batsman_runs == 4` or `batsman_runs == 6`.
- **Bowling Innings**: Count of distinct `(match_id, inning)` where `bowler == player`.
- **Legal Balls Bowled**: Count of regular deliveries where `bowler == player` and `extras_type` not in `{'wides', 'noballs'}`.
- **Runs Conceded**: `batsman_runs + extra_runs` on `wides`, `batsman_runs + min(extra_runs, 1)` on `noballs`, and `batsman_runs` only on normal deliveries, `byes`, `legbyes`, and `penalty`.
- **Bowler Wickets**: Count of regular deliveries where `bowler == player`, `is_wicket == 1`, and `dismissal_kind` ∈ `{'caught', 'bowled', 'lbw', 'caught and bowled', 'stumped', 'hit wicket'}`.
- **Bowling Economy, Average, Strike Rate**: `round(runs_conceded / (legal_balls / 6.0), 2)`, `round(runs_conceded / wickets, 2)` (blank/`NaN` when `wickets == 0`), and `round(legal_balls / wickets, 2)` (blank/`NaN` when `wickets == 0`).

### Verified League-Wide Regular-Innings Totals (`deliveries_clean.csv`)
- **Total deliveries**: `260,920` (`260,759` regular innings + `161` Super Over)
- **Regular-innings `batsman_runs`**: `329,798` (`total_runs`: `347,470`)
- **Regular-innings `balls_faced`**: `252,384` (excluding `8,375` regular `wides`)
- **Regular-innings `legal_balls`**: `251,319` (excluding `8,375` `wides` and `1,065` `noballs`)
- **Regular-innings `runs_conceded` (bowler)**: `340,922`
- **Regular-innings `batting dismissals`**: `12,908` (excluding `15` `retired hurt`)
- **Regular-innings `bowler wickets`**: `11,795`

---

## 4. Independent Validation of Selected Players

### 4.1 Selected Batters (Top Performers & Edge-Case Players)

All independently computed values from `data/clean/deliveries_clean.csv` matched `data/clean/batting_stats.csv` exactly.

| Player | Innings (All Roles) | Striker-Only Innings | Not Outs | Dismissals | Runs | Balls Faced | Wides Excl. | No-Balls Incl. | HS | Avg | SR | 4s | 6s | Edge Cases Verified |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `V Kohli` | 244 | 244 | 37 | 207 | 8,004 | 6,065 | 167 | 18 | 113 | 38.67 | 131.97 | 706 | 273 | 9 run-outs counted; 10 SO runs (12 SO balls) excluded |
| `S Dhawan` | 221 | 221 | 29 | 192 | 6,769 | 5,324 | 157 | 22 | 106 | 35.26 | 127.14 | 768 | 153 | 1 `retired hurt` excluded from dismissals; 16 run-outs counted; 0 SO runs (6 SO balls) excluded |
| `RG Sharma` | 252 | 251 | 29 | 223 | 6,628 | 5,054 | 126 | 18 | 109 | 29.72 | 131.14 | 599 | 281 | 1 non-striker-only inning included; 11 run-outs counted; 2 SO runs (8 SO balls) excluded |
| `DA Warner` | 184 | 184 | 22 | 162 | 6,565 | 4,697 | 147 | 20 | 126 | 40.52 | 139.77 | 663 | 236 | 10 run-outs counted; 2 SO runs (8 SO balls) excluded |
| `MS Dhoni` | 229 | 228 | 95 | 134 | 5,243 | 3,812 | 135 | 22 | 84 | 39.13 | 137.54 | 363 | 252 | 1 non-striker-only inning included; 10 run-outs counted |
| `AB de Villiers` | 170 | 170 | 40 | 130 | 5,162 | 3,403 | 76 | 11 | 133 | 39.71 | 151.69 | 413 | 251 | 14 run-outs counted; 19 SO runs (12 SO balls) excluded |
| `CH Gayle` | 141 | 141 | 16 | 125 | 4,965 | 3,333 | 169 | 15 | 175 | 39.72 | 148.96 | 405 | 357 | 2 run-outs counted; 32 SO runs (23 SO balls) excluded |
| `KL Rahul` | 123 | 122 | 20 | 103 | 4,683 | 3,479 | 93 | 11 | 132 | 45.47 | 134.61 | 400 | 187 | 1 non-striker-only inning included; 3 run-outs counted; 6 SO runs (8 SO balls) excluded |
| `R Ashwin` | 94 | 89 | 34 | 60 | 800 | 675 | 23 | 1 | 50 | 13.33 | 118.52 | 63 | 27 | 5 non-striker-only innings; 1 `retired out` + 8 run-outs counted |
| `B Sai Sudharsan` | 25 | 25 | 3 | 22 | 1,034 | 743 | 27 | 8 | 103 | 47.00 | 139.17 | 102 | 31 | 1 `retired out` + 2 run-outs counted |
| `Atharva Taide` | 9 | 9 | 0 | 9 | 247 | 168 | 9 | 0 | 66 | 27.44 | 147.02 | 26 | 9 | 1 `retired out` as non-striker counted |
| `YK Pathan` | 154 | 153 | 44 | 110 | 3,204 | 2,241 | 89 | 12 | 100 | 29.13 | 142.97 | 263 | 161 | 1 `obstructing the field` + 11 run-outs counted; 18 SO runs excluded |
| `DJ Thornely` | 4 | 4 | 2 | 2 | 39 | 53 | 1 | 0 | 30 | 19.50 | 73.58 | 2 | 2 | 1 `retired hurt` excluded from dismissals (treated as not out) |
| `PBB Rajapaksa` | 13 | 13 | 1 | 12 | 277 | 191 | 10 | 1 | 50 | 23.08 | 145.03 | 25 | 14 | 1 `retired hurt` excluded from dismissals (treated as not out) |
| `A Nel` | 1 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0.00 | `NaN` | 0 | 0 | Non-striker run-out without facing a ball (`match_id = 336032`) |
| `BW Hilfenhaus` | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | `NaN` | `NaN` | 0 | 0 | Non-striker only (`match_id = 729293`) |

*(Note: `data/clean/batting_stats.csv` serializes integer-valued floats like `47.0` and `0.0` without trailing zeroes, matching standard `pandas.DataFrame.to_csv()` formatting.)*

### 4.2 Selected Bowlers (Top Performers & Edge-Case Players)

All independently computed values from `data/clean/deliveries_clean.csv` matched `data/clean/bowling_stats.csv` exactly.

| Player | Innings | Wickets | Legal Balls | Wides | No-Balls | Byes | Legbyes | Penalty | Runs Conceded | Econ | Avg | SR | Excluded Dismissals & SO Notes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `YS Chahal` | 159 | 205 | 3,521 | 98 | 9 | 12 | 40 | 0 | 4,602 | 7.84 | 22.45 | 17.18 | 8 run-outs excluded |
| `PP Chawla` | 191 | 192 | 3,850 | 43 | 2 | 7 | 26 | 0 | 5,108 | 7.96 | 26.60 | 20.05 | 9 run-outs excluded |
| `DJ Bravo` | 158 | 183 | 3,120 | 167 | 9 | 2 | 54 | 0 | 4,360 | 8.38 | 23.83 | 17.05 | 24 run-outs excluded |
| `B Kumar` | 176 | 181 | 3,910 | 138 | 12 | 9 | 88 | 0 | 4,929 | 7.56 | 27.23 | 21.60 | 14 run-outs excluded |
| `SP Narine` | 175 | 180 | 4,075 | 61 | 4 | 9 | 53 | 0 | 4,571 | 6.73 | 25.39 | 22.64 | 20 run-outs excluded; 6 SO balls excluded |
| `R Ashwin` | 208 | 180 | 4,524 | 151 | 4 | 5 | 49 | 0 | 5,369 | 7.12 | 29.83 | 25.13 | 17 run-outs + 1 `retired hurt` (`1359482`) excluded |
| `SL Malinga` | 122 | 170 | 2,828 | 128 | 18 | 15 | 58 | 1 | 3,362 | 7.13 | 19.78 | 16.64 | 18 run-outs excluded; 1 `penalty` (`extra_runs=7`) charged 0 runs |
| `JJ Bumrah` | 133 | 165 | 3,053 | 76 | 32 | 7 | 63 | 0 | 3,714 | 7.30 | 22.51 | 18.50 | 13 run-outs excluded; 3 SO wickets (24 SO balls) excluded |
| `Rashid Khan` | 121 | 149 | 2,859 | 29 | 0 | 7 | 41 | 0 | 3,252 | 6.82 | 21.83 | 19.19 | 8 run-outs excluded; 13 SO balls excluded |

---

## 5. Verification of Special Rules (Super Overs, Extras, Dismissals)

### 5.1 Super Overs
- `data/clean/deliveries_clean.csv` contains `161` Super Over deliveries (`inning` 3: `77`, `inning` 4: `72`, `inning` 5: `8`, `inning` 6: `4`) across `14` tied matches.
- These include `27` Super Over wickets (`10` `caught`, `8` `bowled`, `7` `run out`, `2` `lbw`) and `19` extra-containing deliveries (`5` `wides`, `4` `noballs`, `8` `legbyes`, `2` `byes`).
- Verified that **all 161** Super Over deliveries are excluded from `data/clean/batting_stats.csv` and `data/clean/bowling_stats.csv`. No player appeared exclusively in Super Overs (`0` Super-Over-only batters or bowlers).

### 5.2 Extras Treatment
Across the `260,759` regular-innings deliveries:
- **`wides` (`8,375` deliveries)**: `batsman_runs` is `0` on all wide rows (`extra_runs` ranges `1`–`5`). Excluded from `balls_faced` and `legal_balls`; all `extra_runs` charged to bowler `runs_conceded`.
- **`noballs` (`1,065` deliveries)**: Included in `balls_faced`, excluded from `legal_balls`. Verified `16` regular-innings no-ball deliveries have `extra_runs > 1` (e.g., `extra_runs = 2, 3, 5` from byes/legbyes off a no-ball, with `batsman_runs = 0`), and `min(extra_runs, 1)` correctly charges only the `1`-run no-ball penalty to the bowler.
- **`byes` (`671`) and `legbyes` (`3,993`)**: Included in `balls_faced` and `legal_balls`; `0` extra runs charged to bowler `runs_conceded`.
- **`penalty` (`2` deliveries)**: Match `335988` (`PP Ojha`, `extra_runs = 5`) and match `729309` (`SL Malinga`, `extra_runs = 7`). Neither charges penalty runs to the bowler (`0` `bowler_runs_conceded`). See Ambiguity #3 in Section 6 regarding legal-ball counting on `729309`.

### 5.3 Run-Outs and Other Dismissals
Across `12,923` regular-innings wicket deliveries (`is_wicket == 1`):
- **Credited to bowler (`11,795`)**: `caught` (`8,053`), `bowled` (`2,204`), `lbw` (`798`), `caught and bowled` (`367`), `stumped` (`358`), `hit wicket` (`15`).
- **Excluded from bowler wickets (`1,128`)**: `run out` (`1,107`), `retired hurt` (`15`), `obstructing the field` (`3`), `retired out` (`3`).
- **Counted as batting dismissals (`12,908`)**: All regular-innings wickets except `retired hurt` (`15`). Checked all `15` `retired hurt` events: none had the same player dismissed later in the same `(match_id, inning)`, and `0` players had duplicate dismissals within any regular `(match_id, inning)`.
- **Zero-denominator handling**: `48` batters with `0` dismissals have blank/`NaN` `average`; `4` batters with `0` `balls_faced` (`A Nel`, `BW Hilfenhaus`, `C Ganapathy`, `TP Sudhindra`) have blank/`NaN` `strike_rate`; `78` bowlers with `0` wickets have blank/`NaN` `bowling_average` and `bowling_strike_rate`; `0` bowlers have `0` `legal_balls`.

---

## 6. Discrepancies & Documented Ambiguities

### 6.1 Summary CSVs vs. Independent Delivery-Level Calculation
- **`data/clean/batting_stats.csv`**: **No discrepancies** (`0` mismatches across all `677` players and all `10` statistical metrics).
- **`data/clean/bowling_stats.csv`**: **No discrepancies** (`0` mismatches across all `529` players and all `7` statistical metrics).

### 6.2 Cross-Layer Discrepancies (SQL / Power BI vs. Master CSVs)

| # | Affected Layer / Location | Affected Player(s) | Metric | Expected Value (`batting_stats.csv` / `bowling_stats.csv`) | Actual Value in Alternate Layer | Cause & Assessment |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | `sql/04_analytical_queries.sql` (Query 1B, lines 27–44) | **181 of 677 batters**, including `RG Sharma`, `MS Dhoni`, `KD Karthik`, `KL Rahul`, `RA Jadeja`, `KA Pollard`, `R Ashwin`, plus `4` zero-ball-faced batters (`A Nel`, `BW Hilfenhaus`, `C Ganapathy`, `TP Sudhindra`) | Batting `innings` (`innings_batted_at_crease` in Query 1B) | `RG Sharma`: **252**<br>`MS Dhoni`: **229**<br>`KD Karthik`: **234**<br>`KL Rahul`: **123**<br>`RA Jadeja`: **184**<br>`KA Pollard`: **171**<br>`R Ashwin`: **94**<br>`A Nel` / `BW Hilfenhaus` / `C Ganapathy` / `TP Sudhindra`: **1** | `RG Sharma`: **251**<br>`MS Dhoni`: **228**<br>`KD Karthik`: **233**<br>`KL Rahul`: **122**<br>`RA Jadeja`: **180**<br>`KA Pollard`: **168**<br>`R Ashwin`: **89**<br>`A Nel` / `BW Hilfenhaus` / `C Ganapathy` / `TP Sudhindra`: **0 (omitted)** | Query 1B groups solely by `d.batter`, counting only innings where the player faced at least one ball (`innings_batted_at_crease`), whereas `src/analysis.py`, `sql/03_views.sql` (`vw_season_batting_summary`), and `powerbi/dax_measures.dax` (`Batting Innings`) union `batter`, `non_striker`, and `player_dismissed`. |
| 2 | `sql/03_views.sql` / `sql/04_analytical_queries.sql` (`ROUND(..., 2)`) vs. `src/analysis.py` (`np.round(..., 2)`) | **22 exact `.xx5` rounding cases** across `batting_stats.csv` and `bowling_stats.csv` (out of `39` total `.xx5` ties), e.g., `LRPL Taylor`, `R Tewatia`, `Shakib Al Hasan`, `Iqbal Abdulla`, `Mukesh Kumar`, `BAW Mendis` | `average`, `strike_rate`, `economy`, `bowling_average`, `bowling_strike_rate` | `LRPL Taylor` `average`: **25.42**<br>`R Tewatia` `average`: **25.32**<br>`Shakib Al Hasan` `average`: **19.82**<br>`Iqbal Abdulla` `bowling_average`: **27.72**<br>`Mukesh Kumar` `bowling_strike_rate`: **16.62**<br>`BAW Mendis` `economy`: **7.12**, `bowling_average`: **35.62** | Oracle `ROUND(..., 2)` (half-away-from-zero) produces `+.01` on even-hundredth `.xx5` ties:<br>`LRPL Taylor`: **25.43**<br>`R Tewatia`: **25.33**<br>`Shakib Al Hasan`: **19.83**<br>`Iqbal Abdulla`: **27.73**<br>`Mukesh Kumar`: **16.63**<br>`BAW Mendis`: **7.13**, **35.63** | `src/analysis.py` uses `numpy.round` (IEEE-754 round-half-to-even), whereas Oracle SQL `ROUND()` rounds halves away from zero and Power BI DAX `DIVIDE()` displays unrounded values formatted to `0.00`. (Note: `sql/03_views.sql` computes seasonal rather than career views, so any seasonal `.xx5` tie would differ similarly.) |

### 6.3 Documented Ambiguities in Project Definitions & Source Data

1. **Penalty Deliveries as Legal Balls / Balls Faced (`match_id = 729309`, `over = 4`)**:
   - All project layers (`src/analysis.py`, `sql/03_views.sql`, `powerbi/power_query_m.pq`) define `is_ball_faced = (extras_type != 'wides')` and `is_legal_ball = (~extras_type.isin({'wides', 'noballs'}))`.
   - In `match_id = 335988` (`inning = 2`, `over = 11`, `PP Ojha`), the `penalty` row (`ball = 6`, `extra_runs = 5`) is one of 6 legal balls in that over.
   - In `match_id = 729309` (`inning = 2`, `over = 4`, `SL Malinga`), there are 6 normal deliveries (`ball = 1, 3, 4, 5, 6, 7`) **plus** a separate `penalty` row (`ball = 2`, `batter = M Vijay`, `batsman_runs = 0`, `extra_runs = 7`). Under the uniform project rule, `SL Malinga` is credited with `7` legal balls in that over (`2,828` career `legal_balls`) and `M Vijay` with `1` ball faced (`2,150` career `balls_faced`). If a separate `penalty` row were treated as a non-delivery event (`0` balls), `SL Malinga`'s `legal_balls` would be `2,827` (still `economy = 7.13`, `bowling_strike_rate = 16.63` vs `16.64`) and `M Vijay`'s `balls_faced` would be `2,149` (`strike_rate = 121.87` vs `121.81`). Because the existing project formula explicitly treats only `wides`/`noballs` as non-legal, `batting_stats.csv` and `bowling_stats.csv` are faithful to the project definition.
2. **Boundary Counts Without a `non_boundary` Flag**:
   - `deliveries_clean.csv` has no explicit boundary / `non_boundary` indicator. Consequently, `fours` and `sixes` (and `Boundary Runs %` in Power BI) count all deliveries with `batsman_runs == 4` or `batsman_runs == 6`, which cannot separate rare all-run 4s or overthrows yielding 4/6 `batsman_runs`. (Already documented in `powerbi/README.md`.)
3. **Batting Dismissal Scope (`retired hurt` vs. `retired out` and `obstructing the field`)**:
   - Project definitions exclude only `retired hurt` (`15` events) from batting `dismissals`, while counting `retired out` (`3` events: `R Ashwin`, `Atharva Taide`, `B Sai Sudharsan`), `obstructing the field` (`3` events: `YK Pathan`, `A Mishra`, `RA Jadeja`), and `run out` (`1,107` events) as batting dismissals, and excluding all four from bowler `wickets`. This aligns with official cricket Laws and is consistent across Python, SQL views, and Power BI.
4. **Power BI `Highest Score` vs. `Fifties`/`Hundreds` Grouping**:
   - In `powerbi/dax_measures.dax`, `Highest Score`, `Fifties`, and `Hundreds` summarize `FactDeliveries` by `(MatchInningKey, batter)` rather than `(MatchInningKey, DimPlayer[Player])`. When a single player is selected or evaluated in a visual with `DimPlayer[Player]` on rows, this evaluates per-innings `batsman_runs` accurately, and `Highest Score` explicitly falls back to `0` when `[Batting Innings] > 0` for non-striker-only appearances (`A Nel`, `BW Hilfenhaus`, `C Ganapathy`, `TP Sudhindra`).
5. **Dataset Season Span (`2008–2024`)**:
   - While initial project background notes referenced `2008–2020`, the actual authoritative files in `data/raw/` and `data/clean/` contain `17` IPL seasons (`2008`–`2024`, `1,095` matches, `260,920` deliveries), matching `reports/data_quality_report.md`, `notebooks/ipl_analysis.ipynb`, and `powerbi/README.md`.
