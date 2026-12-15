// ============================================================================
// power_query_m.pq
// Power Query M scripts for the IPL Player Performance Dashboard Star Schema
//
// IMPORTANT — HOW TO USE IN POWER BI DESKTOP:
//   Do NOT paste this entire file into a single query.
//   Each numbered `let ... in ...` block below MUST be created as its own
//   separate query in Power Query Editor (Blank Query -> Advanced Editor),
//   in the exact dependency order listed below:
//
//     Step 0 (Parameter) : ProjectRootPath  (Text parameter)
//     Step 1 (Query 1)   : DimMatch         (depends on: ProjectRootPath)
//     Step 2 (Query 2)   : DimSeason        (depends on: DimMatch)
//     Step 3 (Query 3)   : DimTeam          (depends on: DimMatch)
//     Step 4 (Query 4)   : FactDeliveries   (depends on: ProjectRootPath)
//     Step 5 (Query 5)   : DimPlayer        (depends on: FactDeliveries, DimMatch)
//     Step 6 (Query 6)   : DimPlayerCompare (depends on: DimPlayer)
//
// Prerequisite Parameter `ProjectRootPath`:
//   Manage Parameters -> New Parameter -> Name: ProjectRootPath, Type: Text
//   Example: "C:\Users\Neeraj_pc\Desktop\IPL_Player_Performance_Dashboard"
// ============================================================================


// ============================================================================
// QUERY 1 OF 6 — Name this query: DimMatch
// Depends on: ProjectRootPath
// Source: data/clean/matches_clean.csv
// ============================================================================
let
    Source = Csv.Document(
        File.Contents(ProjectRootPath & "\data\clean\matches_clean.csv"),
        [Delimiter=",", Columns=20, Encoding=65001, QuoteStyle=QuoteStyle.Csv]
    ),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    ChangedTypes = Table.TransformColumnTypes(PromotedHeaders, {
        {"id", Int64.Type},
        {"season", Int64.Type},
        {"city", type text},
        {"date", type date},
        {"match_type", type text},
        {"player_of_match", type text},
        {"venue", type text},
        {"team1", type text},
        {"team2", type text},
        {"toss_winner", type text},
        {"toss_decision", type text},
        {"winner", type text},
        {"result", type text},
        {"result_margin", type number},
        {"target_runs", type number},
        {"target_overs", type number},
        {"super_over", type text},
        {"method", type text},
        {"umpire1", type text},
        {"umpire2", type text}
    }),
    RenamedId = Table.RenameColumns(ChangedTypes, {{"id", "match_id"}})
in
    RenamedId
// --- END QUERY: DimMatch ---


// ============================================================================
// QUERY 2 OF 6 — Name this query: DimSeason
// Depends on: DimMatch
// ============================================================================
let
    Source = DimMatch,
    SelectSeason = Table.SelectColumns(Source, {"season"}),
    DistinctSeasons = Table.Distinct(SelectSeason),
    SortedSeasons = Table.Sort(DistinctSeasons, {{"season", Order.Ascending}})
in
    SortedSeasons
// --- END QUERY: DimSeason ---


// ============================================================================
// QUERY 3 OF 6 — Name this query: DimTeam
// Depends on: DimMatch
// ============================================================================
let
    Source = DimMatch,
    T1 = Table.RenameColumns(Table.SelectColumns(Source, {"team1"}), {{"team1", "Team"}}),
    T2 = Table.RenameColumns(Table.SelectColumns(Source, {"team2"}), {{"team2", "Team"}}),
    Combined = Table.Combine({T1, T2}),
    DistinctTeams = Table.Distinct(Combined),
    SortedTeams = Table.Sort(DistinctTeams, {{"Team", Order.Ascending}})
in
    SortedTeams
// --- END QUERY: DimTeam ---


