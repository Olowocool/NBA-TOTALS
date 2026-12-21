import pathlib
import sys

import pandas as pd
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from totals_engine import project_totals


def base_game(**updates):
    row = {
        "Game_ID": "G1", "Game_Date": "2026-12-22",
        "Tipoff_UTC": "2026-12-23T00:00:00Z", "Stats_Observed_At": "2026-12-22T20:00:00Z",
        "Home_Team": "HOME", "Away_Team": "AWAY",
        "Home_Pace": 99.0, "Away_Pace": 97.0,
        "Home_ORtg_Recent": 115.0, "Away_ORtg_Recent": 112.0,
        "Home_DRtg_Recent": 111.0, "Away_DRtg_Recent": 113.0,
    }
    row.update(updates)
    return pd.DataFrame([row])


def test_base_total_is_possessions_times_combined_efficiency():
    result = project_totals(base_game())
    expected = 98.0 * ((115.0 + 113.0) / 2 + (112.0 + 111.0) / 2) / 100
    assert result.loc[0, "Projected_Possessions"] == pytest.approx(98.0)
    assert result.loc[0, "Baseline_Total"] == pytest.approx(expected)
    assert result.loc[0, "Projected_Total"] == pytest.approx(expected)


def test_pregame_modifiers_are_visible_and_additive_after_baseline():
    game = base_game(
        Home_B2B="TRUE", Home_Elite_Defense="FALSE",
        Home_Defensive_Anchor_Out="TRUE", Away_Defensive_Anchor_Out="FALSE",
        Ref_Avg_Fouls=22, League_Ref_Foul_P75=20,
        Ref_Avg_FTA=44, League_Ref_FTA_P75=42,
        Home_FTA_per100_Recent=25, Away_FTA_per100_Recent=24, League_FTA_per100_Avg=22,
        Divisional_Rivalry="TRUE", Venue="Denver",
        Expected_Game_Script_Pts=0.5,
        Garbage_Time_Adjustment_Pts=0.75,
        Late_Foul_Risk="TRUE", Late_Foul_Adjustment_Pts=0.25,
    )
    result = project_totals(game, settings={
        "b2b_pace_reduction_pct": 1.5,
        "anchor_out_points": 1.5,
        "referee_top_quartile_points": 1.5,
        "rivalry_points": -1.5,
        "altitude_points": 3.0,
    })
    expected_pace = 98.0 * (1 - 0.015)
    assert result.loc[0, "Projected_Possessions"] == pytest.approx(expected_pace)
    assert result.loc[0, "Defensive_Anchor_Adjustment"] == pytest.approx(1.5)
    assert result.loc[0, "Away_Context_Points_Adjustment"] == pytest.approx(1.5)
    assert result.loc[0, "Referee_Adjustment"] == pytest.approx(1.5)
    assert result.loc[0, "Rivalry_Adjustment"] == pytest.approx(-1.5)
    assert result.loc[0, "Altitude_Adjustment"] == pytest.approx(3.0)
    assert result.loc[0, "Game_Script_Adjustment"] == pytest.approx(0.5)
    assert result.loc[0, "Garbage_Time_Adjustment"] == pytest.approx(0.75)
    assert result.loc[0, "Late_Foul_Adjustment"] == pytest.approx(0.25)


def test_reverse_line_movement_is_separate_from_projection():
    game = base_game(
        Opening_Total=228.5, Current_Total=226.5,
        Public_Over_Pct=80, Public_Under_Pct=20,
    )
    result = project_totals(game)
    assert result.loc[0, "Reverse_Line_Movement"] == "UNDER (reverse line movement)"
    assert result.loc[0, "Projected_Total"] == pytest.approx(
        project_totals(base_game()).loc[0, "Projected_Total"]
    )


def test_missing_optional_data_is_reported_not_assumed():
    result = project_totals(base_game())
    warnings = result.loc[0, "Data_Quality_Warnings"]
    assert "B2B status incomplete" in warnings
    assert "referee crew and team free-throw tendency data incomplete" in warnings
    assert "RLM data incomplete" in warnings


def test_duplicate_game_ids_are_rejected():
    games = pd.concat([base_game(), base_game()], ignore_index=True)
    with pytest.raises(ValueError, match="unique"):
        project_totals(games)


def test_invalid_pace_is_rejected():
    with pytest.raises(ValueError, match="positive numbers"):
        project_totals(base_game(Home_Pace=0))

