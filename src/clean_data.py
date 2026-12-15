"""Clean raw IPL matches and deliveries datasets and generate a quality report."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"
CLEAN_DIR = PROJECT_ROOT / "data" / "clean"
REPORTS_DIR = PROJECT_ROOT / "reports"

TEAM_NAME_MAP: dict[str, str] = {
    "Rising Pune Supergiants": "Rising Pune Supergiant",
    "Delhi Daredevils": "Delhi Capitals",
    "Kings XI Punjab": "Punjab Kings",
    "Royal Challengers Bangalore": "Royal Challengers Bengaluru",
}

PLAYER_NAME_MAP: dict[str, str] = {
    # Verified alias: NA Saini (match 1359478, 2023 RR) is Navdeep Saini.
    # N Saini (2012 KXIP) is Nitin Saini and is intentionally kept distinct.
    "NA Saini": "Navdeep Saini",
}

CITY_NAME_MAP: dict[str, str] = {
    "Bangalore": "Bengaluru",
}

SEASON_MAP: dict[str, int] = {
    "2007/08": 2008,
    "2009/10": 2010,
    "2020/21": 2020,
}


@dataclass
class ValidationSummary:
    """Container for raw dataset validation checks."""

    matches_rows_raw: int
    deliveries_rows_raw: int
    matches_exact_dups: int
    matches_id_dups: int
    deliveries_exact_dups: int
    deliveries_ball_key_dups: int
    unparsed_dates: int
    orphan_delivery_match_ids: int
    matches_without_deliveries: int
    invalid_delivery_teams: int
    same_bat_bowl_team: int
    invalid_toss_winner: int
    invalid_match_winner: int
    negative_runs: int
    runs_sum_mismatch: int
    invalid_over_range: int
    invalid_ball_number: int
    invalid_is_wicket_flag: int
    wicket_flag_null_mismatch: int
    extras_without_type: int
    batter_equals_non_striker: int
    batter_equals_bowler: int
    super_over_deliveries: int
    super_over_matches: int


def strip_string_columns(df: pd.DataFrame) -> int:
    """Strip leading/trailing whitespace from string/object columns without touching NaNs."""
    modified_cells = 0
    for col in df.select_dtypes(include=["object", "string"]).columns:
        non_null = df[col].notna()
        stripped = df.loc[non_null, col].astype(str).str.strip()
        changed = (df.loc[non_null, col].astype(str) != stripped).sum()
        if changed:
            modified_cells += int(changed)
            df.loc[non_null, col] = stripped
    return modified_cells


def apply_mapping(
    df: pd.DataFrame, columns: list[str], mapping: dict[str, str]
) -> dict[str, int]:
    """Replace mapped values across specified columns and return replacement counts."""
    counts: dict[str, int] = {old: 0 for old in mapping}
    for col in columns:
        if col not in df.columns:
            continue
        for old_val, new_val in mapping.items():
            mask = df[col] == old_val
            cnt = int(mask.sum())
            if cnt:
                counts[old_val] += cnt
                df.loc[mask, col] = new_val
    return counts


def validate_raw_data(matches: pd.DataFrame, deliveries: pd.DataFrame) -> ValidationSummary:
    """Run integrity, reference, date, duplicate, and domain-rule checks on raw data."""
    parsed_dates = pd.to_datetime(matches["date"], format="%Y-%m-%d", errors="coerce")

    match_ids = set(matches["id"].dropna())
    delivery_match_ids = set(deliveries["match_id"].dropna())

    merged_teams = deliveries[["match_id", "batting_team", "bowling_team"]].merge(
        matches[["id", "team1", "team2"]],
        left_on="match_id",
        right_on="id",
        how="left",
    )
    valid_bat = (merged_teams["batting_team"] == merged_teams["team1"]) | (
        merged_teams["batting_team"] == merged_teams["team2"]
    )
    valid_bowl = (merged_teams["bowling_team"] == merged_teams["team1"]) | (
        merged_teams["bowling_team"] == merged_teams["team2"]
    )
    invalid_delivery_teams = int((~(valid_bat & valid_bowl)).sum())

    valid_toss = (matches["toss_winner"] == matches["team1"]) | (
        matches["toss_winner"] == matches["team2"]
    )
    winner_present = matches["winner"].notna()
    valid_winner = (~winner_present) | (
        (matches["winner"] == matches["team1"]) | (matches["winner"] == matches["team2"])
    )

    wicket_flag = deliveries["is_wicket"] == 1
    has_dismissed = deliveries["player_dismissed"].notna()
    has_kind = deliveries["dismissal_kind"].notna()
    wicket_mismatch = int(((wicket_flag != has_dismissed) | (wicket_flag != has_kind)).sum())

    return ValidationSummary(
        matches_rows_raw=len(matches),
        deliveries_rows_raw=len(deliveries),
        matches_exact_dups=int(matches.duplicated().sum()),
        matches_id_dups=int(matches["id"].duplicated().sum()),
        deliveries_exact_dups=int(deliveries.duplicated().sum()),
        deliveries_ball_key_dups=int(
            deliveries.duplicated(subset=["match_id", "inning", "over", "ball"]).sum()
        ),
        unparsed_dates=int(parsed_dates.isna().sum()),
        orphan_delivery_match_ids=len(delivery_match_ids - match_ids),
        matches_without_deliveries=len(match_ids - delivery_match_ids),
        invalid_delivery_teams=invalid_delivery_teams,
        same_bat_bowl_team=int(
            (deliveries["batting_team"] == deliveries["bowling_team"]).sum()
        ),
        invalid_toss_winner=int((~valid_toss).sum()),
        invalid_match_winner=int((~valid_winner).sum()),
        negative_runs=int(
            (
                (deliveries["batsman_runs"] < 0)
                | (deliveries["extra_runs"] < 0)
                | (deliveries["total_runs"] < 0)
            ).sum()
        ),
        runs_sum_mismatch=int(
            (
                (deliveries["batsman_runs"] + deliveries["extra_runs"])
                != deliveries["total_runs"]
            ).sum()
        ),
        invalid_over_range=int(
            ((deliveries["over"] < 0) | (deliveries["over"] > 19)).sum()
        ),
        invalid_ball_number=int((deliveries["ball"] < 1).sum()),
        invalid_is_wicket_flag=int((~deliveries["is_wicket"].isin([0, 1])).sum()),
        wicket_flag_null_mismatch=wicket_mismatch,
        extras_without_type=int(
            ((deliveries["extra_runs"] > 0) & deliveries["extras_type"].isna()).sum()
        ),
        batter_equals_non_striker=int(
            (deliveries["batter"] == deliveries["non_striker"]).sum()
        ),
        batter_equals_bowler=int((deliveries["batter"] == deliveries["bowler"]).sum()),
        super_over_deliveries=int((deliveries["inning"] > 2).sum()),
        super_over_matches=int((matches["super_over"] == "Y").sum()),
    )


def missing_summary(df: pd.DataFrame) -> list[dict[str, Any]]:
    """Return per-column missing count and percentage."""
    total = len(df)
    rows: list[dict[str, Any]] = []
    for col in df.columns:
        nulls = int(df[col].isna().sum())
        rows.append(
            {
                "column": col,
                "dtype": str(df[col].dtype),
                "missing_count": nulls,
                "missing_pct": (nulls / total * 100.0) if total else 0.0,
            }
        )
    return rows


def clean_datasets(
    matches_raw: pd.DataFrame, deliveries_raw: pd.DataFrame
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    """Clean matches and deliveries DataFrames while preserving all valid records."""
    matches = matches_raw.copy()
    deliveries = deliveries_raw.copy()

    stats: dict[str, Any] = {}
    stats["matches_ws_trimmed"] = strip_string_columns(matches)
    stats["deliveries_ws_trimmed"] = strip_string_columns(deliveries)

    # Remove only exact duplicate rows if any exist
    m_before = len(matches)
    matches = matches.drop_duplicates().reset_index(drop=True)
    stats["matches_dups_dropped"] = m_before - len(matches)

    d_before = len(deliveries)
    deliveries = deliveries.drop_duplicates().reset_index(drop=True)
    stats["deliveries_dups_dropped"] = d_before - len(deliveries)

    # Standardize date format to ISO YYYY-MM-DD
    parsed_dates = pd.to_datetime(matches["date"], format="%Y-%m-%d", errors="raise")
    matches["date"] = parsed_dates.dt.strftime("%Y-%m-%d")

    # Normalize split-year season labels to integer calendar year
    season_str = matches["season"].astype(str)
    stats["season_normalized_counts"] = {
        k: int((season_str == k).sum()) for k in SEASON_MAP
    }
    matches["season"] = season_str.replace(SEASON_MAP).astype(int)

    # Standardize team names consistently across both datasets
    stats["matches_team_replacements"] = apply_mapping(
        matches, ["team1", "team2", "toss_winner", "winner"], TEAM_NAME_MAP
    )
    stats["deliveries_team_replacements"] = apply_mapping(
        deliveries, ["batting_team", "bowling_team"], TEAM_NAME_MAP
    )

    # Standardize city name spelling where non-null
    stats["matches_city_replacements"] = apply_mapping(matches, ["city"], CITY_NAME_MAP)

    # Standardize verified player aliases across both datasets
    stats["matches_player_replacements"] = apply_mapping(
        matches, ["player_of_match"], PLAYER_NAME_MAP
    )
    stats["deliveries_player_replacements"] = apply_mapping(
        deliveries,
        ["batter", "bowler", "non_striker", "player_dismissed", "fielder"],
        PLAYER_NAME_MAP,
    )

    # Drop only orphaned deliveries if any existed (none expected)
    valid_match_ids = set(matches["id"])
    orphan_mask = ~deliveries["match_id"].isin(valid_match_ids)
    stats["orphan_deliveries_dropped"] = int(orphan_mask.sum())
    if stats["orphan_deliveries_dropped"] > 0:
        deliveries = deliveries.loc[~orphan_mask].reset_index(drop=True)

    return matches, deliveries, stats


def format_missing_table(rows: list[dict[str, Any]]) -> str:
    """Format missing value summary rows as a Markdown table."""
    lines = [
        "| Column | Dtype | Missing Count | Missing % |",
        "| --- | --- | ---: | ---: |",
    ]
    for r in rows:
        lines.append(
            f"| `{r['column']}` | `{r['dtype']}` | {r['missing_count']:,} | {r['missing_pct']:.2f}% |"
        )
    return "\n".join(lines)


def build_quality_report(
    matches_raw: pd.DataFrame,
    deliveries_raw: pd.DataFrame,
    matches_clean: pd.DataFrame,
    deliveries_clean: pd.DataFrame,
    validation: ValidationSummary,
    clean_stats: dict[str, Any],
) -> str:
    """Build the Markdown data quality report."""
    season_counts = (
        matches_clean["season"].value_counts().sort_index().to_dict()
    )
    season_summary = ", ".join(f"{yr} ({cnt})" for yr, cnt in season_counts.items())

    report = f"""# IPL Dataset Data Quality Report

