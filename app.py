import pandas as pd
import streamlit as st

from totals_engine import project_totals, template_frame

st.set_page_config(page_title="NBA Totals Research Model", page_icon="🏀", layout="wide")
st.title("NBA Combined-Total Research Model")
st.caption("Possessions × efficiency, role-aware defence, referees, fatigue, game script and reverse line movement")

with st.sidebar:
    st.header("Research parameters")
    b2b_pct = st.number_input("Pace reduction: back-to-back (%)", 0.0, 5.0, 1.5, 0.25)
    defense_pct = st.number_input("Pace reduction: elite defence (%)", 0.0, 5.0, 1.0, 0.25)
    anchor_pts = st.number_input("Points added per opposing defensive anchor absence", 0.0, 5.0, 1.5, 0.25)
    ref_pts = st.number_input("Points added for top-quartile referee crew", 0.0, 5.0, 1.5, 0.25)
    rivalry_pts = st.number_input("Divisional-rivalry adjustment (points)", -5.0, 0.0, -1.5, 0.25)
    altitude_pts = st.number_input("Denver / Salt Lake altitude adjustment (points)", 0.0, 6.0, 3.0, 0.5)
    public_pct = st.number_input("Public-bet share threshold for RLM (%)", 50.0, 100.0, 75.0, 1.0)
    blowout_margin = st.number_input("High blowout-risk margin threshold", 8.0, 30.0, 15.0, 1.0)

settings = {
    "b2b_pace_reduction_pct": b2b_pct,
    "elite_defense_pace_reduction_pct": defense_pct,
    "anchor_out_points": anchor_pts,
    "referee_top_quartile_points": ref_pts,
    "rivalry_points": rivalry_pts,
    "altitude_points": altitude_pts,
    "rlm_public_threshold_pct": public_pct,
    "blowout_margin_threshold": blowout_margin,
}

st.markdown(
    "**Core calculation:** projected possessions × projected home/away points per possession, "
    "then the listed game-context adjustments. Market totals and line movement are kept outside "
    "the scoring calculation and are used only for comparison/signals."
)

tab_model, tab_method, tab_inputs = st.tabs(["Predictions", "Calculation & signals", "Input format"])

with tab_inputs:
    st.subheader("Game input file")
    st.write(
        "Upload one row per scheduled game. Include the UTC tip-off time and the UTC timestamp of the statistics snapshot. Recent offensive and defensive ratings should be "
        "calculated from the last 5–10 completed games before tip-off. Pace is possessions per 48 minutes."
    )
    template = template_frame()
    st.download_button(
        "Download game-input CSV template",
        template.to_csv(index=False).encode("utf-8"),
        file_name="nba_totals_game_input_template.csv",
        mime="text/csv",
    )
    st.dataframe(template, use_container_width=True)
    st.caption(
        "All observation timestamps must be UTC and strictly before tip-off. Boolean fields accept TRUE/FALSE or YES/NO. Leave unavailable fields blank; they will be "
        "reported as UNKNOWN/incomplete rather than assumed. Do not enter post-tip information."
    )
    st.subheader("Upload scheduled games")
    upload = st.file_uploader("Scheduled games CSV", type=["csv"], key="games_csv")

with tab_method:
    st.subheader("How the total is calculated")
    st.latex(r"P_{base}=\frac{Pace_H+Pace_A}{2}")
    st.latex(r"P_{projected}=P_{base}\prod_j(1-r_j/100)")
    st.latex(r"ORtg_H^*=\frac{ORtg_H+DRtg_A}{2},\quad ORtg_A^*=\frac{ORtg_A+DRtg_H}{2}")
    st.latex(r"T_{base}=P_{projected}\times\frac{ORtg_H^*+ORtg_A^*}{100}")
    st.latex(r"T_{final}=T_{base}+I_{anchor}+I_{roles}+I_{ref}+I_{rivalry}+I_{altitude}+I_{script}+I_{garbage}+I_{latefoul}")
    st.markdown(
        "- **Pace:** average team pace, reduced for supplied back-to-back and elite-defence flags.\n"
        "- **Efficiency:** recent offensive rating is paired with the opponent's recent defensive rating.\n"
        "- **Player availability:** captures defensive anchors, key rebounders, foul-drawing defenders and elite perimeter defenders. The role-absence point impact is supplied separately and added to the opponent; it is not guessed from a player name alone.\n"
        "- **Referees:** checks crew foul and free-throw rates against league 75th-percentile thresholds, then cross-references both teams' recent free-throw attempt rates against the league average before applying the adjustment.\n"
        "- **Rivalry / altitude:** applies the configured divisional and Denver/Salt Lake adjustments.\n"
        "- **Game script / garbage time / late fouling:** accepts separate, explicitly supplied points adjustments; it does not invent one. Projected margin flags potential blowout risk; a favourite on a back-to-back receives a reduced-blowout-risk label. Late-foul risk is separately displayed.\n"
        "- **Fatigue / travel:** displays back-to-back, 3-games-in-4-nights, East-to-West and first-half travel signals. No unsupported full-game travel point adjustment is assumed."
    )
    st.subheader("Reverse line movement")
    st.write(
        "If at least the configured public share is on the Over while the total falls, the model flags "
        "reverse movement toward the Under; the inverse applies when public share is on the Under and "
        "the total rises. This is a market signal, not proof of who placed the money. Market data never "
        "changes the model's projected total."
    )
    st.subheader("Odds and vig")
    st.write("When American Over and Under odds are supplied, the app calculates each side's break-even probability and the combined market overround. Odds remain evaluation-only and do not enter the total projection.")
    st.subheader("Interpretation")
    st.warning(
        "The point modifiers are the explicit starting assumptions in the supplied research, not "
        "historically validated coefficients. A forecast with missing inputs carries data-quality warnings. Do not duplicate the same player absence in both the defensive-anchor and role-player point adjustments."
    )

