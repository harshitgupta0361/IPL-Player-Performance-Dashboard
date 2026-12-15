"""Unit tests for data validation and cleaning rules in src/clean_data.py."""

from __future__ import annotations

import pandas as pd

from src.clean_data import (
    CITY_NAME_MAP,
    PLAYER_NAME_MAP,
    SEASON_MAP,
    TEAM_NAME_MAP,
    apply_mapping,
    clean_datasets,
    missing_summary,
    strip_string_columns,
    validate_raw_data,
)


def test_strip_string_columns_preserves_nans() -> None:
    df = pd.DataFrame({"name": ["  V Kohli ", None, "RG Sharma"], "runs": [8004, 0, 6628]})
    changed = strip_string_columns(df)
    assert changed == 1
    assert df.loc[0, "name"] == "V Kohli"
    assert pd.isna(df.loc[1, "name"])
    assert df.loc[2, "name"] == "RG Sharma"


def test_apply_mapping_counts_and_skips_missing_columns() -> None:
    df = pd.DataFrame(
        {
            "team1": ["Delhi Daredevils", "Mumbai Indians"],
            "team2": ["Kings XI Punjab", "Delhi Daredevils"],
        }
    )
    counts = apply_mapping(df, ["team1", "team2", "nonexistent_col"], TEAM_NAME_MAP)
    assert counts["Delhi Daredevils"] == 2
    assert counts["Kings XI Punjab"] == 1
    assert counts["Royal Challengers Bangalore"] == 0
    assert df["team1"].tolist() == ["Delhi Capitals", "Mumbai Indians"]
    assert df["team2"].tolist() == ["Punjab Kings", "Delhi Capitals"]


def test_validate_raw_data_clean_fixture(
    sample_matches_raw: pd.DataFrame, sample_deliveries_raw: pd.DataFrame
) -> None:
    summary = validate_raw_data(sample_matches_raw, sample_deliveries_raw)
    assert summary.matches_rows_raw == 2
    assert summary.deliveries_rows_raw == 8
    assert summary.matches_exact_dups == 0
    assert summary.matches_id_dups == 0
    assert summary.deliveries_exact_dups == 0
    assert summary.deliveries_ball_key_dups == 0
    assert summary.unparsed_dates == 0
    assert summary.orphan_delivery_match_ids == 0
    assert summary.matches_without_deliveries == 0
    assert summary.invalid_delivery_teams == 0
    assert summary.same_bat_bowl_team == 0
    assert summary.invalid_toss_winner == 0
    assert summary.invalid_match_winner == 0
    assert summary.negative_runs == 0
    assert summary.runs_sum_mismatch == 0
    assert summary.invalid_over_range == 0
    assert summary.invalid_ball_number == 0
    assert summary.invalid_is_wicket_flag == 0
    assert summary.wicket_flag_null_mismatch == 0
    assert summary.extras_without_type == 0
    assert summary.batter_equals_non_striker == 0
    assert summary.batter_equals_bowler == 0
    assert summary.super_over_deliveries == 1
    assert summary.super_over_matches == 1


def test_validate_raw_data_detects_anomalies(
    sample_matches_raw: pd.DataFrame, sample_deliveries_raw: pd.DataFrame
) -> None:
    bad_matches = pd.concat([sample_matches_raw, sample_matches_raw.iloc[[0]]], ignore_index=True)
    bad_deliveries = sample_deliveries_raw.copy()
    bad_deliveries.loc[0, "match_id"] = 999999  # orphan match_id
    bad_deliveries.loc[1, "total_runs"] = 99  # batsman_runs + extra_runs != total_runs
    bad_deliveries.loc[2, "over"] = 20  # outside [0, 19]
    bad_deliveries.loc[3, "player_dismissed"] = None  # is_wicket == 1 mismatch

    summary = validate_raw_data(bad_matches, bad_deliveries)
    assert summary.matches_exact_dups == 1
    assert summary.matches_id_dups == 1
    assert summary.orphan_delivery_match_ids == 1
    assert summary.runs_sum_mismatch == 1
    assert summary.invalid_over_range == 1
    assert summary.wicket_flag_null_mismatch == 1


def test_clean_datasets_standardizations_and_deduplication(
    sample_matches_raw: pd.DataFrame, sample_deliveries_raw: pd.DataFrame
) -> None:
    matches_dup = pd.concat([sample_matches_raw, sample_matches_raw.iloc[[0]]], ignore_index=True)
    orphan_row = sample_deliveries_raw.iloc[[0]].copy()
    orphan_row["match_id"] = 999999
    deliveries_with_orphan = pd.concat([sample_deliveries_raw, orphan_row], ignore_index=True)

    matches_clean, deliveries_clean, stats = clean_datasets(matches_dup, deliveries_with_orphan)

    assert stats["matches_dups_dropped"] == 1
    assert stats["orphan_deliveries_dropped"] == 1
    assert len(matches_clean) == 2
    assert len(deliveries_clean) == len(sample_deliveries_raw)

    # Season normalization (split-year -> int)
    assert matches_clean["season"].tolist() == [SEASON_MAP["2007/08"], SEASON_MAP["2020/21"]]
    assert pd.api.types.is_integer_dtype(matches_clean["season"])

    # City, team, and player standardizations + preserved nulls
    assert matches_clean.loc[0, "city"] == CITY_NAME_MAP["Bangalore"]
    assert pd.isna(matches_clean.loc[1, "city"])
    assert matches_clean.loc[0, "team1"] == TEAM_NAME_MAP["Royal Challengers Bangalore"]
    assert matches_clean.loc[0, "team2"] == TEAM_NAME_MAP["Delhi Daredevils"]
    assert matches_clean.loc[1, "team1"] == TEAM_NAME_MAP["Kings XI Punjab"]
    assert matches_clean.loc[1, "team2"] == TEAM_NAME_MAP["Rising Pune Supergiants"]
    assert matches_clean.loc[0, "player_of_match"] == PLAYER_NAME_MAP["NA Saini"]
    assert (deliveries_clean["bowler"].head(6) == "Navdeep Saini").all()


def test_clean_datasets_preserves_homonyms(
    sample_matches_raw: pd.DataFrame, sample_deliveries_raw: pd.DataFrame
) -> None:
    deliveries = sample_deliveries_raw.copy()
    deliveries.loc[6, "bowler"] = "N Saini"  # Nitin Saini must remain distinct from Navdeep Saini
    _, deliveries_clean, _ = clean_datasets(sample_matches_raw, deliveries)
    assert deliveries_clean.loc[6, "bowler"] == "N Saini"


def test_missing_summary_structure(sample_matches_raw: pd.DataFrame) -> None:
    rows = missing_summary(sample_matches_raw)
    by_col = {r["column"]: r for r in rows}
    assert by_col["id"]["missing_count"] == 0
    assert by_col["city"]["missing_count"] == 1
    assert by_col["city"]["missing_pct"] == 50.0
    assert by_col["method"]["missing_count"] == 2
