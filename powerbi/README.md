# IPL Player Performance Dashboard — Power BI Build Specification

> **Availability Note:** Power BI Desktop cannot be operated headlessly via CLI to generate a `.pbix` binary directly, so no `.pbix` file was created. Everything needed to build the `.pbix` manually in Power BI Desktop is provided here:
> - [power_query_m.pq](file:///c:/Users/Neeraj_pc/Desktop/IPL_Player_Performance_Dashboard/powerbi/power_query_m.pq) — Star schema queries & cricket scoring helper columns
> - [dax_measures.dax](file:///c:/Users/Neeraj_pc/Desktop/IPL_Player_Performance_Dashboard/powerbi/dax_measures.dax) — Complete DAX measure library

---

## 1. Star Schema Data Model

### Tables
* **Fact Table:** `FactDeliveries` (260,920 rows from `data/clean/deliveries_clean.csv` + cricket flags `IsRegularInning`, `IsBallFaced`, `IsLegalBall`, `BowlerRunsConceded`, `IsBowlerWicket`, `IsDismissalCounted`, `IsFour`, `IsSix`, `OverNumber`, `MatchInningKey`)
* **Dimension Tables:**
  * `DimMatch` (1,095 rows from `data/clean/matches_clean.csv`, `id` renamed to `match_id`)
  * `DimSeason` (17 distinct seasons: `2008`–`2024`)
  * `DimTeam` (15 standardized franchises)
  * `DimPlayer` (740 distinct players across batters, bowlers, non-strikers, dismissed players, fielders, PoMs)
  * `DimPlayerCompare` (disconnected copy of `DimPlayer` for Page 3 Player 1 vs Player 2 comparison cards)
* **Measure Table:** `_Measures` (created via **Enter Data** with no rows; hide dummy `Column1` after adding measures)

### Relationships

```mermaid
flowchart LR
    DimSeason["DimSeason (season)"] -->|"1:* Active"| DimMatch["DimMatch (match_id)"]
    DimMatch -->|"1:* Active"| FactDeliveries["FactDeliveries"]
    DimTeam["DimTeam (Team)"] -->|"1:* Active (batting_team)"| FactDeliveries
    DimTeam -.->|"1:* Inactive (bowling_team)"| FactDeliveries
    DimPlayer["DimPlayer (Player)"] -->|"1:* Active (batter)"| FactDeliveries
    DimPlayer -.->|"1:* Inactive (bowler)"| FactDeliveries
    DimPlayer -.->|"1:* Inactive (player_dismissed)"| FactDeliveries
    DimPlayer -.->|"1:* Inactive (non_striker)"| FactDeliveries
```

| From (1) | To (*) | Cardinality | Cross-Filter | Status | Purpose |
| --- | --- | --- | --- | --- | --- |
| `DimSeason[season]` | `DimMatch[season]` | `1:*` | Single | **Active** | Season slicer & trends |
| `DimMatch[match_id]` | `FactDeliveries[match_id]` | `1:*` | Single | **Active** | Match metadata & drill-down |
| `DimTeam[Team]` | `FactDeliveries[batting_team]` | `1:*` | Single | **Active** | Default team batting filter |
| `DimTeam[Team]` | `FactDeliveries[bowling_team]` | `1:*` | Single | **Inactive** | Activated in bowling measures with `CROSSFILTER(..., NONE)` on `batting_team` |
| `DimPlayer[Player]` | `FactDeliveries[batter]` | `1:*` | Single | **Active** | Default player batting filter |
| `DimPlayer[Player]` | `FactDeliveries[bowler]` | `1:*` | Single | **Inactive** | Activated in bowling measures with `CROSSFILTER(..., NONE)` on `batter` |
| `DimPlayer[Player]` | `FactDeliveries[player_dismissed]` | `1:*` | Single | **Inactive** | Activated in `Dismissals` & `Batting Innings` with `CROSSFILTER(..., NONE)` on `batter` |
| `DimPlayer[Player]` | `FactDeliveries[non_striker]` | `1:*` | Single | **Inactive** | Activated in `Batting Innings` with `CROSSFILTER(..., NONE)` on `batter` |

### Scoring Rules, Exclusions & Approximations
* **Super Overs Excluded:** `FactDeliveries[IsRegularInning] = 1` restricts all delivery-level batting, bowling, and league scoring measures to `inning <= 2`, excluding the **161 Super Over deliveries** across **14 tied matches** (`inning` 3–6) per official IPL career/seasonal conventions. (`Total Matches` and `Team Unique Matches` count all `DimMatch` rows including ties and no-results.)
* **Boundary Approximation:** `deliveries_clean.csv` has no explicit boundary / `non_boundary` column. `IsFour` (`batsman_runs = 4`), `IsSix` (`batsman_runs = 6`), `Fours`, `Sixes`, and `Boundary Runs %` approximate boundaries using `batsman_runs = 4` or `6` (rare all-run 4s or overthrows resulting in 4/6 batsman runs cannot be separated).
* **Multi-Team Selection Semantics:** `DimTeam` is not linked directly to `DimMatch` to avoid ambiguous paths. `[Team Match Appearances]` sums team sides (`team1` + `team2`, totaling `2,190` across all 15 teams), whereas `[Team Unique Matches]` counts distinct `match_id`s involving at least one selected team (`1,095` league-wide). `[Team Win %]` divides `[Team Wins]` by `[Team Completed Appearances]`, giving exact per-team win % on team rows and weighted appearance win % when multiple teams are selected.
* **Relationship Isolation:** `Batting Innings`, `Dismissals`, and all bowling measures explicitly pair `CROSSFILTER(..., NONE)` on the interfering active relationship(s) (`batter` and/or `batting_team`) with `USERELATIONSHIP(...)` so active batting filters never intersect with non-striker, dismissed-player, bowler, or bowling-team calculations.

### Drill-Down Hierarchies to Create
1. **Tournament Hierarchy** (on `DimMatch`): `season` → `match_type` → `venue` → `match_id`
2. **Innings Phase Hierarchy** (on `FactDeliveries`): `inning` → `OverNumber` (`1`–`20`) → `ball`

---

## 2. Step-by-Step Build Instructions in Power BI Desktop

1. **Open Power BI Desktop** → **Get Data** → **Blank Query** → open **Power Query Editor**.
2. **Create Parameter:** **Manage Parameters** → **New Parameter** → Name: `ProjectRootPath`, Type: `Text`, Current Value: `C:\Users\Neeraj_pc\Desktop\IPL_Player_Performance_Dashboard`.
3. **Create Separate Queries in Dependency Order:**
   Each numbered `let ... in ...` block in [power_query_m.pq](file:///c:/Users/Neeraj_pc/Desktop/IPL_Player_Performance_Dashboard/powerbi/power_query_m.pq) **must be created as a separate Power Query query** (New Source → Blank Query → Advanced Editor), in this exact order because later queries reference earlier ones:
   1. `DimMatch` *(depends on `ProjectRootPath`)*
   2. `DimSeason` *(depends on `DimMatch`)*
   3. `DimTeam` *(depends on `DimMatch`)*
   4. `FactDeliveries` *(depends on `ProjectRootPath`)*
   5. `DimPlayer` *(depends on `FactDeliveries` and `DimMatch`)*
   6. `DimPlayerCompare` *(depends on `DimPlayer`)*
   Click **Close & Apply**.
4. **Configure Model Relationships:** Open **Model View**, set the 8 relationships in Section 1 (all `Single` cross-filter direction; confirm the 4 active solid lines and 4 inactive dotted lines), and create the two drill-down hierarchies.
5. **Add DAX Measures:** Click **Enter Data** → name table `_Measures` → **Load**. Create each measure from [dax_measures.dax](file:///c:/Users/Neeraj_pc/Desktop/IPL_Player_Performance_Dashboard/powerbi/dax_measures.dax) inside `_Measures`, format percentages (`0.0%`), decimals (`0.00`), and integers (`#,##0`), then hide `Column1`.

---

## 3. Three-Page Dashboard Design

### Shared Header & Slicers (Synced Across All Pages)
* `DimSeason[season]` (Dropdown / Between slider)
* `DimTeam[Team]` (Dropdown with Search)
* `DimPlayer[Player]` (Dropdown with Search; multi-select enabled on Page 3)

### Page 1: Overview
* **KPI Cards (Top Row):** `Total Matches`, `Total League Runs`, `Bowler Wickets`, `League Run Rate`, `Boundary Runs %` *(with subtitle noting Super Overs excluded & boundary approximation)*
* **Visuals:**
  1. **Top 10 Run Scorers** (Clustered Bar Chart: Axis = `DimPlayer[Player]`, Value = `[Batting Runs]`, Visual Filter = Top N `10` by `[Batting Runs]`; Tooltips = `[Batting Average]`, `[Batting Strike Rate]`, `[Highest Score]`)
  2. **Top 10 Wicket Takers** (Clustered Bar Chart: Axis = `DimPlayer[Player]`, Value = `[Bowler Wickets]`, Visual Filter = Top N `10` by `[Bowler Wickets]`; Tooltips = `[Bowling Economy]`, `[Bowling Average]`, `[Bowling Strike Rate]`)
  3. **Season Scoring & Wicket Trend** (Line & Stacked Column Chart: X-axis = **Tournament Hierarchy** `season → match_type → venue → match_id` for drill-down; Column Y = `[Total League Runs]`, Line Y = `[League Run Rate]`)
  4. **Team Win % Leaderboard** (Clustered Bar Chart: Axis = `DimTeam[Team]`, Value = `[Team Win %]`, Tooltips = `[Team Match Appearances]`, `[Team Unique Matches]`, `[Team Wins]`)

### Page 2: Player Analysis
*(Designed for 1 selected player in `DimPlayer[Player]`, or aggregate/ranked view when unfiltered)*
* **Batting KPI Cards:** `Batting Innings`, `Batting Runs`, `Not Outs`, `Batting Average`, `Batting Strike Rate`, `Highest Score`, `Fours`, `Sixes`
* **Bowling KPI Cards:** `Bowling Innings`, `Bowler Wickets`, `Legal Balls Bowled`, `Runs Conceded`, `Bowling Economy`, `Bowling Average`, `Bowling Strike Rate`
* **Visuals:**
  1. **Season-Wise Batting Trajectory** (Line & Clustered Column Chart: X-axis = `DimSeason[season]` with drill-down to `DimMatch[match_id]`, Column = `[Batting Runs]`, Line = `[Batting Strike Rate]`)
  2. **Season-Wise Bowling Trajectory** (Line & Clustered Column Chart: X-axis = `DimSeason[season]`, Column = `[Bowler Wickets]`, Line = `[Bowling Economy]`)
  3. **Over-by-Over Performance (Drill-Down)** (Clustered Column Chart: X-axis = **Innings Phase Hierarchy** `inning → OverNumber → ball`, Values = `[Batting Runs]` or `[Bowler Wickets]`)
  4. **Detailed Season Breakdown Matrix** (Rows = `DimSeason[season]`, Values = `[Batting Innings]`, `[Batting Runs]`, `[Batting Average]`, `[Batting Strike Rate]`, `[Bowler Wickets]`, `[Bowling Economy]`)

### Page 3: Player Comparison
*(Supports both multi-player comparison via `DimPlayer[Player]` multi-select AND head-to-head 2-player delta cards via `DimPlayer` vs `DimPlayerCompare`)*
* **Slicers:** `DimPlayer[Player]` (Player 1 / Multi-select group), `DimPlayerCompare[ComparePlayer]` (Player 2 for Head-to-Head cards), plus `DimSeason[season]` and `DimTeam[Team]`
* **Head-to-Head KPI Cards:** `[Batting Runs]` vs `[Player 2 Batting Runs]` & `[Runs Diff (P1 - P2)]`; `[Bowler Wickets]` vs `[Player 2 Bowler Wickets]` & `[Wickets Diff (P1 - P2)]`; `[Batting Average]` vs `[Player 2 Batting Average]`; `[Bowling Economy]` vs `[Player 2 Bowling Economy]`
* **Visuals:**
  1. **Multi-Player Comparison Matrix** (Rows = `DimPlayer[Player]` filtered to 2+ selected players; Values = `[Batting Innings]`, `[Batting Runs]`, `[Batting Average]`, `[Batting Strike Rate]`, `[Highest Score]`, `[Fifties]`, `[Hundreds]`, `[Bowler Wickets]`, `[Bowling Economy]`, `[Bowling Strike Rate]`, `[Batting Runs Rank]`, `[Bowling Wickets Rank]`)
  2. **Batting Efficiency Scatter Plot** (X = `[Batting Average]`, Y = `[Batting Strike Rate]`, Size = `[Batting Runs]`, Legend = `DimPlayer[Player]`)
  3. **Bowling Efficiency Scatter Plot** (X = `[Bowling Economy]`, Y = `[Bowling Strike Rate]`, Size = `[Bowler Wickets]`, Legend = `DimPlayer[Player]`)
  4. **Season-by-Season Head-to-Head Line Chart** (X = `DimSeason[season]`, Y = `[Batting Runs]` or `[Bowler Wickets]`, Legend = `DimPlayer[Player]`)
