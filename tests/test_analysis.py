"""Unit tests for cricket scoring & business rules in src/analysis.py."""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.analysis import (
    BOWLER_WICKET_KINDS,
    ILLEGAL_EXTRA_TYPES,
    compute_batting_stats,
    compute_bowling_stats,
    filter_regular_innings,
)


def test_filter_regular_innings_excludes_super_overs(sample_deliveries_raw: pd.DataFrame) -> None:
    reg = filter_regular_innings(sample_deliveries_raw)
    assert set(reg["inning"].unique()) == {1, 2}
    assert len(reg) == len(sample_deliveries_raw) - 1


def test_compute_batting_stats_rules(sample_deliveries_raw: pd.DataFrame) -> None:
    batting = compute_batting_stats(sample_deliveries_raw).set_index("player")

    # Batter A: regular inning 1 only (Super Over 6 & caught excluded);
    # faced 4 (legal), 0 (noball -> ball faced), 0 (wide -> NOT ball faced), retired hurt (NOT dismissal)
    a = batting.loc["Batter A"]
    assert a["innings"] == 1
    assert a["dismissals"] == 0
    assert a["not_outs"] == 1
    assert a["runs"] == 4
    assert a["balls_faced"] == 2  # legal ball + noball, wide excluded
    assert a["highest_score"] == 4
    assert pd.isna(a["average"])  # 0 dismissals -> NaN
    assert a["strike_rate"] == 200.0
    assert a["fours"] == 1
    assert a["sixes"] == 0

    # Batter B: appeared only as non_striker & run-out victim -> 1 inning, 1 dismissal, 0 balls faced
    b = batting.loc["Batter B"]
    assert b["innings"] == 1
    assert b["dismissals"] == 1
    assert b["not_outs"] == 0
    assert b["runs"] == 0
    assert b["balls_faced"] == 0
    assert b["highest_score"] == 0
    assert b["average"] == 0.0
    assert pd.isna(b["strike_rate"])  # 0 balls faced -> NaN

    # Batter C: 2 innings (match 1001 & 1002), 7 runs, 3 balls faced (byes ball counts as ball faced), 1 dismissal
    c = batting.loc["Batter C"]
    assert c["innings"] == 2
    assert c["dismissals"] == 1
    assert c["not_outs"] == 1
    assert c["runs"] == 7
    assert c["balls_faced"] == 3
    assert c["highest_score"] == 7
    assert c["average"] == 7.0
    assert c["strike_rate"] == np.round(7 / 3 * 100.0, 2)
    assert c["sixes"] == 1

    # Batter D: non_striker only with 0 dismissals and 0 balls faced
    d = batting.loc["Batter D"]
    assert d["innings"] == 1
    assert d["dismissals"] == 0
    assert d["not_outs"] == 1
    assert d["runs"] == 0
    assert d["balls_faced"] == 0
    assert d["highest_score"] == 0
    assert pd.isna(d["average"])
    assert pd.isna(d["strike_rate"])


def test_compute_batting_stats_counts_retired_out_and_obstructing_field() -> None:
    df = pd.DataFrame(
        [
            {
                "match_id": 1,
                "inning": 1,
                "batting_team": "Team A",
                "bowling_team": "Team B",
                "over": 0,
                "ball": 1,
                "batter": "P1",
                "bowler": "B1",
                "non_striker": "P2",
                "batsman_runs": 1,
                "extra_runs": 0,
                "total_runs": 1,
                "extras_type": None,
                "is_wicket": 1,
                "player_dismissed": "P1",
                "dismissal_kind": "retired out",
                "fielder": None,
            },
            {
                "match_id": 1,
                "inning": 1,
                "batting_team": "Team A",
                "bowling_team": "Team B",
                "over": 0,
                "ball": 2,
                "batter": "P2",
                "bowler": "B1",
                "non_striker": "P3",
                "batsman_runs": 0,
                "extra_runs": 0,
                "total_runs": 0,
                "extras_type": None,
                "is_wicket": 1,
                "player_dismissed": "P2",
                "dismissal_kind": "obstructing the field",
                "fielder": None,
            },
        ]
    )
    batting = compute_batting_stats(df).set_index("player")
    bowling = compute_bowling_stats(df).set_index("player")

    assert batting.loc["P1", "dismissals"] == 1
    assert batting.loc["P2", "dismissals"] == 1
    assert bowling.loc["B1", "wickets"] == 0  # neither counts as a bowler wicket


def test_compute_bowling_stats_rules(sample_deliveries_raw: pd.DataFrame) -> None:
    bowling = compute_bowling_stats(sample_deliveries_raw).set_index("player")

    # NA Saini: 6 deliveries in inning 1:
    #   ball 1: 4 runs (legal)
    #   ball 2: noball with extra_runs=5 -> 1 run charged to bowler (not legal)
    #   ball 3: wide with extra_runs=2 -> 2 runs charged to bowler (not legal)
    #   ball 4: retired hurt (legal, 0 runs, NOT bowler wicket)
    #   ball 5: 6 batsman_runs + 1 bye -> 6 runs charged to bowler (legal)
    #   ball 6: 1 run + run out -> 1 run charged to bowler (legal, NOT bowler wicket)
    saini = bowling.loc["NA Saini"]
    assert saini["innings"] == 1
    assert saini["legal_balls"] == 4
    assert saini["runs_conceded"] == 14  # 4 + 1 + 2 + 0 + 6 + 1
    assert saini["wickets"] == 0
    assert saini["economy"] == np.round(14 / (4 / 6.0), 2)
    assert pd.isna(saini["bowling_average"])
    assert pd.isna(saini["bowling_strike_rate"])

    # Bowler Y: 1 regular bowled wicket (0 runs, 1 legal ball); Super Over 6 & caught excluded
    y = bowling.loc["Bowler Y"]
    assert y["innings"] == 1
    assert y["legal_balls"] == 1
    assert y["runs_conceded"] == 0
    assert y["wickets"] == 1
    assert y["economy"] == 0.0
    assert y["bowling_average"] == 0.0
    assert y["bowling_strike_rate"] == 1.0


def test_bowler_wicket_kinds_and_illegal_extras_constants() -> None:
    assert BOWLER_WICKET_KINDS == {
        "caught",
        "bowled",
        "lbw",
        "caught and bowled",
        "stumped",
        "hit wicket",
    }
    assert ILLEGAL_EXTRA_TYPES == {"wides", "noballs"}
