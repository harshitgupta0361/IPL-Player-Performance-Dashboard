-- ============================================================================
-- 03_views.sql
-- Reusable Oracle SQL views for IPL batting, bowling, and team analytics
-- ============================================================================

-- 1. Regular-innings deliveries enriched with match season/date and cricket flags
--    Excludes Super Overs (inning > 2) per official IPL stat conventions.
CREATE OR REPLACE VIEW vw_regular_deliveries AS
SELECT d.match_id,
       m.season,
       m.match_date,
       m.match_type,
       m.venue,
       d.inning,
       d.batting_team,
       d.bowling_team,
       d.over_no,
       d.ball,
       d.batter,
       d.bowler,
       d.non_striker,
       d.batsman_runs,
       d.extra_runs,
       d.total_runs,
       d.extras_type,
       d.is_wicket,
       d.player_dismissed,
       d.dismissal_kind,
       d.fielder,
       CASE
           WHEN d.extras_type = 'wides' THEN 0
           ELSE 1
       END AS is_ball_faced,
       CASE
           WHEN d.extras_type IN ('wides', 'noballs') THEN 0
           ELSE 1
       END AS is_legal_ball,
       d.batsman_runs + CASE
           WHEN d.extras_type = 'wides'   THEN d.extra_runs
           WHEN d.extras_type = 'noballs' THEN LEAST(d.extra_runs, 1)
           ELSE 0
       END AS bowler_runs_conceded,
       CASE
           WHEN d.is_wicket = 1
            AND d.dismissal_kind IN (
                'caught', 'bowled', 'lbw',
                'caught and bowled', 'stumped', 'hit wicket'
            )
           THEN 1
           ELSE 0
       END AS is_bowler_wicket
  FROM ipl_deliveries d
  JOIN ipl_matches m
    ON d.match_id = m.match_id
 WHERE d.inning IN (1, 2);


-- 2. Season-wise player batting summary with RANK and DENSE_RANK
CREATE OR REPLACE VIEW vw_season_batting_summary AS
WITH appearances AS (
    SELECT season, match_id, inning, batter AS player
      FROM vw_regular_deliveries
    UNION
    SELECT season, match_id, inning, non_striker AS player
      FROM vw_regular_deliveries
    UNION
    SELECT season, match_id, inning, player_dismissed AS player
      FROM vw_regular_deliveries
     WHERE player_dismissed IS NOT NULL
),
innings_cnt AS (
    SELECT season, player, COUNT(*) AS innings
      FROM appearances
     GROUP BY season, player
),
inning_scores AS (
    SELECT season, match_id, inning, batter AS player,
           SUM(batsman_runs) AS inning_runs
      FROM vw_regular_deliveries
     GROUP BY season, match_id, inning, batter
),
batting_agg AS (
    SELECT season,
           batter AS player,
           SUM(batsman_runs) AS runs,
           SUM(is_ball_faced) AS balls_faced,
           SUM(CASE WHEN batsman_runs = 4 THEN 1 ELSE 0 END) AS fours,
           SUM(CASE WHEN batsman_runs = 6 THEN 1 ELSE 0 END) AS sixes
      FROM vw_regular_deliveries
     GROUP BY season, batter
),
dismissal_agg AS (
    SELECT season,
           player_dismissed AS player,
           COUNT(*) AS dismissals
      FROM vw_regular_deliveries
     WHERE is_wicket = 1
       AND player_dismissed IS NOT NULL
       AND dismissal_kind != 'retired hurt'
     GROUP BY season, player_dismissed
),
hs_agg AS (
    SELECT a.season,
           a.player,
           MAX(NVL(s.inning_runs, 0)) AS highest_score
      FROM appearances a
      LEFT JOIN inning_scores s
        ON a.season = s.season
       AND a.match_id = s.match_id
       AND a.inning = s.inning
       AND a.player = s.player
     GROUP BY a.season, a.player
),
season_base AS (
    SELECT i.season,
           i.player,
           i.innings,
           (i.innings - NVL(d.dismissals, 0)) AS not_outs,
           NVL(d.dismissals, 0) AS dismissals,
           NVL(b.runs, 0) AS runs,
           NVL(b.balls_faced, 0) AS balls_faced,
           NVL(h.highest_score, 0) AS highest_score,
           ROUND(NVL(b.runs, 0) / NULLIF(NVL(d.dismissals, 0), 0), 2) AS batting_average,
           ROUND(NVL(b.runs, 0) * 100 / NULLIF(NVL(b.balls_faced, 0), 0), 2) AS strike_rate,
           NVL(b.fours, 0) AS fours,
           NVL(b.sixes, 0) AS sixes
      FROM innings_cnt i
      LEFT JOIN batting_agg b
        ON i.season = b.season AND i.player = b.player
      LEFT JOIN dismissal_agg d
        ON i.season = d.season AND i.player = d.player
      LEFT JOIN hs_agg h
        ON i.season = h.season AND i.player = h.player
)
SELECT season,
       player,
       innings,
       not_outs,
       dismissals,
       runs,
       balls_faced,
       highest_score,
       batting_average,
       strike_rate,
       fours,
       sixes,
       RANK() OVER (
           PARTITION BY season
           ORDER BY runs DESC, strike_rate DESC NULLS LAST, player ASC
       ) AS season_run_rank,
       DENSE_RANK() OVER (
           PARTITION BY season
           ORDER BY runs DESC
       ) AS season_run_dense_rank
  FROM season_base;


