OPTIONS (SKIP=1, DIRECT=FALSE, ERRORS=100)
LOAD DATA
CHARACTERSET UTF8
INFILE 'data/clean/batting_stats.csv'
BADFILE 'sql/loader/ipl_batting_stats.bad'
DISCARDFILE 'sql/loader/ipl_batting_stats.dsc'
TRUNCATE
INTO TABLE ipl_batting_stats
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
TRAILING NULLCOLS
(
    player,
    innings,
    not_outs,
    dismissals,
    runs,
    balls_faced,
    highest_score,
    average,
    strike_rate,
    fours,
    sixes
)
