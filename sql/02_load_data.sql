-- ============================================================================
-- 02_load_data.sql
-- Loading instructions & post-load verification for cleaned IPL CSVs
-- IMPORTANT: Load ipl_matches BEFORE ipl_deliveries (FK constraint).
-- ============================================================================

-- ----------------------------------------------------------------------------
-- OPTION A: Oracle SQL*Loader (recommended for bulk loading from CLI)
-- Run from the project root directory:
--
--   sqlldr userid=<user>/<password>@<tns_alias> control=sql/loader/ipl_matches.ctl       log=sql/loader/ipl_matches.log
--   sqlldr userid=<user>/<password>@<tns_alias> control=sql/loader/ipl_deliveries.ctl    log=sql/loader/ipl_deliveries.log
--   sqlldr userid=<user>/<password>@<tns_alias> control=sql/loader/ipl_batting_stats.ctl log=sql/loader/ipl_batting_stats.log
--   sqlldr userid=<user>/<password>@<tns_alias> control=sql/loader/ipl_bowling_stats.ctl log=sql/loader/ipl_bowling_stats.log
--
-- ----------------------------------------------------------------------------
-- OPTION B: Oracle SQLcl interactive LOAD commands
-- Note: SQLcl LOAD matches CSV headers to table columns, so column-renamed
-- targets (matches: id->match_id, date->match_date; deliveries: over->over_no)
-- are best loaded via SQL*Loader (Option A) or SQL Developer Import Wizard
-- with explicit column mapping, while batting/bowling stats match 1:1:
--
--   SET LOADFORMAT CSV
--   SET DATEFORMAT YYYY-MM-DD
--   LOAD ipl_batting_stats data/clean/batting_stats.csv
--   LOAD ipl_bowling_stats data/clean/bowling_stats.csv
-- ----------------------------------------------------------------------------

-- Post-load verification queries (execute after loading all four tables)
SELECT 'ipl_matches'       AS table_name, COUNT(*) AS loaded_rows, 1095   AS expected_rows FROM ipl_matches
UNION ALL
SELECT 'ipl_deliveries'    AS table_name, COUNT(*) AS loaded_rows, 260920 AS expected_rows FROM ipl_deliveries
UNION ALL
SELECT 'ipl_batting_stats' AS table_name, COUNT(*) AS loaded_rows, 677    AS expected_rows FROM ipl_batting_stats
UNION ALL
SELECT 'ipl_bowling_stats' AS table_name, COUNT(*) AS loaded_rows, 529    AS expected_rows FROM ipl_bowling_stats;

-- Verify referential integrity and season range
SELECT MIN(season) AS min_season,
       MAX(season) AS max_season,
       COUNT(DISTINCT season) AS total_seasons,
       MIN(match_date) AS first_match,
       MAX(match_date) AS last_match
  FROM ipl_matches;

SELECT COUNT(*) AS orphan_deliveries
  FROM ipl_deliveries d
  LEFT JOIN ipl_matches m ON d.match_id = m.match_id
 WHERE m.match_id IS NULL;
