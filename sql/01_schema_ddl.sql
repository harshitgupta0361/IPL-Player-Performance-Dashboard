-- ============================================================================
-- 01_schema_ddl.sql
-- Oracle-compatible DDL for the IPL Player Performance Dashboard
-- Target RDBMS: Oracle Database 12c / 19c / 21c / 23ai
-- ============================================================================

-- Uncomment the block below if re-running from scratch on an existing schema:
/*
DROP VIEW vw_team_performance;
DROP VIEW vw_season_bowling_summary;
DROP VIEW vw_season_batting_summary;
DROP VIEW vw_regular_deliveries;
DROP TABLE ipl_deliveries CASCADE CONSTRAINTS PURGE;
DROP TABLE ipl_matches CASCADE CONSTRAINTS PURGE;
DROP TABLE ipl_batting_stats CASCADE CONSTRAINTS PURGE;
DROP TABLE ipl_bowling_stats CASCADE CONSTRAINTS PURGE;
*/

-- 1. Match-level dimension table (source: data/clean/matches_clean.csv)
CREATE TABLE ipl_matches (
    match_id        NUMBER(10)     NOT NULL,
    season          NUMBER(4)      NOT NULL,
    city            VARCHAR2(50),
    match_date      DATE           NOT NULL,
    match_type      VARCHAR2(40)   NOT NULL,
    player_of_match VARCHAR2(60),
    venue           VARCHAR2(120)  NOT NULL,
    team1           VARCHAR2(60)   NOT NULL,
    team2           VARCHAR2(60)   NOT NULL,
    toss_winner     VARCHAR2(60)   NOT NULL,
    toss_decision   VARCHAR2(10)   NOT NULL,
    winner          VARCHAR2(60),
    result          VARCHAR2(20)   NOT NULL,
    result_margin   NUMBER(5, 1),
    target_runs     NUMBER(5, 1),
    target_overs    NUMBER(4, 1),
    super_over      CHAR(1)        NOT NULL,
    method          VARCHAR2(10),
    umpire1         VARCHAR2(60)   NOT NULL,
    umpire2         VARCHAR2(60)   NOT NULL,
    CONSTRAINT pk_ipl_matches PRIMARY KEY (match_id),
    CONSTRAINT chk_matches_super_over CHECK (super_over IN ('Y', 'N')),
    CONSTRAINT chk_matches_toss_dec   CHECK (toss_decision IN ('bat', 'field'))
);

-- 2. Ball-by-ball fact table (source: data/clean/deliveries_clean.csv)
CREATE TABLE ipl_deliveries (
    match_id         NUMBER(10)    NOT NULL,
    inning           NUMBER(2)     NOT NULL,
    batting_team     VARCHAR2(60)  NOT NULL,
    bowling_team     VARCHAR2(60)  NOT NULL,
    over_no          NUMBER(2)     NOT NULL,
    ball             NUMBER(2)     NOT NULL,
    batter           VARCHAR2(60)  NOT NULL,
    bowler           VARCHAR2(60)  NOT NULL,
    non_striker      VARCHAR2(60)  NOT NULL,
    batsman_runs     NUMBER(2)     NOT NULL,
    extra_runs       NUMBER(2)     NOT NULL,
    total_runs       NUMBER(2)     NOT NULL,
    extras_type      VARCHAR2(20),
    is_wicket        NUMBER(1)     NOT NULL,
    player_dismissed VARCHAR2(60),
    dismissal_kind   VARCHAR2(30),
    fielder          VARCHAR2(60),
    CONSTRAINT pk_ipl_deliveries PRIMARY KEY (match_id, inning, over_no, ball),
    CONSTRAINT fk_deliveries_match FOREIGN KEY (match_id)
        REFERENCES ipl_matches (match_id),
    CONSTRAINT chk_deliveries_inning CHECK (inning BETWEEN 1 AND 6),
    CONSTRAINT chk_deliveries_over   CHECK (over_no BETWEEN 0 AND 19),
    CONSTRAINT chk_deliveries_ball   CHECK (ball >= 1),
    CONSTRAINT chk_deliveries_wicket CHECK (is_wicket IN (0, 1))
);

-- 3. Pre-aggregated career batting summary (source: data/clean/batting_stats.csv)
CREATE TABLE ipl_batting_stats (
    player        VARCHAR2(60)  NOT NULL,
    innings       NUMBER(5)     NOT NULL,
    not_outs      NUMBER(5)     NOT NULL,
    dismissals    NUMBER(5)     NOT NULL,
    runs          NUMBER(7)     NOT NULL,
    balls_faced   NUMBER(7)     NOT NULL,
    highest_score NUMBER(4)     NOT NULL,
    average       NUMBER(7, 2),
    strike_rate   NUMBER(7, 2),
    fours         NUMBER(5)     NOT NULL,
    sixes         NUMBER(5)     NOT NULL,
    CONSTRAINT pk_ipl_batting_stats PRIMARY KEY (player)
);

-- 4. Pre-aggregated career bowling summary (source: data/clean/bowling_stats.csv)
CREATE TABLE ipl_bowling_stats (
    player              VARCHAR2(60)  NOT NULL,
    innings             NUMBER(5)     NOT NULL,
    wickets             NUMBER(5)     NOT NULL,
    legal_balls         NUMBER(7)     NOT NULL,
    runs_conceded       NUMBER(7)     NOT NULL,
    economy             NUMBER(6, 2),
    bowling_average     NUMBER(7, 2),
    bowling_strike_rate NUMBER(7, 2),
    CONSTRAINT pk_ipl_bowling_stats PRIMARY KEY (player)
);

-- Indexes for analytical queries and joins
CREATE INDEX idx_matches_season       ON ipl_matches (season);
CREATE INDEX idx_deliveries_batter    ON ipl_deliveries (batter);
CREATE INDEX idx_deliveries_bowler    ON ipl_deliveries (bowler);
CREATE INDEX idx_deliveries_dismissed ON ipl_deliveries (player_dismissed);
