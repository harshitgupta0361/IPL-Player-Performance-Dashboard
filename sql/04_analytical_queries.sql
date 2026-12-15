-- ============================================================================
-- 04_analytical_queries.sql
-- Oracle SQL analytical queries demonstrating JOIN, GROUP BY, CASE, RANK, DENSE_RANK
-- ============================================================================

-- ----------------------------------------------------------------------------
-- 1. TOP 10 BATSMEN (Pre-aggregated summary + live ball-by-ball verification)
-- ----------------------------------------------------------------------------
-- 1A. Top 10 batsmen with RANK and DENSE_RANK from ipl_batting_stats
SELECT player,
       innings,
       not_outs,
       runs,
       balls_faced,
       highest_score,
       average,
       strike_rate,
       fours,
       sixes,
       RANK() OVER (ORDER BY runs DESC)       AS run_rank,
       DENSE_RANK() OVER (ORDER BY runs DESC) AS run_dense_rank
  FROM ipl_batting_stats
 ORDER BY runs DESC, average DESC NULLS LAST
 FETCH FIRST 10 ROWS ONLY;

-- 1B. Dynamic calculation from ball-by-ball tables (JOIN + GROUP BY + CASE)
SELECT d.batter AS player,
       COUNT(DISTINCT d.match_id || '-' || d.inning) AS innings_batted_at_crease,
       SUM(d.batsman_runs) AS total_runs,
       SUM(CASE WHEN d.extras_type = 'wides' THEN 0 ELSE 1 END) AS balls_faced,
       ROUND(
           SUM(d.batsman_runs) * 100
           / NULLIF(SUM(CASE WHEN d.extras_type = 'wides' THEN 0 ELSE 1 END), 0),
           2
       ) AS strike_rate,
       SUM(CASE WHEN d.batsman_runs = 4 THEN 1 ELSE 0 END) AS fours,
       SUM(CASE WHEN d.batsman_runs = 6 THEN 1 ELSE 0 END) AS sixes
  FROM ipl_deliveries d
  JOIN ipl_matches m
    ON d.match_id = m.match_id
 WHERE d.inning IN (1, 2)
 GROUP BY d.batter
 ORDER BY total_runs DESC, strike_rate DESC NULLS LAST
 FETCH FIRST 10 ROWS ONLY;


-- ----------------------------------------------------------------------------
-- 2. TOP 10 BOWLERS (Excluding run-outs and retired dismissals via CASE)
-- ----------------------------------------------------------------------------
-- 2A. Top 10 bowlers from ipl_bowling_stats
SELECT player,
       innings,
       wickets,
       legal_balls,
       runs_conceded,
       economy,
       bowling_average,
       bowling_strike_rate,
       RANK() OVER (ORDER BY wickets DESC, economy ASC) AS wicket_rank,
       DENSE_RANK() OVER (ORDER BY wickets DESC)        AS wicket_dense_rank
  FROM ipl_bowling_stats
 ORDER BY wickets DESC, economy ASC NULLS LAST
 FETCH FIRST 10 ROWS ONLY;

-- 2B. Dynamic bowling calculation from ball-by-ball tables
SELECT d.bowler AS player,
       SUM(CASE WHEN d.extras_type IN ('wides', 'noballs') THEN 0 ELSE 1 END) AS legal_balls,
       SUM(
           d.batsman_runs + CASE
               WHEN d.extras_type = 'wides'   THEN d.extra_runs
               WHEN d.extras_type = 'noballs' THEN LEAST(d.extra_runs, 1)
               ELSE 0
           END
       ) AS runs_conceded,
       SUM(
           CASE
               WHEN d.is_wicket = 1
                AND d.dismissal_kind IN (
                    'caught', 'bowled', 'lbw',
                    'caught and bowled', 'stumped', 'hit wicket'
                )
               THEN 1
               ELSE 0
           END
       ) AS wickets,
       ROUND(
           SUM(
               d.batsman_runs + CASE
                   WHEN d.extras_type = 'wides'   THEN d.extra_runs
                   WHEN d.extras_type = 'noballs' THEN LEAST(d.extra_runs, 1)
                   ELSE 0
               END
           ) / NULLIF(SUM(CASE WHEN d.extras_type IN ('wides', 'noballs') THEN 0 ELSE 1 END) / 6, 0),
           2
       ) AS economy
  FROM ipl_deliveries d
  JOIN ipl_matches m
    ON d.match_id = m.match_id
 WHERE d.inning IN (1, 2)
 GROUP BY d.bowler
 ORDER BY wickets DESC, economy ASC NULLS LAST
 FETCH FIRST 10 ROWS ONLY;


-- ----------------------------------------------------------------------------
-- 3. SEASON-WISE PLAYER RANKINGS (Orange Cap & Purple Cap Leaders)
-- ----------------------------------------------------------------------------
-- 3A. Top 3 batters per season using RANK and DENSE_RANK
SELECT season,
       season_run_rank,
       season_run_dense_rank,
       player,
       innings,
       runs,
       batting_average,
       strike_rate,
       fours,
       sixes
  FROM vw_season_batting_summary
 WHERE season_run_rank <= 3
 ORDER BY season ASC, season_run_rank ASC;

