"""Integration tests validating cleaned CSV datasets in data/clean/."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.analysis import compute_batting_stats, compute_bowling_stats
from src.clean_data import CITY_NAME_MAP, PLAYER_NAME_MAP, TEAM_NAME_MAP

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CLEAN_DIR = PROJECT_ROOT / "data" / "clean"


def test_cleaned_csv_files_exist() -> None:
    for name in [
        "matches_clean.csv",
        "deliveries_clean.csv",
        "batting_stats.csv",
        "bowling_stats.csv",
    ]:
        assert (CLEAN_DIR / name).is_file(), f"Missing cleaned file: {name}"


def test_matches_clean_schema_and_integrity() -> None:
    matches = pd.read_csv(CLEAN_DIR / "matches_clean.csv")
    expected_cols = [
        "id",
        "season",
        "city",
        "date",
        "match_type",
        "player_of_match",
        "venue",
        "team1",
        "team2",
        "toss_winner",
        "toss_decision",
        "winner",
        "result",
        "result_margin",
        "target_runs",
        "target_overs",
        "super_over",
        "method",
        "umpire1",
        "umpire2",
    ]
    assert list(matches.columns) == expected_cols
    assert len(matches) == 1095
    assert matches["id"].is_unique
    assert pd.api.types.is_integer_dtype(matches["season"])
    assert matches["season"].min() == 2008
    assert matches["season"].max() == 2024
    assert matches["season"].nunique() == 17

    # Required non-null columns
    for col in [
        "id",
        "season",
        "date",
        "match_type",
        "venue",
        "team1",
        "team2",
        "toss_winner",
        "toss_decision",
        "result",
        "super_over",
        "umpire1",
        "umpire2",
    ]:
        assert matches[col].isna().sum() == 0

    # No unmapped old team or city names remain
    all_teams = set(matches["team1"]).union(matches["team2"])
    assert all_teams.isdisjoint(TEAM_NAME_MAP.keys())
    assert "Bangalore" not in set(matches["city"].dropna())
    assert set(matches["super_over"].unique()) == {"Y", "N"}


def test_deliveries_clean_schema_and_referential_integrity() -> None:
    matches = pd.read_csv(CLEAN_DIR / "matches_clean.csv", usecols=["id"])
    deliveries = pd.read_csv(CLEAN_DIR / "deliveries_clean.csv")

    expected_cols = [
        "match_id",
        "inning",
        "batting_team",
        "bowling_team",
        "over",
        "ball",
        "batter",
        "bowler",
        "non_striker",
        "batsman_runs",
        "extra_runs",
        "total_runs",
        "extras_type",
        "is_wicket",
        "player_dismissed",
        "dismissal_kind",
        "fielder",
    ]
    assert list(deliveries.columns) == expected_cols
    assert len(deliveries) == 260920
    assert set(deliveries["match_id"]).issubset(set(matches["id"]))
    assert deliveries["over"].between(0, 19).all()
    assert (deliveries["ball"] >= 1).all()
    assert set(deliveries["is_wicket"].unique()) == {0, 1}
    assert ((deliveries["batsman_runs"] + deliveries["extra_runs"]) == deliveries["total_runs"]).all()

    # Super Overs preserved in deliveries_clean.csv (161 deliveries, inning 3..6)
    assert int((deliveries["inning"] > 2).sum()) == 161

    # No unmapped team or player aliases remain
    assert set(deliveries["batting_team"]).isdisjoint(TEAM_NAME_MAP.keys())
    assert set(deliveries["bowling_team"]).isdisjoint(TEAM_NAME_MAP.keys())
    for col in ["batter", "bowler", "non_striker", "player_dismissed", "fielder"]:
        assert set(deliveries[col].dropna()).isdisjoint(PLAYER_NAME_MAP.keys())


def test_batting_and_bowling_stats_match_deliveries_clean() -> None:
    deliveries = pd.read_csv(CLEAN_DIR / "deliveries_clean.csv")
    batting_csv = pd.read_csv(CLEAN_DIR / "batting_stats.csv")
    bowling_csv = pd.read_csv(CLEAN_DIR / "bowling_stats.csv")

    expected_bat_cols = [
        "player",
        "innings",
        "not_outs",
        "dismissals",
        "runs",
        "balls_faced",
        "highest_score",
        "average",
        "strike_rate",
        "fours",
        "sixes",
    ]
    expected_bowl_cols = [
        "player",
        "innings",
        "wickets",
        "legal_balls",
        "runs_conceded",
        "economy",
        "bowling_average",
        "bowling_strike_rate",
    ]
    assert list(batting_csv.columns) == expected_bat_cols
    assert list(bowling_csv.columns) == expected_bowl_cols
    assert len(batting_csv) == 677
    assert len(bowling_csv) == 529

    recomputed_bat = compute_batting_stats(deliveries)
    recomputed_bowl = compute_bowling_stats(deliveries)

    pd.testing.assert_frame_equal(batting_csv, recomputed_bat)
    pd.testing.assert_frame_equal(bowling_csv, recomputed_bowl)
