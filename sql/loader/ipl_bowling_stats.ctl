OPTIONS (SKIP=1, DIRECT=FALSE, ERRORS=100)
LOAD DATA
CHARACTERSET UTF8
INFILE 'data/clean/bowling_stats.csv'
BADFILE 'sql/loader/ipl_bowling_stats.bad'
DISCARDFILE 'sql/loader/ipl_bowling_stats.dsc'
TRUNCATE
INTO TABLE ipl_bowling_stats
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
TRAILING NULLCOLS
(
    player,
    innings,
    wickets,
    legal_balls,
    runs_conceded,
    economy,
    bowling_average,
    bowling_strike_rate
)