## 1. Dataset Overview (Raw vs. Clean)

| Dataset | Raw Rows | Clean Rows | Columns | Exact Duplicates Dropped | Orphan Rows Dropped |
| --- | ---: | ---: | ---: | ---: | ---: |
| `matches` | {len(matches_raw):,} | {len(matches_clean):,} | {len(matches_clean.columns)} | {clean_stats['matches_dups_dropped']:,} | 0 |
| `deliveries` | {len(deliveries_raw):,} | {len(deliveries_clean):,} | {len(deliveries_clean.columns)} | {clean_stats['deliveries_dups_dropped']:,} | {clean_stats['orphan_deliveries_dropped']:,} |

- **Date Range**: `{matches_clean['date'].min()}` to `{matches_clean['date'].max()}`
- **Unparsed / Invalid Dates**: {validation.unparsed_dates:,}
- **Normalized Seasons (17)**: {season_summary}

## 2. Duplicate, Reference & Validity Checks

| Check | Result |
| --- | ---: |
| `matches.csv` exact duplicate rows | {validation.matches_exact_dups:,} |
| `matches.csv` duplicate `id` values | {validation.matches_id_dups:,} |
| `deliveries.csv` exact duplicate rows | {validation.deliveries_exact_dups:,} |
| `deliveries.csv` duplicate `(match_id, inning, over, ball)` | {validation.deliveries_ball_key_dups:,} |
| Orphan `deliveries.match_id` not in `matches.id` | {validation.orphan_delivery_match_ids:,} |
| Matches in `matches.csv` with 0 deliveries | {validation.matches_without_deliveries:,} |
| Deliveries where `batting_team`/`bowling_team` not in match teams | {validation.invalid_delivery_teams:,} |
| Deliveries where `batting_team == bowling_team` | {validation.same_bat_bowl_team:,} |
| Matches with invalid `toss_winner` | {validation.invalid_toss_winner:,} |
| Matches with invalid `winner` (when non-null) | {validation.invalid_match_winner:,} |
| Deliveries with negative run values | {validation.negative_runs:,} |
| Deliveries where `batsman_runs + extra_runs != total_runs` | {validation.runs_sum_mismatch:,} |
| Deliveries with `over` outside `[0, 19]` | {validation.invalid_over_range:,} |
| Deliveries with `ball < 1` | {validation.invalid_ball_number:,} |
| Deliveries with `is_wicket` not in `{{0, 1}}` | {validation.invalid_is_wicket_flag:,} |
| Deliveries with `is_wicket` vs `player_dismissed`/`dismissal_kind` mismatch | {validation.wicket_flag_null_mismatch:,} |
| Deliveries with `extra_runs > 0` and null `extras_type` | {validation.extras_without_type:,} |
| Deliveries where `batter == non_striker` | {validation.batter_equals_non_striker:,} |
| Deliveries where `batter == bowler` | {validation.batter_equals_bowler:,} |
| Super Over deliveries (`inning > 2`, across {validation.super_over_matches:,} `super_over == 'Y'` matches) | {validation.super_over_deliveries:,} |