-- 3. Season-wise player bowling summary with RANK and DENSE_RANK
CREATE OR REPLACE VIEW vw_season_bowling_summary AS
WITH bowler_innings AS (
    SELECT season, bowler AS player, COUNT(DISTINCT match_id || '-' || inning) AS innings
      FROM vw_regular_deliveries
     GROUP BY season, bowler
),
bowling_agg AS (
    SELECT season,
           bowler AS player,
           SUM(is_legal_ball) AS legal_balls,
           SUM(bowler_runs_conceded) AS runs_conceded,
           SUM(is_bowler_wicket) AS wickets
      FROM vw_regular_deliveries
     GROUP BY season, bowler
),
season_bowl AS (
    SELECT i.season,
           i.player,
           i.innings,
           b.wickets,
           b.legal_balls,
           b.runs_conceded,
           ROUND(b.runs_conceded / NULLIF(b.legal_balls / 6, 0), 2) AS economy,
           ROUND(b.runs_conceded / NULLIF(b.wickets, 0), 2) AS bowling_average,
           ROUND(b.legal_balls / NULLIF(b.wickets, 0), 2) AS bowling_strike_rate
      FROM bowler_innings i
      JOIN bowling_agg b
        ON i.season = b.season AND i.player = b.player
)
SELECT season,
       player,
       innings,
       wickets,
       legal_balls,
       runs_conceded,
       economy,
       bowling_average,
       bowling_strike_rate,
       RANK() OVER (
           PARTITION BY season
           ORDER BY wickets DESC, economy ASC NULLS LAST, player ASC
       ) AS season_wicket_rank,
       DENSE_RANK() OVER (
           PARTITION BY season
           ORDER BY wickets DESC
       ) AS season_wicket_dense_rank
  FROM season_bowl;


-- 4. Franchise-level performance summary view
CREATE OR REPLACE VIEW vw_team_performance AS
WITH team_matches AS (
    SELECT match_id, team1 AS team, winner, result FROM ipl_matches
    UNION ALL
    SELECT match_id, team2 AS team, winner, result FROM ipl_matches
),
team_inning_runs AS (
    SELECT batting_team AS team,
           AVG(inning_total) AS avg_inning_score
      FROM (
          SELECT batting_team, match_id, inning, SUM(total_runs) AS inning_total
            FROM vw_regular_deliveries
           GROUP BY batting_team, match_id, inning
      )
     GROUP BY batting_team
)
SELECT tm.team,
       COUNT(*) AS matches_played,
       SUM(CASE WHEN tm.team = tm.winner THEN 1 ELSE 0 END) AS wins,
       SUM(CASE WHEN tm.result = 'no result' THEN 1 ELSE 0 END) AS no_results,
       SUM(CASE WHEN tm.result != 'no result' AND tm.team != tm.winner THEN 1 ELSE 0 END) AS losses,
       ROUND(
           SUM(CASE WHEN tm.team = tm.winner THEN 1 ELSE 0 END) * 100
           / NULLIF(SUM(CASE WHEN tm.result != 'no result' THEN 1 ELSE 0 END), 0),
           2
       ) AS win_pct_completed,
       ROUND(tir.avg_inning_score, 2) AS avg_inning_score
  FROM team_matches tm
  LEFT JOIN team_inning_runs tir
    ON tm.team = tir.team
 GROUP BY tm.team, tir.avg_inning_score;
