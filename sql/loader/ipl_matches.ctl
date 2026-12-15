OPTIONS (SKIP=1, DIRECT=FALSE, ERRORS=100)
LOAD DATA
CHARACTERSET UTF8
INFILE 'data/clean/matches_clean.csv'
BADFILE 'sql/loader/ipl_matches.bad'
DISCARDFILE 'sql/loader/ipl_matches.dsc'
TRUNCATE
INTO TABLE ipl_matches
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
TRAILING NULLCOLS
(
    match_id,
    season,
    city,
    match_date DATE "YYYY-MM-DD",
    match_type,
    player_of_match,
    venue,
    team1,
    team2,
    toss_winner,
    toss_decision,
    winner,
    result,
    result_margin,
    target_runs,
    target_overs,
    super_over,
    method,
    umpire1,
    umpire2
)
