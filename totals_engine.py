"""Transparent NBA combined-total calculation engine.

All game inputs are pregame observations supplied by the user. Missing optional
signals remain UNKNOWN and are not silently converted into affirmative signals.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

REQUIRED = [
    "Game_ID", "Game_Date", "Tipoff_UTC", "Stats_Observed_At", "Home_Team", "Away_Team",
    "Home_Pace", "Away_Pace",
    "Home_ORtg_Recent", "Away_ORtg_Recent",
    "Home_DRtg_Recent", "Away_DRtg_Recent",
]
OPTIONAL_DEFAULTS = {
    "Home_B2B": pd.NA,
    "Away_B2B": pd.NA,
    "Home_Elite_Defense": pd.NA,
    "Away_Elite_Defense": pd.NA,
    "Home_Defensive_Anchor_Out": pd.NA,
    "Away_Defensive_Anchor_Out": pd.NA,
    "Home_Absent_Player_Names": "",
    "Away_Absent_Player_Names": "",
    "Home_Questionable_Player_Names": "",
    "Away_Questionable_Player_Names": "",
    "Home_Absent_Role_Notes": "",
    "Away_Absent_Role_Notes": "",
    "Home_Key_Rebounder_Out": pd.NA,
    "Away_Key_Rebounder_Out": pd.NA,
    "Home_Foul_Drawing_Defender_Out": pd.NA,
    "Away_Foul_Drawing_Defender_Out": pd.NA,
    "Home_Elite_Perimeter_Defender_Out": pd.NA,
    "Away_Elite_Perimeter_Defender_Out": pd.NA,
    "Home_3in4": pd.NA,
    "Away_3in4": pd.NA,
    "Home_Travel_Miles": np.nan,
    "Away_Travel_Miles": np.nan,
    "Home_Time_Zone_Shift_Hours": np.nan,
    "Away_Time_Zone_Shift_Hours": np.nan,
    "Home_Role_Absence_Pts_Impact": np.nan,
    "Away_Role_Absence_Pts_Impact": np.nan,
    "Ref_Crew": "",
    "Ref_Avg_Fouls": np.nan,
    "League_Ref_Foul_P75": np.nan,
    "Ref_Avg_FTA": np.nan,
    "League_Ref_FTA_P75": np.nan,
    "Home_FTA_per100_Recent": np.nan,
    "Away_FTA_per100_Recent": np.nan,
    "League_FTA_per100_Avg": np.nan,
    "Injury_Observed_At": pd.NaT,
    "Ref_Observed_At": pd.NaT,
    "Market_Observed_At": pd.NaT,
    "Odds_API_Bookmaker_Count": np.nan,
    "Odds_API_Bookmakers": "",
    "Odds_API_Event_ID": "",
    "Divisional_Rivalry": pd.NA,
    "Venue": "",
    "East_to_West_Travel": pd.NA,
    "First_Half_Travel_Spot": pd.NA,
    "Expected_Game_Script_Pts": np.nan,
    "Garbage_Time_Adjustment_Pts": np.nan,
    "Late_Foul_Risk": pd.NA,
    "Late_Foul_Adjustment_Pts": np.nan,
    "Opening_Total": np.nan,
    "Current_Total": np.nan,
    "Public_Over_Pct": np.nan,
    "Public_Under_Pct": np.nan,
    "Public_Over_Money_Pct": np.nan,
    "Public_Under_Money_Pct": np.nan,
    "Over_Odds": np.nan,
    "Under_Odds": np.nan,
}
BOOL_COLS = [
    "Home_B2B", "Away_B2B", "Home_Elite_Defense", "Away_Elite_Defense",
    "Home_Defensive_Anchor_Out", "Away_Defensive_Anchor_Out",
    "Home_Key_Rebounder_Out", "Away_Key_Rebounder_Out",
    "Home_Foul_Drawing_Defender_Out", "Away_Foul_Drawing_Defender_Out",
    "Home_Elite_Perimeter_Defender_Out", "Away_Elite_Perimeter_Defender_Out",
    "Home_3in4", "Away_3in4",
    "Divisional_Rivalry", "East_to_West_Travel", "First_Half_Travel_Spot",
    "Late_Foul_Risk",
]
NUMERIC_COLS = [
    "Home_Pace", "Away_Pace", "Home_ORtg_Recent", "Away_ORtg_Recent",
    "Home_DRtg_Recent", "Away_DRtg_Recent", "Home_Travel_Miles", "Away_Travel_Miles",
    "Home_Time_Zone_Shift_Hours", "Away_Time_Zone_Shift_Hours", "Ref_Avg_Fouls",
    "League_Ref_Foul_P75", "Ref_Avg_FTA", "League_Ref_FTA_P75",
    "Home_FTA_per100_Recent", "Away_FTA_per100_Recent", "League_FTA_per100_Avg",
    "Expected_Game_Script_Pts", "Garbage_Time_Adjustment_Pts",
    "Late_Foul_Adjustment_Pts", "Home_Role_Absence_Pts_Impact",
    "Away_Role_Absence_Pts_Impact", "Opening_Total",
    "Current_Total", "Public_Over_Pct", "Public_Under_Pct",
    "Public_Over_Money_Pct", "Public_Under_Money_Pct", "Over_Odds", "Under_Odds",
]


def _bool_value(value):
    if pd.isna(value) or value == "":
        return None
    if isinstance(value, (bool, np.bool_)):
        return bool(value)
    s = str(value).strip().lower()
    if s in {"true", "1", "yes", "y"}:
        return True
    if s in {"false", "0", "no", "n"}:
        return False
    return None


def prepare_games(frame: pd.DataFrame) -> pd.DataFrame:
    df = frame.copy()
    missing = [c for c in REQUIRED if c not in df.columns]
    if missing:
        raise ValueError("Missing required columns: " + ", ".join(missing))
    for col, default in OPTIONAL_DEFAULTS.items():
        if col not in df.columns:
            df[col] = default
    for col in ["Home_Absent_Player_Names", "Away_Absent_Player_Names",
                "Home_Absent_Role_Notes", "Away_Absent_Role_Notes",
                "Home_Questionable_Player_Names", "Away_Questionable_Player_Names",
                "Ref_Crew", "Venue"]:
        df[col] = df[col].fillna("").astype(str).str.strip()
    for col in NUMERIC_COLS:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    for col in BOOL_COLS:
        df[col] = df[col].map(_bool_value)
    df["Game_Date"] = pd.to_datetime(df["Game_Date"], errors="coerce")
    df["Tipoff_UTC"] = pd.to_datetime(df["Tipoff_UTC"], errors="coerce", utc=True)
    df["Stats_Observed_At"] = pd.to_datetime(df["Stats_Observed_At"], errors="coerce", utc=True)
    for col in ["Injury_Observed_At", "Ref_Observed_At", "Market_Observed_At"]:
        df[col] = pd.to_datetime(df[col], errors="coerce", utc=True)
    for col in ["Home_Team", "Away_Team", "Game_ID"]:
        df[col] = df[col].astype("string").str.strip()
    if df["Game_ID"].isna().any() or df["Game_ID"].duplicated().any():
        raise ValueError("Game_ID must be present and unique for every fixture.")
    if df[["Game_Date", "Tipoff_UTC", "Stats_Observed_At", "Home_Team", "Away_Team"]].isna().any().any():
        raise ValueError("Game_Date, Tipoff_UTC, Stats_Observed_At, Home_Team and Away_Team must be present.")
    if (df["Stats_Observed_At"] >= df["Tipoff_UTC"]).any():
        raise ValueError("Stats_Observed_At must be strictly before Tipoff_UTC.")
    for col in ["Injury_Observed_At", "Ref_Observed_At", "Market_Observed_At"]:
        invalid = df[col].notna() & (df[col] >= df["Tipoff_UTC"])
        if invalid.any():
            raise ValueError(f"{col} must be strictly before Tipoff_UTC.")
    bad = []
    for c in ["Home_Pace", "Away_Pace", "Home_ORtg_Recent", "Away_ORtg_Recent",
              "Home_DRtg_Recent", "Away_DRtg_Recent"]:
        if df[c].isna().any() or (df[c] <= 0).any():
            bad.append(c)
    if bad:
        raise ValueError("Required pace/efficiency values must be positive numbers: " + ", ".join(bad))
    for c in ["Public_Over_Pct", "Public_Under_Pct", "Public_Over_Money_Pct", "Public_Under_Money_Pct"]:
        invalid = df[c].notna() & ~df[c].between(0, 100)
        if invalid.any():
            raise ValueError(f"{c} must be expressed as a percentage from 0 to 100.")
    for c in ["Over_Odds", "Under_Odds"]:
        if (df[c].notna() & (df[c] == 0)).any():
            raise ValueError(f"{c} must be a non-zero American-odds value.")
    return df


def _implied_probability(american_odds):
    if pd.isna(american_odds):
        return np.nan
    odds = float(american_odds)
    if odds == 0:
        return np.nan
    return (-odds / (-odds + 100.0)) if odds < 0 else (100.0 / (odds + 100.0))


def project_totals(frame: pd.DataFrame, settings: dict | None = None) -> pd.DataFrame:
    """Return one transparent calculation row per scheduled game."""
    cfg = {
        # Unvalidated coefficients are OFF by default. Keep the inputs/signals visible;
        # only activate a coefficient after a documented historical validation.
        "b2b_pace_reduction_pct": 0.0,
        "elite_defense_pace_reduction_pct": 0.0,
        "anchor_out_points": 0.0,
        "referee_top_quartile_points": 0.0,
        "rivalry_points": 0.0,
        "altitude_points": 0.0,
        "rlm_public_threshold_pct": 75.0,
        "blowout_margin_threshold": 15.0,
    }
    if settings:
        cfg.update(settings)
    df = prepare_games(frame)
    rows = []
    for _, g in df.iterrows():
        pace_base = (g.Home_Pace + g.Away_Pace) / 2.0
        b2b_known = g.Home_B2B is not None and g.Away_B2B is not None
        elite_known = g.Home_Elite_Defense is not None and g.Away_Elite_Defense is not None
        b2b_reduction = cfg["b2b_pace_reduction_pct"] if (g.Home_B2B is True or g.Away_B2B is True) else 0.0
        elite_reduction = cfg["elite_defense_pace_reduction_pct"] if (g.Home_Elite_Defense is True or g.Away_Elite_Defense is True) else 0.0
        b2b_multiplier = 1.0 - b2b_reduction / 100.0
        elite_multiplier = 1.0 - elite_reduction / 100.0
        pace_multiplier = b2b_multiplier * elite_multiplier
        pace_reduction_pct = (1.0 - pace_multiplier) * 100.0
        projected_possessions = pace_base * pace_multiplier

        home_eff = (g.Home_ORtg_Recent + g.Away_DRtg_Recent) / 2.0
        away_eff = (g.Away_ORtg_Recent + g.Home_DRtg_Recent) / 2.0
        # Factor 1 is the pace/efficiency baseline, including the explicit
        # elite-defence pace setting. Factor 4 isolates the B2B pace effect.
        factor1_possessions = pace_base * elite_multiplier
        unadjusted_base_total = factor1_possessions * (home_eff + away_eff) / 100.0
        home_base_pts = factor1_possessions * home_eff / 100.0
        away_base_pts = factor1_possessions * away_eff / 100.0
        baseline = home_base_pts + away_base_pts
        unadjusted_base_total = baseline
        fatigue_pace_adj = (projected_possessions * (home_eff + away_eff) / 100.0) - baseline

        # Role-aware defensive absences: the bonus goes to the opponent.
        anchor_known = g.Home_Defensive_Anchor_Out is not None and g.Away_Defensive_Anchor_Out is not None
        anchor_home_pts = cfg["anchor_out_points"] if g.Away_Defensive_Anchor_Out is True else 0.0
        anchor_away_pts = cfg["anchor_out_points"] if g.Home_Defensive_Anchor_Out is True else 0.0
        anchor_adj = anchor_home_pts + anchor_away_pts

        referee_foul_known = pd.notna(g.Ref_Avg_Fouls) and pd.notna(g.League_Ref_Foul_P75)
        referee_fta_known = pd.notna(g.Ref_Avg_FTA) and pd.notna(g.League_Ref_FTA_P75)
        referee_top = bool((referee_foul_known and g.Ref_Avg_Fouls >= g.League_Ref_Foul_P75) or
                           (referee_fta_known and g.Ref_Avg_FTA >= g.League_Ref_FTA_P75))
        team_ft_known = all(pd.notna(v) for v in [g.Home_FTA_per100_Recent, g.Away_FTA_per100_Recent, g.League_FTA_per100_Avg])
        teams_draw_fouls_high = bool(team_ft_known and
            (g.Home_FTA_per100_Recent + g.Away_FTA_per100_Recent) / 2.0 >= g.League_FTA_per100_Avg)
        referee_known = (referee_foul_known or referee_fta_known) and team_ft_known
        referee_adj = cfg["referee_top_quartile_points"] if referee_top and teams_draw_fouls_high else 0.0

        rivalry_known = g.Divisional_Rivalry is not None
        rivalry_adj = cfg["rivalry_points"] if g.Divisional_Rivalry is True else 0.0

        venue = str(g.Venue).strip().lower() if pd.notna(g.Venue) else ""
        altitude_known = bool(venue)
        altitude_adj = cfg["altitude_points"] if any(x in venue for x in ["denver", "salt lake", "utah"]) else 0.0

        game_script_known = pd.notna(g.Expected_Game_Script_Pts)
        game_script_adj = float(g.Expected_Game_Script_Pts) if game_script_known else 0.0
        garbage_time_known = pd.notna(g.Garbage_Time_Adjustment_Pts)
        garbage_time_adj = float(g.Garbage_Time_Adjustment_Pts) if garbage_time_known else 0.0
        late_foul_adj = float(g.Late_Foul_Adjustment_Pts) if pd.notna(g.Late_Foul_Adjustment_Pts) else 0.0
        late_foul_points_known = pd.notna(g.Late_Foul_Adjustment_Pts)

        home_role_impact_known = pd.notna(g.Home_Role_Absence_Pts_Impact)
        away_role_impact_known = pd.notna(g.Away_Role_Absence_Pts_Impact)
        home_role_points = float(g.Away_Role_Absence_Pts_Impact) if away_role_impact_known else 0.0
        away_role_points = float(g.Home_Role_Absence_Pts_Impact) if home_role_impact_known else 0.0
        home_context_points = anchor_home_pts + home_role_points
        away_context_points = anchor_away_pts + away_role_points
        role_absence_adj = home_role_points + away_role_points

        # Factor completeness is separate from numerical contribution. A zero
        # contribution is not evidence that the underlying factor was measured.
        role_flags = [g.Home_Key_Rebounder_Out, g.Away_Key_Rebounder_Out,
                      g.Home_Foul_Drawing_Defender_Out, g.Away_Foul_Drawing_Defender_Out,
                      g.Home_Elite_Perimeter_Defender_Out, g.Away_Elite_Perimeter_Defender_Out]
        role_flags_complete = all(flag is not None for flag in role_flags)
        role_impacts_complete = (
            (not any(flag is True for flag in [g.Home_Key_Rebounder_Out, g.Home_Foul_Drawing_Defender_Out,
                                                g.Home_Elite_Perimeter_Defender_Out]) or home_role_impact_known)
            and
            (not any(flag is True for flag in [g.Away_Key_Rebounder_Out, g.Away_Foul_Drawing_Defender_Out,
                                                g.Away_Elite_Perimeter_Defender_Out]) or away_role_impact_known)
        )
        factor2_complete = anchor_known and role_flags_complete and role_impacts_complete
        factor2_status = "COMPLETE" if factor2_complete else ("PARTIAL" if anchor_adj or role_absence_adj else "INCOMPLETE")
        factor3_complete = referee_foul_known and referee_fta_known and team_ft_known
        factor3_any_data = referee_foul_known or referee_fta_known or any(pd.notna(v) for v in [
            g.Home_FTA_per100_Recent, g.Away_FTA_per100_Recent, g.League_FTA_per100_Avg
        ])
        # The connected referee source supplies individual season averages, not
        # historical crew-game rates. Even complete field coverage is a proxy.
        factor3_status = "PARTIAL" if factor3_any_data else "INCOMPLETE"
        factor4_any_data = (
            b2b_known or g.Home_3in4 is not None or g.Away_3in4 is not None
            or pd.notna(g.Home_Travel_Miles) or pd.notna(g.Away_Travel_Miles)
            or pd.notna(g.Home_Time_Zone_Shift_Hours) or pd.notna(g.Away_Time_Zone_Shift_Hours)
            or g.East_to_West_Travel is not None or g.First_Half_Travel_Spot is not None
            or altitude_known
        )
        # A venue name alone does not verify altitude exposure; 3-in-4 and
        # per-team travel observations must also be present before this factor
        # could be marked complete. Until a source-backed altitude dataset is
        # connected, this remains PARTIAL when any fatigue/travel inputs exist.
        factor4_status = "PARTIAL" if factor4_any_data else "INCOMPLETE"
        late_foul_known = (g.Late_Foul_Risk is False) or late_foul_points_known
        factor5_any_data = game_script_known or garbage_time_known or late_foul_points_known or g.Late_Foul_Risk is not None
        # No automated, validated game-script/late-foul feed is connected yet.
        factor5_status = "PARTIAL" if factor5_any_data else "INCOMPLETE"
        rlm_core_known = (pd.notna(g.Opening_Total) and pd.notna(g.Current_Total)
                          and pd.notna(g.Public_Over_Pct) and pd.notna(g.Public_Under_Pct))
        rlm_money_known = pd.notna(g.Public_Over_Money_Pct) and pd.notna(g.Public_Under_Money_Pct)
        # The Odds API current-line feed is not a public-splits feed, and live
        # opening-line provenance is not yet captured. Never call this complete.
        factor6_status = "PARTIAL" if (rlm_core_known or rlm_money_known or pd.notna(g.Current_Total)) else "INCOMPLETE"

        total_adjustment = (fatigue_pace_adj + anchor_adj + referee_adj + rivalry_adj + altitude_adj +
                            game_script_adj + garbage_time_adj + late_foul_adj + role_absence_adj)
        projected_total = baseline + total_adjustment
        factor_adjustments_sum = (fatigue_pace_adj + anchor_adj + role_absence_adj +
                                  referee_adj + rivalry_adj + altitude_adj + game_script_adj +
                                  garbage_time_adj + late_foul_adj)
        factor_reconciliation = unadjusted_base_total + factor_adjustments_sum

        # Reverse line movement is a separate market signal; never enters projection.
        rlm = "UNKNOWN"
        public_side = "UNKNOWN"
        if pd.notna(g.Public_Over_Pct) and pd.notna(g.Public_Under_Pct):
            if g.Public_Over_Pct >= cfg["rlm_public_threshold_pct"]:
                public_side = "OVER"
            elif g.Public_Under_Pct >= cfg["rlm_public_threshold_pct"]:
                public_side = "UNDER"
            else:
                public_side = "NO_DOMINANT_SIDE"
        if pd.notna(g.Opening_Total) and pd.notna(g.Current_Total) and public_side != "UNKNOWN":
            delta = g.Current_Total - g.Opening_Total
            if public_side == "OVER" and delta < 0:
                rlm = "UNDER (reverse line movement)"
            elif public_side == "UNDER" and delta > 0:
                rlm = "OVER (reverse line movement)"
            elif public_side in {"OVER", "UNDER"} and delta != 0:
                rlm = f"LINE MOVES WITH PUBLIC ({public_side})"
            elif delta == 0:
                rlm = "NO LINE MOVEMENT"
            else:
                rlm = "NO CONTRADICTION"

        money_confirmation = "UNKNOWN"
        if pd.notna(g.Public_Over_Money_Pct) and pd.notna(g.Public_Under_Money_Pct):
            if public_side == "OVER" and g.Public_Under_Money_Pct > g.Public_Over_Money_Pct:
                money_confirmation = "UNDER money share exceeds OVER money share"
            elif public_side == "UNDER" and g.Public_Over_Money_Pct > g.Public_Under_Money_Pct:
                money_confirmation = "OVER money share exceeds UNDER money share"
            elif public_side in {"OVER", "UNDER"}:
                money_confirmation = "Money share aligned with ticket-share side"
            else:
                money_confirmation = "Money-share data available; no dominant ticket side"

        over_be = _implied_probability(g.Over_Odds)
        under_be = _implied_probability(g.Under_Odds)
        overround = (over_be + under_be - 1.0) * 100.0 if pd.notna(over_be) and pd.notna(under_be) else np.nan

        market_edge = np.nan
        market_lean = "UNKNOWN"
        if pd.notna(g.Current_Total):
            market_edge = projected_total - g.Current_Total
            market_lean = "OVER" if market_edge > 0 else ("UNDER" if market_edge < 0 else "NO EDGE")

        projected_margin = (
            projected_possessions * home_eff / 100.0 + home_context_points
        ) - (
            projected_possessions * away_eff / 100.0 + away_context_points
        )
        blowout_risk = "NOT HIGH"
        if abs(projected_margin) >= cfg["blowout_margin_threshold"]:
            if projected_margin > 0 and g.Home_B2B is True:
                blowout_risk = "REDUCED: HOME FAVOURITE ON B2B"
            elif projected_margin < 0 and g.Away_B2B is True:
                blowout_risk = "REDUCED: AWAY FAVOURITE ON B2B"
            else:
                blowout_risk = "HIGH"
        if pd.isna(g.Late_Foul_Risk):
            late_foul = "UNKNOWN"
        else:
            late_foul = "ELEVATED" if g.Late_Foul_Risk else "NOT ELEVATED"
        three_in_four = "UNKNOWN"
        fatigue_over_lean = "UNKNOWN"
        if g.Home_3in4 is not None or g.Away_3in4 is not None:
            fatigued = [side for side, flag in [("HOME", g.Home_3in4), ("AWAY", g.Away_3in4)] if flag is True]
            three_in_four = "3 GAMES IN 4 NIGHTS: " + ", ".join(fatigued) if fatigued else "NO CONFIRMED 3-IN-4 FLAG"
            fatigue_over_lean = "OVER LEAN: 3 GAMES IN 4 NIGHTS" if fatigued else "NO 3-IN-4 OVER SIGNAL"
        travel_signal = "UNKNOWN"
        if g.East_to_West_Travel is not None:
            travel_signal = "EAST-TO-WEST" if g.East_to_West_Travel else "NO EAST-TO-WEST TRAVEL"
        first_half_signal = "UNKNOWN"
        first_half_lean = "UNKNOWN"
        if g.First_Half_Travel_Spot is not None:
            if g.First_Half_Travel_Spot and g.East_to_West_Travel is True:
                first_half_signal = "EAST-TO-WEST FIRST-HALF TRAVEL SPOT"
                first_half_lean = "1H OVER LEAN: EAST-TO-WEST TRAVEL SPOT"
            elif g.First_Half_Travel_Spot:
                first_half_signal = "FIRST-HALF TRAVEL SPOT; EAST-TO-WEST NOT CONFIRMED"
                first_half_lean = "1H TRAVEL SPOT; EAST-TO-WEST NOT CONFIRMED"
            else:
                first_half_signal = "NO FIRST-HALF TRAVEL SPOT"
                first_half_lean = "NO FIRST-HALF OVER SIGNAL"

        quality = []
        if not b2b_known: quality.append("B2B status incomplete")
        if not elite_known: quality.append("elite-defence status incomplete")
        if not anchor_known: quality.append("defensive-anchor availability incomplete")
        injury_inputs_present = (any(flag is not None for flag in [g.Home_Defensive_Anchor_Out, g.Away_Defensive_Anchor_Out,
            g.Home_Key_Rebounder_Out, g.Away_Key_Rebounder_Out, g.Home_Foul_Drawing_Defender_Out,
            g.Away_Foul_Drawing_Defender_Out, g.Home_Elite_Perimeter_Defender_Out, g.Away_Elite_Perimeter_Defender_Out])
            or bool(g.Home_Absent_Player_Names) or bool(g.Away_Absent_Player_Names))
        if injury_inputs_present and pd.isna(g.Injury_Observed_At): quality.append("injury observation timestamp missing")
        ref_inputs_present = any(pd.notna(v) for v in [g.Ref_Avg_Fouls, g.League_Ref_Foul_P75,
            g.Ref_Avg_FTA, g.League_Ref_FTA_P75, g.Home_FTA_per100_Recent,
            g.Away_FTA_per100_Recent, g.League_FTA_per100_Avg]) or bool(g.Ref_Crew)
        if ref_inputs_present and pd.isna(g.Ref_Observed_At): quality.append("referee observation timestamp missing")
        market_inputs_present = any(pd.notna(v) for v in [g.Opening_Total, g.Current_Total, g.Public_Over_Pct,
            g.Public_Under_Pct, g.Public_Over_Money_Pct, g.Public_Under_Money_Pct, g.Over_Odds, g.Under_Odds])
        if market_inputs_present and pd.isna(g.Market_Observed_At): quality.append("market observation timestamp missing")
        role_flags = [g.Home_Key_Rebounder_Out, g.Away_Key_Rebounder_Out,
                      g.Home_Foul_Drawing_Defender_Out, g.Away_Foul_Drawing_Defender_Out,
                      g.Home_Elite_Perimeter_Defender_Out, g.Away_Elite_Perimeter_Defender_Out]
        if not all(flag is not None for flag in role_flags):
            quality.append("role-player availability flags incomplete")
        home_role_flags = [g.Home_Key_Rebounder_Out, g.Home_Foul_Drawing_Defender_Out, g.Home_Elite_Perimeter_Defender_Out]
        away_role_flags = [g.Away_Key_Rebounder_Out, g.Away_Foul_Drawing_Defender_Out, g.Away_Elite_Perimeter_Defender_Out]
        if any(flag is True for flag in home_role_flags) and not home_role_impact_known:
            quality.append("home role-player injury impact estimate missing")
        if any(flag is True for flag in away_role_flags) and not away_role_impact_known:
            quality.append("away role-player injury impact estimate missing")
        if g.Home_3in4 is None or g.Away_3in4 is None: quality.append("3-in-4 fatigue status incomplete")
        if not referee_known: quality.append("referee crew and team free-throw tendency data incomplete")
        if not rivalry_known: quality.append("rivalry status unknown")
        if not altitude_known: quality.append("venue unknown")
        if not game_script_known: quality.append("game-script points not supplied")
        if not garbage_time_known: quality.append("garbage-time points not supplied")
        if not late_foul_points_known: quality.append("late-foul points not supplied")
        if pd.isna(g.Opening_Total) or pd.isna(g.Current_Total) or public_side == "UNKNOWN":
            quality.append("RLM data incomplete")
        if pd.isna(g.Public_Over_Money_Pct) or pd.isna(g.Public_Under_Money_Pct):
            quality.append("public money-share data incomplete")
        rows.append({
            "Game_ID": g.Game_ID, "Game_Date": g.Game_Date, "Tipoff_UTC": g.Tipoff_UTC,
            "Stats_Observed_At": g.Stats_Observed_At, "Injury_Observed_At": g.Injury_Observed_At,
            "Ref_Observed_At": g.Ref_Observed_At, "Market_Observed_At": g.Market_Observed_At,
            "Odds_API_Bookmaker_Count": g.Odds_API_Bookmaker_Count,
            "Odds_API_Bookmakers": g.Odds_API_Bookmakers,
            "Odds_API_Event_ID": g.Odds_API_Event_ID,
            "Home_Absent_Player_Names": g.Home_Absent_Player_Names,
            "Away_Absent_Player_Names": g.Away_Absent_Player_Names,
            "Home_Absent_Role_Notes": g.Home_Absent_Role_Notes,
            "Away_Absent_Role_Notes": g.Away_Absent_Role_Notes,
            "Ref_Crew": g.Ref_Crew, "Ref_Avg_Fouls": g.Ref_Avg_Fouls,
            "League_Ref_Foul_P75": g.League_Ref_Foul_P75, "Ref_Avg_FTA": g.Ref_Avg_FTA,
            "League_Ref_FTA_P75": g.League_Ref_FTA_P75,
            "Ref_Official_Count": getattr(g, "Ref_Official_Count", np.nan),
            "Ref_Officials_Matched": getattr(g, "Ref_Officials_Matched", np.nan),
            "Ref_Officials_Unmatched": getattr(g, "Ref_Officials_Unmatched", ""),
            "Ref_Stats_Games_Min": getattr(g, "Ref_Stats_Games_Min", np.nan),
            "Ref_Stats_Season": getattr(g, "Ref_Stats_Season", np.nan),
            "Ref_Stats_Observed_At": getattr(g, "Ref_Stats_Observed_At", pd.NaT),
            "Ref_Stats_Method": getattr(g, "Ref_Stats_Method", ""),
            "Home_FTA_per100_Recent": g.Home_FTA_per100_Recent,
            "Away_FTA_per100_Recent": g.Away_FTA_per100_Recent,
            "League_FTA_per100_Avg": g.League_FTA_per100_Avg, "Home_Team": g.Home_Team,
            "Away_Team": g.Away_Team, "Projected_Possessions": projected_possessions,
            "Pace_Base": pace_base, "Pace_Adjustment_Pct": -pace_reduction_pct,
            "B2B_Pace_Adjustment_Pct": -b2b_reduction,
            "Elite_Defense_Pace_Adjustment_Pct": -elite_reduction,
            "Unadjusted_Base_Total": unadjusted_base_total,
            "Fatigue_Pace_Points_Adjustment": fatigue_pace_adj,
            "Factor_1_Status": "CALCULATED",
            "Factor_1_Inputs": f"pace={pace_base:.2f}; home_eff={home_eff:.2f}; away_eff={away_eff:.2f}; elite_defence_flags={g.Home_Elite_Defense}/{g.Away_Elite_Defense}; elite_defence_reduction={elite_reduction:.2f}%",
            "Factor_1_Points_Contribution": unadjusted_base_total,
            "Factor_2_Status": factor2_status,
            "Factor_2_Inputs": f"absent_home={g.Home_Absent_Player_Names or 'none listed'}; absent_away={g.Away_Absent_Player_Names or 'none listed'}; questionable_home={g.Home_Questionable_Player_Names or 'none listed'}; questionable_away={g.Away_Questionable_Player_Names or 'none listed'}; anchor_flags={g.Home_Defensive_Anchor_Out}/{g.Away_Defensive_Anchor_Out}; role_flags={g.Home_Key_Rebounder_Out}/{g.Home_Foul_Drawing_Defender_Out}/{g.Home_Elite_Perimeter_Defender_Out}|{g.Away_Key_Rebounder_Out}/{g.Away_Foul_Drawing_Defender_Out}/{g.Away_Elite_Perimeter_Defender_Out}; role_impacts={g.Home_Role_Absence_Pts_Impact}/{g.Away_Role_Absence_Pts_Impact}",
            "Factor_2_Points_Adjustment": anchor_adj + role_absence_adj,
            "Factor_3_Status": factor3_status,
            "Factor_3_Inputs": f"crew={g.Ref_Crew or 'unknown'}; crew_fouls={g.Ref_Avg_Fouls}; foul_p75={g.League_Ref_Foul_P75}; crew_fta={g.Ref_Avg_FTA}; fta_p75={g.League_Ref_FTA_P75}; team_fta100={(g.Home_FTA_per100_Recent, g.Away_FTA_per100_Recent, g.League_FTA_per100_Avg)}",
            "Factor_3_Points_Adjustment": referee_adj,
            "Factor_4_Status": factor4_status,
            "Factor_4_Inputs": f"B2B={g.Home_B2B}/{g.Away_B2B}; 3in4={g.Home_3in4}/{g.Away_3in4}; travel_miles={g.Home_Travel_Miles}/{g.Away_Travel_Miles}; timezone_shift_hours={g.Home_Time_Zone_Shift_Hours}/{g.Away_Time_Zone_Shift_Hours}; east_to_west={g.East_to_West_Travel}; first_half_travel={g.First_Half_Travel_Spot}; venue={g.Venue or 'unknown'}; altitude_points={altitude_adj}",
            "Factor_4_Points_Adjustment": fatigue_pace_adj + altitude_adj,
            "Factor_5_Status": factor5_status,
            "Factor_5_Inputs": f"game_script={g.Expected_Game_Script_Pts}; garbage_time={g.Garbage_Time_Adjustment_Pts}; late_foul_risk={g.Late_Foul_Risk}; late_foul_points={g.Late_Foul_Adjustment_Pts}",
            "Factor_5_Points_Adjustment": game_script_adj + garbage_time_adj + late_foul_adj,
            "Factor_6_Status": factor6_status,
            "Factor_6_Inputs": f"opening_total={g.Opening_Total}; current_total={g.Current_Total}; over_tickets={g.Public_Over_Pct}; under_tickets={g.Public_Under_Pct}; over_money={g.Public_Over_Money_Pct}; under_money={g.Public_Under_Money_Pct}",
            "Factor_6_Points_Adjustment": 0.0,
            "Factor_6_Signal_Only": True,
            "Supplemental_Rivalry_Adjustment": rivalry_adj,
            "Factor_Reconciliation_Total": factor_reconciliation,
            "Home_Projected_Efficiency": home_eff, "Away_Projected_Efficiency": away_eff,
            "Home_Base_Points": home_base_pts, "Away_Base_Points": away_base_pts,
            "Home_Context_Points_Adjustment": home_context_points,
            "Away_Context_Points_Adjustment": away_context_points,
            "Baseline_Total": baseline, "Defensive_Anchor_Adjustment": anchor_adj,
            "Referee_Adjustment": referee_adj, "Rivalry_Adjustment": rivalry_adj,
            "Altitude_Adjustment": altitude_adj, "Game_Script_Adjustment": game_script_adj,
            "Role_Player_Absence_Adjustment": role_absence_adj,
            "Garbage_Time_Adjustment": garbage_time_adj, "Late_Foul_Adjustment": late_foul_adj,
            "Total_Adjustment": total_adjustment, "Projected_Total": projected_total,
            "Projected_Margin": projected_margin, "Blowout_Risk": blowout_risk,
            "Late_Foul_Risk": late_foul, "Three_Games_In_Four_Nights": three_in_four,
            "Fatigue_Over_Lean": fatigue_over_lean, "Travel_Signal": travel_signal,
            "First_Half_Travel_Signal": first_half_signal, "First_Half_Travel_Lean": first_half_lean,
            "Public_Side": public_side,
            "Reverse_Line_Movement": rlm, "Money_Share_Confirmation": money_confirmation,
            "Current_Total": g.Current_Total, "Over_Breakeven_Pct": over_be * 100 if pd.notna(over_be) else np.nan,
            "Under_Breakeven_Pct": under_be * 100 if pd.notna(under_be) else np.nan,
            "Market_Overround_Pct": overround,
            "Model_Market_Difference": market_edge, "Market_Lean": market_lean,
            "Data_Quality_Warnings": "; ".join(quality) if quality else "No missing optional inputs detected",
        })
    return pd.DataFrame(rows)


def template_frame() -> pd.DataFrame:
    return pd.DataFrame([{
        "Game_ID": "EXAMPLE_001", "Game_Date": "2026-12-22",
        "Tipoff_UTC": "2026-12-23T00:00:00Z", "Stats_Observed_At": "2026-12-22T20:00:00Z",
        "Home_Team": "HOME", "Away_Team": "AWAY",
        "Home_Pace": 99.0, "Away_Pace": 97.0,
        "Home_ORtg_Recent": 115.0, "Away_ORtg_Recent": 112.0,
        "Home_DRtg_Recent": 111.0, "Away_DRtg_Recent": 113.0,
        "Home_B2B": "", "Away_B2B": "",
        "Home_Elite_Defense": "", "Away_Elite_Defense": "",
        "Home_Defensive_Anchor_Out": "", "Away_Defensive_Anchor_Out": "",
        "Home_Absent_Player_Names": "", "Away_Absent_Player_Names": "",
        "Home_Absent_Role_Notes": "", "Away_Absent_Role_Notes": "",
        "Home_Key_Rebounder_Out": "", "Away_Key_Rebounder_Out": "",
        "Home_Foul_Drawing_Defender_Out": "", "Away_Foul_Drawing_Defender_Out": "",
        "Home_Elite_Perimeter_Defender_Out": "", "Away_Elite_Perimeter_Defender_Out": "",
        "Home_3in4": "", "Away_3in4": "",
        "Home_Travel_Miles": "", "Away_Travel_Miles": "",
        "Home_Time_Zone_Shift_Hours": "", "Away_Time_Zone_Shift_Hours": "",
        "Home_Role_Absence_Pts_Impact": "", "Away_Role_Absence_Pts_Impact": "",
        "Ref_Crew": "", "Ref_Avg_Fouls": "", "League_Ref_Foul_P75": "",
        "Ref_Avg_FTA": "", "League_Ref_FTA_P75": "",
        "Home_FTA_per100_Recent": "", "Away_FTA_per100_Recent": "", "League_FTA_per100_Avg": "",
        "Injury_Observed_At": "", "Ref_Observed_At": "", "Market_Observed_At": "",
        "Divisional_Rivalry": "", "Venue": "",
        "East_to_West_Travel": "", "First_Half_Travel_Spot": "",
        "Expected_Game_Script_Pts": "", "Garbage_Time_Adjustment_Pts": "",
        "Late_Foul_Risk": "", "Late_Foul_Adjustment_Pts": "",
        "Opening_Total": "", "Current_Total": "",
        "Public_Over_Pct": "", "Public_Under_Pct": "",
        "Public_Over_Money_Pct": "", "Public_Under_Money_Pct": "",
        "Over_Odds": "", "Under_Odds": "",
    }])