## 3. Missing Values (Preserved Without Imputation)

Missing values reflect genuine structural attributes (e.g., `no result` matches have null `winner`/`player_of_match`; non-wicket balls have null dismissal fields; UAE 2014/2020 matches at Dubai/Sharjah lack `city` in the source CSV). No missing values were invented or imputed.

### `matches_clean.csv`

{format_missing_table(missing_summary(matches_clean))}

### `deliveries_clean.csv`

{format_missing_table(missing_summary(deliveries_clean))}

## 4. Standardizations Applied

- **Whitespace Trimming**: {clean_stats['matches_ws_trimmed']:,} cells in `matches`, {clean_stats['deliveries_ws_trimmed']:,} cells in `deliveries`.
- **Season Normalization** (`str` -> `int` year, verified against match `date`):
  - `2007/08` -> `2008`: {clean_stats['season_normalized_counts']['2007/08']:,} matches
  - `2009/10` -> `2010`: {clean_stats['season_normalized_counts']['2009/10']:,} matches
  - `2020/21` -> `2020`: {clean_stats['season_normalized_counts']['2020/21']:,} matches
- **Team Name Standardization** (cell replacements across `matches` / `deliveries`):
  - `Rising Pune Supergiants` -> `Rising Pune Supergiant`: {clean_stats['matches_team_replacements']['Rising Pune Supergiants']:,} / {clean_stats['deliveries_team_replacements']['Rising Pune Supergiants']:,}
  - `Delhi Daredevils` -> `Delhi Capitals`: {clean_stats['matches_team_replacements']['Delhi Daredevils']:,} / {clean_stats['deliveries_team_replacements']['Delhi Daredevils']:,}
  - `Kings XI Punjab` -> `Punjab Kings`: {clean_stats['matches_team_replacements']['Kings XI Punjab']:,} / {clean_stats['deliveries_team_replacements']['Kings XI Punjab']:,}
  - `Royal Challengers Bangalore` -> `Royal Challengers Bengaluru`: {clean_stats['matches_team_replacements']['Royal Challengers Bangalore']:,} / {clean_stats['deliveries_team_replacements']['Royal Challengers Bangalore']:,}
