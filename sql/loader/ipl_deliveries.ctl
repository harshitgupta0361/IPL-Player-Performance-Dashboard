OPTIONS (SKIP=1, DIRECT=FALSE, ERRORS=100)
LOAD DATA
CHARACTERSET UTF8
INFILE 'data/clean/deliveries_clean.csv'
BADFILE 'sql/loader/ipl_deliveries.bad'
DISCARDFILE 'sql/loader/ipl_deliveries.dsc'
TRUNCATE
INTO TABLE ipl_deliveries
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
TRAILING NULLCOLS
(
    match_id,
    inning,
    batting_team,
    bowling_team,
    over_no,
    ball,
    batter,
    bowler,
    non_striker,
    batsman_runs,
    extra_runs,
    total_runs,
    extras_type,
    is_wicket,
    player_dismissed,
    dismissal_kind,
    fielder
)