-- 3B. Top 3 bowlers per season using RANK and DENSE_RANK
SELECT season,
       season_wicket_rank,
       season_wicket_dense_rank,
       player,
       innings,
       wickets,
       legal_balls,
       runs_conceded,
       economy,
       bowling_average
  FROM vw_season_bowling_summary
 WHERE season_wicket_rank <= 3
 ORDER BY season ASC, season_wicket_rank ASC;

-- 3C. Combined season Orange Cap & Purple Cap leaders
SELECT b.season,
       b.player      AS orange_cap_batter,
       b.runs        AS top_runs,
       b.strike_rate AS batter_sr,
       w.player      AS purple_cap_bowler,
       w.wickets     AS top_wickets,
       w.economy     AS bowler_economy
  FROM vw_season_batting_summary b
  JOIN vw_season_bowling_summary w
    ON b.season = w.season
 WHERE b.season_run_rank = 1
   AND w.season_wicket_rank = 1
 ORDER BY b.season ASC;


-- ----------------------------------------------------------------------------
-- 4. PLAYER COMPARISONS (All-Rounder Classification & Head-to-Head Peers)
-- ----------------------------------------------------------------------------
-- 4A. Combined batting & bowling profile with CASE role classification
SELECT COALESCE(bat.player, bowl.player) AS player,
       CASE
           WHEN NVL(bat.runs, 0) >= 1000 AND NVL(bowl.wickets, 0) >= 50 THEN 'Elite All-Rounder'
           WHEN NVL(bat.runs, 0) >= 2000 THEN 'Specialist Batter'
           WHEN NVL(bowl.wickets, 0) >= 80 THEN 'Specialist Bowler'
           ELSE 'Utility / Other'
       END AS player_tier,
       NVL(bat.runs, 0)          AS career_runs,
       bat.average               AS batting_avg,
       bat.strike_rate           AS batting_sr,
       NVL(bowl.wickets, 0)      AS career_wickets,
       bowl.economy              AS bowling_econ,
       bowl.bowling_strike_rate  AS bowling_sr
  FROM ipl_batting_stats bat
  FULL OUTER JOIN ipl_bowling_stats bowl
    ON bat.player = bowl.player
 WHERE NVL(bat.runs, 0) >= 1000
    OR NVL(bowl.wickets, 0) >= 50
 ORDER BY career_runs DESC, career_wickets DESC;

-- 4B. Side-by-side comparison of selected elite IPL batters
SELECT player,
       innings,
       not_outs,
       runs,
       highest_score,
       average,
       strike_rate,
       fours,
       sixes,
       RANK() OVER (ORDER BY average DESC NULLS LAST)     AS avg_rank,
       RANK() OVER (ORDER BY strike_rate DESC NULLS LAST) AS sr_rank
  FROM ipl_batting_stats
 WHERE player IN (
     'V Kohli', 'S Dhawan', 'RG Sharma',
     'DA Warner', 'AB de Villiers', 'MS Dhoni'
 )
 ORDER BY runs DESC;


-- ----------------------------------------------------------------------------
-- 5. TEAM-WISE AGGREGATES (Franchise Win Rates, Toss Impact, Season Scoring)
-- ----------------------------------------------------------------------------
-- 5A. Overall franchise ranking by win percentage (completed matches)
SELECT team,
       matches_played,
       wins,
       losses,
       no_results,
       win_pct_completed,
       avg_inning_score,
       RANK() OVER (ORDER BY win_pct_completed DESC NULLS LAST) AS win_pct_rank,
       DENSE_RANK() OVER (ORDER BY wins DESC)                   AS total_wins_dense_rank
  FROM vw_team_performance
 ORDER BY wins DESC, win_pct_completed DESC NULLS LAST;

-- 5B. Toss-decision win rate per team (CASE + GROUP BY)
SELECT toss_winner AS team,
       toss_decision,
       COUNT(*) AS tosses_won,
       SUM(CASE WHEN toss_winner = winner THEN 1 ELSE 0 END) AS matches_won_after_toss,
       ROUND(
           SUM(CASE WHEN toss_winner = winner THEN 1 ELSE 0 END) * 100
           / NULLIF(SUM(CASE WHEN result != 'no result' THEN 1 ELSE 0 END), 0),
           2
       ) AS toss_win_conversion_pct
  FROM ipl_matches
 GROUP BY toss_winner, toss_decision
 ORDER BY toss_winner ASC, toss_decision ASC;

-- 5C. Season-wise league scoring rate trend
SELECT season,
       COUNT(DISTINCT match_id) AS matches,
       SUM(total_runs) AS total_runs,
       SUM(is_legal_ball) AS legal_balls,
       ROUND(SUM(total_runs) / NULLIF(SUM(is_legal_ball) / 6, 0), 2) AS league_run_rate
  FROM vw_regular_deliveries
 GROUP BY season
 ORDER BY season ASC;