def test_role_player_impact_and_three_in_four_are_reported():
    game = base_game(
        Home_Key_Rebounder_Out="TRUE",
        Home_Foul_Drawing_Defender_Out="TRUE",
        Home_Elite_Perimeter_Defender_Out="FALSE",
        Home_Role_Absence_Pts_Impact=1.25,
        Home_3in4="TRUE", Away_3in4="FALSE",
    )
    result = project_totals(game)
    assert result.loc[0, "Role_Player_Absence_Adjustment"] == pytest.approx(1.25)
    assert result.loc[0, "Away_Context_Points_Adjustment"] == pytest.approx(1.25)
    assert result.loc[0, "Three_Games_In_Four_Nights"] == "3 GAMES IN 4 NIGHTS: HOME"


def test_money_share_is_reported_separately_from_ticket_share():
    game = base_game(
        Opening_Total=228.5, Current_Total=226.5,
        Public_Over_Pct=80, Public_Under_Pct=20,
        Public_Over_Money_Pct=40, Public_Under_Money_Pct=60,
    )
    result = project_totals(game)
    assert result.loc[0, "Reverse_Line_Movement"] == "UNDER (reverse line movement)"
    assert result.loc[0, "Money_Share_Confirmation"] == "UNDER money share exceeds OVER money share"

def test_american_odds_break_even_and_overround():
    result = project_totals(base_game(Over_Odds=-110, Under_Odds=-110))
    assert result.loc[0, "Over_Breakeven_Pct"] == pytest.approx(52.38095238)
    assert result.loc[0, "Under_Breakeven_Pct"] == pytest.approx(52.38095238)
    assert result.loc[0, "Market_Overround_Pct"] == pytest.approx(4.76190476)

def test_three_in_four_and_east_to_west_emit_over_leans():
    game = base_game(
        Home_3in4="TRUE", Away_3in4="FALSE",
        East_to_West_Travel="TRUE", First_Half_Travel_Spot="TRUE",
    )
    result = project_totals(game)
    assert result.loc[0, "Fatigue_Over_Lean"] == "OVER LEAN: 3 GAMES IN 4 NIGHTS"
    assert result.loc[0, "First_Half_Travel_Lean"] == "1H OVER LEAN: EAST-TO-WEST TRAVEL SPOT"

def test_post_tip_stats_timestamp_is_rejected():
    with pytest.raises(ValueError, match="strictly before Tipoff_UTC"):
        project_totals(base_game(Stats_Observed_At="2026-12-23T00:00:00Z"))


def test_injury_and_referee_timestamps_are_preserved():
    result = project_totals(base_game(
        Home_Absent_Player_Names="Backup Center",
        Home_Key_Rebounder_Out="TRUE",
        Home_Role_Absence_Pts_Impact=1.0,
        Injury_Observed_At="2026-12-22T22:00:00Z",
        Ref_Crew="Crew A",
        Ref_Avg_Fouls=22,
        League_Ref_Foul_P75=20,
        Ref_Avg_FTA=44, League_Ref_FTA_P75=42,
        Home_FTA_per100_Recent=25, Away_FTA_per100_Recent=24, League_FTA_per100_Avg=22,
        Ref_Observed_At="2026-12-22T22:30:00Z",
    ))
    assert result.loc[0, "Home_Absent_Player_Names"] == "Backup Center"
    assert result.loc[0, "Ref_Crew"] == "Crew A"
    assert "injury observation timestamp missing" not in result.loc[0, "Data_Quality_Warnings"]
    assert "referee observation timestamp missing" not in result.loc[0, "Data_Quality_Warnings"]

def test_b2b_favourite_reduces_blowout_risk_signal():
    game = base_game(
        Home_ORtg_Recent=130, Away_DRtg_Recent=130,
        Away_ORtg_Recent=90, Home_DRtg_Recent=90,
        Home_B2B="TRUE", Away_B2B="FALSE",
    )
    result = project_totals(game)
    assert result.loc[0, "Blowout_Risk"] == "REDUCED: HOME FAVOURITE ON B2B"

def test_first_half_travel_lean_requires_east_to_west_direction():
    result = project_totals(base_game(
        East_to_West_Travel="FALSE",
        First_Half_Travel_Spot="TRUE",
    ))
    assert result.loc[0, "First_Half_Travel_Lean"] == "1H TRAVEL SPOT; EAST-TO-WEST NOT CONFIRMED"


