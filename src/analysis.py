"""Calculate IPL career batting and bowling statistics from cleaned CSVs."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CLEAN_DIR = PROJECT_ROOT / "data" / "clean"

BOWLER_WICKET_KINDS: frozenset[str] = frozenset(
    {
        "caught",
        "bowled",
        "lbw",
        "caught and bowled",
        "stumped",
        "hit wicket",
    }
)

ILLEGAL_EXTRA_TYPES: frozenset[str] = frozenset({"wides", "noballs"})


def filter_regular_innings(deliveries: pd.DataFrame) -> pd.DataFrame:
    """Exclude Super Over deliveries (inning > 2) per official IPL stat rules."""
    return deliveries.loc[deliveries["inning"].isin([1, 2])].copy()


def compute_batting_stats(deliveries: pd.DataFrame) -> pd.DataFrame:
    """Compute per-batter career statistics using cricket scoring rules."""
    reg = filter_regular_innings(deliveries)

    # All (match_id, inning, player) appearances at the crease (striker, non-striker, dismissed)
    appearances = pd.concat(
        [
            reg[["match_id", "inning", "batter"]].rename(columns={"batter": "player"}),
            reg[["match_id", "inning", "non_striker"]].rename(
                columns={"non_striker": "player"}
            ),
            reg.loc[reg["player_dismissed"].notna(), ["match_id", "inning", "player_dismissed"]].rename(
                columns={"player_dismissed": "player"}
            ),
        ],
        ignore_index=True,
    ).drop_duplicates()

    innings_counts = (
        appearances.groupby("player", as_index=False)
        .size()
        .rename(columns={"size": "innings"})
    )

    # Runs, balls faced (wides excluded, noballs included), 4s, 6s per delivery faced
    reg["is_ball_faced"] = (reg["extras_type"] != "wides").astype(int)
    reg["is_four"] = (reg["batsman_runs"] == 4).astype(int)
    reg["is_six"] = (reg["batsman_runs"] == 6).astype(int)

    facing_agg = (
        reg.groupby("batter", as_index=False)
        .agg(
            runs=("batsman_runs", "sum"),
            balls_faced=("is_ball_faced", "sum"),
            fours=("is_four", "sum"),
            sixes=("is_six", "sum"),
        )
        .rename(columns={"batter": "player"})
    )

    # Per-innings runs to compute highest score accurately across all appearances
    inning_runs = (
        reg.groupby(["batter", "match_id", "inning"], as_index=False)["batsman_runs"]
        .sum()
        .rename(columns={"batter": "player", "batsman_runs": "inning_runs"})
    )
    appearances_with_runs = appearances.merge(
        inning_runs, on=["match_id", "inning", "player"], how="left"
    )
    appearances_with_runs["inning_runs"] = (
        appearances_with_runs["inning_runs"].fillna(0).astype(int)
    )
    highest_scores = (
        appearances_with_runs.groupby("player", as_index=False)["inning_runs"]
        .max()
        .rename(columns={"inning_runs": "highest_score"})
    )

    # Dismissals: exclude 'retired hurt' per official cricket scoring
    dismissals_df = reg.loc[
        (reg["is_wicket"] == 1)
        & reg["player_dismissed"].notna()
        & (reg["dismissal_kind"] != "retired hurt")
    ]
    dismissals_counts = (
        dismissals_df.groupby("player_dismissed", as_index=False)
        .size()
        .rename(columns={"player_dismissed": "player", "size": "dismissals"})
    )

    batting = (
        innings_counts.merge(facing_agg, on="player", how="left")
        .merge(highest_scores, on="player", how="left")
        .merge(dismissals_counts, on="player", how="left")
    )

    for col in ["runs", "balls_faced", "fours", "sixes", "highest_score", "dismissals"]:
        batting[col] = batting[col].fillna(0).astype(int)

    batting["not_outs"] = (batting["innings"] - batting["dismissals"]).astype(int)

    # Handle zero denominators honestly with NaN rather than inf or 0
    batting["average"] = np.where(
        batting["dismissals"] > 0,
        np.round(batting["runs"] / batting["dismissals"], 2),
        np.nan,
    )
    batting["strike_rate"] = np.where(
        batting["balls_faced"] > 0,
        np.round((batting["runs"] / batting["balls_faced"]) * 100.0, 2),
        np.nan,
    )

    ordered_cols = [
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
    batting = (
        batting[ordered_cols]
        .sort_values(
            by=["runs", "average", "player"],
            ascending=[False, False, True],
            na_position="last",
        )
        .reset_index(drop=True)
    )
    return batting


def compute_bowling_stats(deliveries: pd.DataFrame) -> pd.DataFrame:
    """Compute per-bowler career statistics using cricket scoring rules."""
    reg = filter_regular_innings(deliveries)

    reg["is_legal_ball"] = (~reg["extras_type"].isin(ILLEGAL_EXTRA_TYPES)).astype(int)

    # Bowler runs conceded:
    # - batsman_runs always charged
    # - wides: all extra_runs charged
    # - noballs: 1-run no-ball penalty charged (any additional extra_runs are byes/legbyes)
    # - byes, legbyes, penalty: 0 extra_runs charged to bowler
    bowler_extras = np.where(
        reg["extras_type"] == "wides",
        reg["extra_runs"],
        np.where(reg["extras_type"] == "noballs", np.minimum(reg["extra_runs"], 1), 0),
    )
    reg["bowler_runs_conceded"] = reg["batsman_runs"] + bowler_extras

    reg["is_bowler_wicket"] = (
        (reg["is_wicket"] == 1) & reg["dismissal_kind"].isin(BOWLER_WICKET_KINDS)
    ).astype(int)

    innings_bowled = (
        reg[["match_id", "inning", "bowler"]]
        .drop_duplicates()
        .groupby("bowler", as_index=False)
        .size()
        .rename(columns={"bowler": "player", "size": "innings"})
    )

    bowling_agg = (
        reg.groupby("bowler", as_index=False)
        .agg(
            legal_balls=("is_legal_ball", "sum"),
            runs_conceded=("bowler_runs_conceded", "sum"),
            wickets=("is_bowler_wicket", "sum"),
        )
        .rename(columns={"bowler": "player"})
    )

    bowling = innings_bowled.merge(bowling_agg, on="player", how="inner")

    for col in ["innings", "legal_balls", "runs_conceded", "wickets"]:
        bowling[col] = bowling[col].astype(int)

    # Handle zero denominators honestly with NaN rather than inf or 0
    bowling["economy"] = np.where(
        bowling["legal_balls"] > 0,
        np.round(bowling["runs_conceded"] / (bowling["legal_balls"] / 6.0), 2),
        np.nan,
    )
    bowling["bowling_average"] = np.where(
        bowling["wickets"] > 0,
        np.round(bowling["runs_conceded"] / bowling["wickets"], 2),
        np.nan,
    )
    bowling["bowling_strike_rate"] = np.where(
        bowling["wickets"] > 0,
        np.round(bowling["legal_balls"] / bowling["wickets"], 2),
        np.nan,
    )

    ordered_cols = [
        "player",
        "innings",
        "wickets",
        "legal_balls",
        "runs_conceded",
        "economy",
        "bowling_average",
        "bowling_strike_rate",
    ]
    bowling = (
        bowling[ordered_cols]
        .sort_values(
            by=["wickets", "economy", "player"],
            ascending=[False, True, True],
            na_position="last",
        )
        .reset_index(drop=True)
    )
    return bowling


def main() -> None:
    """Load cleaned deliveries and write batting and bowling stats CSVs."""
    deliveries = pd.read_csv(CLEAN_DIR / "deliveries_clean.csv")

    batting_stats = compute_batting_stats(deliveries)
    bowling_stats = compute_bowling_stats(deliveries)

    batting_out = CLEAN_DIR / "batting_stats.csv"
    bowling_out = CLEAN_DIR / "bowling_stats.csv"

    batting_stats.to_csv(batting_out, index=False)
    bowling_stats.to_csv(bowling_out, index=False)

    print(f"Saved {batting_out} ({len(batting_stats):,} players)")
    print(f"Saved {bowling_out} ({len(bowling_stats):,} players)")


if __name__ == "__main__":
    main()