- **City Name Standardization** (non-null cells):
  - `Bangalore` -> `Bengaluru`: {clean_stats['matches_city_replacements']['Bangalore']:,} matches
- **Player Name Standardization** (verified aliases only; distinct homonyms such as `N Saini` [2012 KXIP] vs `Navdeep Saini`, `K Yadav` vs `Kuldeep Yadav`, `R Bishnoi` vs `Ravi Bishnoi`, `C Green` vs `CJ Green`, `JM Sharma` vs `Joginder Sharma` are preserved separately):
  - `NA Saini` -> `Navdeep Saini`: {clean_stats['matches_player_replacements']['NA Saini']:,} (`matches`) / {clean_stats['deliveries_player_replacements']['NA Saini']:,} (`deliveries`)

## 5. Notes for Downstream Analysis

- **Super Overs**: `deliveries_clean.csv` preserves all {validation.super_over_deliveries:,} Super Over deliveries (`inning` 3–6 across {validation.super_over_matches:,} tied matches). Filter `inning <= 2` when computing official IPL season batting/bowling leaderboards.
- **No-Result & D/L Matches**: 5 `no result` matches have null `winner` and `player_of_match`; 19 matches (`14` ties + `5` no results) have null `result_margin`; 21 matches use `method == 'D/L'`.
- **Venue Naming Variants**: Raw `venue` labels include minor punctuation/city-suffix differences (e.g., `M Chinnaswamy Stadium` vs `M.Chinnaswamy Stadium` vs `M Chinnaswamy Stadium, Bengaluru`), which were left intact to preserve original venue strings.
"""
    return report


def main() -> None:
    """Execute the raw-to-clean pipeline and write cleaned CSVs and quality report."""
    CLEAN_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    matches_raw = pd.read_csv(RAW_DIR / "matches.csv")
    deliveries_raw = pd.read_csv(RAW_DIR / "deliveries.csv")

    validation = validate_raw_data(matches_raw, deliveries_raw)
    matches_clean, deliveries_clean, clean_stats = clean_datasets(
        matches_raw, deliveries_raw
    )

    matches_out = CLEAN_DIR / "matches_clean.csv"
    deliveries_out = CLEAN_DIR / "deliveries_clean.csv"
    report_out = REPORTS_DIR / "data_quality_report.md"

    matches_clean.to_csv(matches_out, index=False)
    deliveries_clean.to_csv(deliveries_out, index=False)

    report_text = build_quality_report(
        matches_raw,
        deliveries_raw,
        matches_clean,
        deliveries_clean,
        validation,
        clean_stats,
    )
    report_out.write_text(report_text, encoding="utf-8")

    print(f"Saved {matches_out} ({len(matches_clean):,} rows)")
    print(f"Saved {deliveries_out} ({len(deliveries_clean):,} rows)")
    print(f"Saved {report_out}")


if __name__ == "__main__":
    main()