def test_six_factor_audit_marks_missing_inputs_unknown_not_zero():
    result = project_totals(base_game())
    row = result.iloc[0]
    assert row["Factor_1_Status"] == "CALCULATED"
    assert row["Factor_2_Status"] == "INCOMPLETE"
    assert row["Factor_3_Status"] == "INCOMPLETE"
    assert row["Factor_4_Status"] == "INCOMPLETE"
    assert row["Factor_5_Status"] == "INCOMPLETE"
    assert row["Factor_6_Status"] == "INCOMPLETE"
    assert row["Factor_6_Points_Adjustment"] == 0.0
    assert row["Factor_6_Signal_Only"] == True


def test_six_factor_audit_reconciles_every_known_contribution():
    game = base_game(
        Home_B2B="TRUE", Away_B2B="FALSE",
        Home_Elite_Defense="FALSE", Away_Elite_Defense="FALSE",
        Home_Defensive_Anchor_Out="FALSE", Away_Defensive_Anchor_Out="FALSE",
        Home_Key_Rebounder_Out="FALSE", Away_Key_Rebounder_Out="FALSE",
        Home_Foul_Drawing_Defender_Out="FALSE", Away_Foul_Drawing_Defender_Out="FALSE",
        Home_Elite_Perimeter_Defender_Out="FALSE", Away_Elite_Perimeter_Defender_Out="FALSE",
        Home_3in4="FALSE", Away_3in4="FALSE",
        Ref_Crew="Crew A", Ref_Avg_Fouls=22, League_Ref_Foul_P75=20,
        Ref_Avg_FTA=44, League_Ref_FTA_P75=42,
        Home_FTA_per100_Recent=25, Away_FTA_per100_Recent=24, League_FTA_per100_Avg=22,
        Divisional_Rivalry="TRUE", Venue="Denver",
        East_to_West_Travel="FALSE", First_Half_Travel_Spot="FALSE",
        Expected_Game_Script_Pts=0.0, Garbage_Time_Adjustment_Pts=0.0,
        Late_Foul_Risk="FALSE",
        Opening_Total=225.0, Current_Total=224.0,
        Public_Over_Pct=80, Public_Under_Pct=20,
        Public_Over_Money_Pct=45, Public_Under_Money_Pct=55,
    )
    row = project_totals(game, settings={
        "b2b_pace_reduction_pct": 1.5,
        "altitude_points": 3.0,
        "referee_top_quartile_points": 1.5,
        "rivalry_points": -1.5,
    }).iloc[0]
    assert row["Factor_2_Status"] == "COMPLETE"
    assert row["Factor_3_Status"] == "PARTIAL"
    assert row["Factor_4_Status"] == "PARTIAL"
    assert row["Factor_5_Status"] == "PARTIAL"
    assert row["Factor_6_Status"] == "PARTIAL"
    assert row["Fatigue_Pace_Points_Adjustment"] < 0
    assert row["Factor_4_Points_Adjustment"] == pytest.approx(row["Fatigue_Pace_Points_Adjustment"] + 3.0)
    assert row["Factor_3_Points_Adjustment"] == pytest.approx(1.5)
    assert row["Factor_6_Points_Adjustment"] == 0.0
    assert row["Supplemental_Rivalry_Adjustment"] == pytest.approx(-1.5)
    assert row["Factor_Reconciliation_Total"] == pytest.approx(row["Projected_Total"])


def test_unvalidated_coefficients_are_disabled_by_default():
    result = project_totals(base_game(
        Home_B2B="TRUE", Away_B2B="FALSE",
        Home_Elite_Defense="TRUE", Away_Elite_Defense="FALSE",
        Home_Defensive_Anchor_Out="TRUE", Away_Defensive_Anchor_Out="FALSE",
        Ref_Avg_Fouls=22, League_Ref_Foul_P75=20,
        Ref_Avg_FTA=44, League_Ref_FTA_P75=42,
        Home_FTA_per100_Recent=25, Away_FTA_per100_Recent=24, League_FTA_per100_Avg=22,
        Venue="Denver", Divisional_Rivalry="TRUE",
    )).iloc[0]
    assert result["Projected_Possessions"] == pytest.approx(98.0)
    assert result["Defensive_Anchor_Adjustment"] == 0.0
    assert result["Referee_Adjustment"] == 0.0
    assert result["Altitude_Adjustment"] == 0.0
    assert result["Rivalry_Adjustment"] == 0.0
