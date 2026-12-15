# Oracle SQL Scripts — Execution Guide

All scripts in `sql/` use standard Oracle SQL syntax (Oracle Database 12c / 19c / 21c / 23ai).

## Folder Structure

- [01_schema_ddl.sql](file:///c:/Users/Neeraj_pc/Desktop/IPL_Player_Performance_Dashboard/sql/01_schema_ddl.sql) — Creates `ipl_matches`, `ipl_deliveries`, `ipl_batting_stats`, `ipl_bowling_stats` with primary keys, foreign key (`ipl_deliveries.match_id -> ipl_matches.match_id`), check constraints, and indexes.
- [02_load_data.sql](file:///c:/Users/Neeraj_pc/Desktop/IPL_Player_Performance_Dashboard/sql/02_load_data.sql) — Loading commands and post-load row/integrity verification queries.
- `sql/loader/*.ctl` — SQL*Loader control files (`ipl_matches.ctl`, `ipl_deliveries.ctl`, `ipl_batting_stats.ctl`, `ipl_bowling_stats.ctl`) mapping cleaned CSVs in `data/clean/`.
- [03_views.sql](file:///c:/Users/Neeraj_pc/Desktop/IPL_Player_Performance_Dashboard/sql/03_views.sql) — Creates `vw_regular_deliveries`, `vw_season_batting_summary`, `vw_season_bowling_summary`, and `vw_team_performance`.
- [04_analytical_queries.sql](file:///c:/Users/Neeraj_pc/Desktop/IPL_Player_Performance_Dashboard/sql/04_analytical_queries.sql) — Queries for Top 10 batsmen/bowlers, season-wise `RANK`/`DENSE_RANK` leaders, player comparisons, and team-wise aggregates.

> **Column Name Note:** Because `DATE` is an Oracle reserved word and `OVER` is an analytic keyword, CSV column `date` maps to `match_date`, `id` maps to `match_id`, and `over` maps to `over_no`.

---

## Step-by-Step Execution

Run commands from the project root directory (`IPL_Player_Performance_Dashboard`):

### 1. Create Tables & Constraints
In **SQL\*Plus** or **SQLcl** (or run inside **Oracle SQL Developer**):
```sql
@sql/01_schema_ddl.sql
```

### 2. Load Cleaned CSVs (SQL\*Loader)
Load `ipl_matches` **before** `ipl_deliveries` so the foreign key constraint succeeds:
```bash
sqlldr userid=<user>/<password>@<tns_alias> control=sql/loader/ipl_matches.ctl       log=sql/loader/ipl_matches.log
sqlldr userid=<user>/<password>@<tns_alias> control=sql/loader/ipl_deliveries.ctl    log=sql/loader/ipl_deliveries.log
sqlldr userid=<user>/<password>@<tns_alias> control=sql/loader/ipl_batting_stats.ctl log=sql/loader/ipl_batting_stats.log
sqlldr userid=<user>/<password>@<tns_alias> control=sql/loader/ipl_bowling_stats.ctl log=sql/loader/ipl_bowling_stats.log
```
*(Alternative: If using Oracle SQL Developer's **Import Data** wizard, import `matches_clean.csv` first, mapping `id -> match_id` and `date -> match_date` with format `YYYY-MM-DD`, then `deliveries_clean.csv` mapping `over -> over_no`.)*

### 3. Verify Loaded Data
```sql
@sql/02_load_data.sql
```

### 4. Create Analytical Views
```sql
@sql/03_views.sql
```

### 5. Run Analytical Queries
```sql
@sql/04_analytical_queries.sql
```