with tab_model:
    if upload is None:
        st.info("Upload the scheduled-games CSV in the Input format tab to calculate projections.")
    else:
        try:
            games = pd.read_csv(upload)
            result = project_totals(games, settings)
            st.subheader("Combined-total projections")
            display_cols = [
                "Game_Date", "Tipoff_UTC", "Away_Team", "Home_Team", "Projected_Possessions",
                "Baseline_Total", "Total_Adjustment", "Projected_Total",
                "Current_Total", "Model_Market_Difference", "Market_Lean",
                "Over_Breakeven_Pct", "Under_Breakeven_Pct", "Market_Overround_Pct",
            ]
            st.dataframe(
                result[display_cols].round(2),
                use_container_width=True,
                hide_index=True,
            )
            st.download_button(
                "Download projections CSV",
                result.to_csv(index=False).encode("utf-8"),
                file_name="nba_totals_projections.csv",
                mime="text/csv",
            )
            st.subheader("Player availability and source timestamps")
            provenance_cols = [
                "Game_ID", "Home_Absent_Player_Names", "Home_Absent_Role_Notes",
                "Away_Absent_Player_Names", "Away_Absent_Role_Notes", "Ref_Crew",
                "Ref_Avg_Fouls", "Ref_Avg_FTA", "Home_FTA_per100_Recent",
                "Away_FTA_per100_Recent", "League_FTA_per100_Avg",
                "Stats_Observed_At", "Injury_Observed_At", "Ref_Observed_At", "Market_Observed_At",
            ]
            st.dataframe(result[provenance_cols], use_container_width=True, hide_index=True)
            st.subheader("Factor-by-factor calculation")
            factor_cols = [
                "Game_ID", "Pace_Base", "Pace_Adjustment_Pct", "Projected_Possessions",
                "Home_Projected_Efficiency", "Away_Projected_Efficiency",
                "Home_Base_Points", "Away_Base_Points", "Home_Context_Points_Adjustment",
                "Away_Context_Points_Adjustment", "Baseline_Total",
                "Defensive_Anchor_Adjustment", "Referee_Adjustment",
                "Rivalry_Adjustment", "Altitude_Adjustment", "Game_Script_Adjustment",
                "Role_Player_Absence_Adjustment", "Garbage_Time_Adjustment", "Late_Foul_Adjustment", "Total_Adjustment", "Projected_Total",
            ]
            st.dataframe(result[factor_cols].round(3), use_container_width=True, hide_index=True)
            st.subheader("Situational and market signals")
            signal_cols = [
                "Game_ID", "Projected_Margin", "Blowout_Risk", "Three_Games_In_Four_Nights",
                "Fatigue_Over_Lean", "Late_Foul_Risk",
                "Travel_Signal", "First_Half_Travel_Signal", "First_Half_Travel_Lean", "Public_Side",
                "Reverse_Line_Movement", "Money_Share_Confirmation", "Data_Quality_Warnings",
            ]
            st.dataframe(result[signal_cols], use_container_width=True, hide_index=True)
            st.caption(
                "A positive Model_Market_Difference means the model is above the current total; "
                "a negative value means it is below. This is a comparison, not a validated betting edge."
            )
        except Exception as exc:
            st.error(f"Could not calculate projections: {exc}")

st.divider()
st.caption("Research implementation only. No live data is fabricated, and missing values are not silently imputed.")