// ============================================================================
// QUERY 4 OF 6 — Name this query: FactDeliveries
// Depends on: ProjectRootPath
// Source: data/clean/deliveries_clean.csv
// Notes:
//   - IsRegularInning = 1 for inning <= 2; Super Overs (inning > 2) are 0
//     and excluded from regular-innings batting/bowling/league DAX measures.
//   - IsFour / IsSix approximate boundaries using batsman_runs = 4 or 6
//     because the source CSV lacks an explicit non_boundary indicator.
// ============================================================================
let
    Source = Csv.Document(
        File.Contents(ProjectRootPath & "\data\clean\deliveries_clean.csv"),
        [Delimiter=",", Columns=17, Encoding=65001, QuoteStyle=QuoteStyle.Csv]
    ),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    ChangedTypes = Table.TransformColumnTypes(PromotedHeaders, {
        {"match_id", Int64.Type},
        {"inning", Int64.Type},
        {"batting_team", type text},
        {"bowling_team", type text},
        {"over", Int64.Type},
        {"ball", Int64.Type},
        {"batter", type text},
        {"bowler", type text},
        {"non_striker", type text},
        {"batsman_runs", Int64.Type},
        {"extra_runs", Int64.Type},
        {"total_runs", Int64.Type},
        {"extras_type", type text},
        {"is_wicket", Int64.Type},
        {"player_dismissed", type text},
        {"dismissal_kind", type text},
        {"fielder", type text}
    }),
    AddMatchInningKey = Table.AddColumn(
        ChangedTypes,
        "MatchInningKey",
        each Text.From([match_id]) & "-" & Text.From([inning]),
        type text
    ),
    AddIsRegularInning = Table.AddColumn(
        AddMatchInningKey,
        "IsRegularInning",
        each if [inning] <= 2 then 1 else 0,
        Int64.Type
    ),
    AddIsBallFaced = Table.AddColumn(
        AddIsRegularInning,
        "IsBallFaced",
        each if [extras_type] = "wides" then 0 else 1,
        Int64.Type
    ),
    AddIsLegalBall = Table.AddColumn(
        AddIsBallFaced,
        "IsLegalBall",
        each if [extras_type] = "wides" or [extras_type] = "noballs" then 0 else 1,
        Int64.Type
    ),
    AddBowlerRunsConceded = Table.AddColumn(
        AddIsLegalBall,
        "BowlerRunsConceded",
        each [batsman_runs] + (
            if [extras_type] = "wides" then [extra_runs]
            else if [extras_type] = "noballs" then List.Min({[extra_runs], 1})
            else 0
        ),
        Int64.Type
    ),
    AddIsBowlerWicket = Table.AddColumn(
        AddBowlerRunsConceded,
        "IsBowlerWicket",
        each if [is_wicket] = 1 and List.Contains(
            {"caught", "bowled", "lbw", "caught and bowled", "stumped", "hit wicket"},
            [dismissal_kind]
        ) then 1 else 0,
        Int64.Type
    ),
    AddIsDismissalCounted = Table.AddColumn(
        AddIsBowlerWicket,
        "IsDismissalCounted",
        each if [is_wicket] = 1 and [player_dismissed] <> null and [dismissal_kind] <> "retired hurt"
             then 1 else 0,
        Int64.Type
    ),
    // Approximation: source CSV has no non_boundary flag; treats batsman_runs = 4 or 6 as boundaries
    AddIsFour = Table.AddColumn(
        AddIsDismissalCounted,
        "IsFour",
        each if [batsman_runs] = 4 then 1 else 0,
        Int64.Type
    ),
    AddIsSix = Table.AddColumn(
        AddIsFour,
        "IsSix",
        each if [batsman_runs] = 6 then 1 else 0,
        Int64.Type
    ),
    AddOverDisplay = Table.AddColumn(
        AddIsSix,
        "OverNumber",
        each [over] + 1,
        Int64.Type
    )
in
    AddOverDisplay
// --- END QUERY: FactDeliveries ---


// ============================================================================
// QUERY 5 OF 6 — Name this query: DimPlayer
// Depends on: FactDeliveries, DimMatch
// ============================================================================
let
    Batters = Table.RenameColumns(Table.SelectColumns(FactDeliveries, {"batter"}), {{"batter", "Player"}}),
    Bowlers = Table.RenameColumns(Table.SelectColumns(FactDeliveries, {"bowler"}), {{"bowler", "Player"}}),
    NonStrikers = Table.RenameColumns(Table.SelectColumns(FactDeliveries, {"non_striker"}), {{"non_striker", "Player"}}),
    Dismissed = Table.RenameColumns(
        Table.SelectRows(Table.SelectColumns(FactDeliveries, {"player_dismissed"}), each [player_dismissed] <> null),
        {{"player_dismissed", "Player"}}
    ),
    Fielders = Table.RenameColumns(
        Table.SelectRows(Table.SelectColumns(FactDeliveries, {"fielder"}), each [fielder] <> null),
        {{"fielder", "Player"}}
    ),
    PoM = Table.RenameColumns(
        Table.SelectRows(Table.SelectColumns(DimMatch, {"player_of_match"}), each [player_of_match] <> null),
        {{"player_of_match", "Player"}}
    ),
    Combined = Table.Combine({Batters, Bowlers, NonStrikers, Dismissed, Fielders, PoM}),
    DistinctPlayers = Table.Distinct(Combined),
    SortedPlayers = Table.Sort(DistinctPlayers, {{"Player", Order.Ascending}})
in
    SortedPlayers
// --- END QUERY: DimPlayer ---


// ============================================================================
// QUERY 6 OF 6 — Name this query: DimPlayerCompare
// Depends on: DimPlayer
// Purpose: Disconnected player selector for Page 3 head-to-head comparison cards
// ============================================================================
let
    Source = DimPlayer,
    Renamed = Table.RenameColumns(Source, {{"Player", "ComparePlayer"}})
in
    Renamed
// --- END QUERY: DimPlayerCompare ---
