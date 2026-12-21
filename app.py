from datetime import datetime
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st

from live_data import LiveDataError, estimate_refresh_credits, fetch_live_games
from totals_engine import project_totals, template_frame
from web_source_registry import source_status_rows

st.set_page_config(page_title="NBA Totals Research Model", page_icon="🏀", layout="wide")
st.title("NBA Combined-Total Research Model")
st.caption("Possessions × efficiency, role-aware defence, referees, fatigue, game script and reverse line movement")

with st.sidebar:
    st.header("Research parameters")
    st.caption("Unvalidated point/pace coefficients are disabled by default. Keep them at zero until historical testing supports them.")
    b2b_pct = st.number_input("Experimental B2B pace reduction (%) — default OFF", 0.0, 5.0, 0.0, 0.25)
    defense_pct = st.number_input("Experimental elite-defence pace reduction (%) — default OFF", 0.0, 5.0, 0.0, 0.25)
    anchor_pts = st.number_input("Experimental defensive-anchor impact (points) — default OFF", 0.0, 5.0, 0.0, 0.25)
    ref_pts = st.number_input("Experimental referee impact (points) — default OFF", 0.0, 5.0, 0.0, 0.25)
    rivalry_pts = st.number_input("Supplemental rivalry adjustment (points) — default OFF", -5.0, 0.0, 0.0, 0.25)
    altitude_pts = st.number_input("Experimental Denver / Salt Lake impact (points) — default OFF", 0.0, 6.0, 0.0, 0.5)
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
    "**Core calculation:** average team pace and recent efficiency create the baseline. "
    "Unvalidated numerical modifiers are OFF by default; injuries, referee, fatigue, game-script and market "
    "evidence remain visible as signals or partial inputs. Current market totals and reverse-line-movement "
    "signals never change the basketball scoring projection."
)

tab_model, tab_method, tab_inputs = st.tabs(["Predictions", "Calculation & signals", "Live data & CSV"])

with tab_inputs:
    st.subheader("Public-web source approval status")
    source_rows = pd.DataFrame(source_status_rows())
    st.dataframe(
        source_rows[["factor", "name", "status", "automated_fetch_enabled", "licence_note", "url"]],
        use_container_width=True,
        hide_index=True,
    )
    st.caption(
        "Public-web retrieval is fail-closed. No source is automatically fetched until its terms "
        "and permitted use are cleared and the registry explicitly enables it."
    )
    st.divider()
    st.subheader("Fetch a live NBA slate")
    st.write(
        "The public-web registry is currently in evaluation mode; no external public-web feed is approved for automated betting-model ingestion. "
        "The separate live adapter still uses DunkAPI and, when configured, The Odds API and SportQuanta. "
        "Those paid requests now require a separate unchecked-by-default authorization for each fetch. "
        "No background polling is performed."
    )
    live_date = st.date_input("NBA game date (US Eastern)", value=datetime.now(ZoneInfo("America/New_York")).date(), key="live_game_date")
    st.caption(
        "Estimated DunkAPI usage: 14 credits + 5 credits per scheduled game "
        "(schedule 2, injuries 2, team stats 5, travel 5, officials 5 per game). "
        "The DunkAPI odds request has been removed; The Odds API is queried only when ODDS_API_KEY is configured. "
        "No provider request is made until you press Fetch."
    )
    authorize_paid_fetch = st.checkbox(
        "I explicitly authorize paid provider requests for this slate (DunkAPI credits, and any configured Odds API / SportQuanta usage).",
        value=False,
        key="authorize_paid_provider_fetch",
    )
    if st.button("Fetch live NBA slate", type="primary"):
        if not authorize_paid_fetch:
            st.warning(
                "No request was sent. The current live adapter uses paid providers. "
                "Tick the authorization box first, or upload a CSV instead."
            )
        else:
            try:
                live_frame, live_meta = fetch_live_games(live_date)
                st.session_state["live_games"] = live_frame
                st.session_state["live_meta"] = live_meta
                st.success(
                    f"Fetched {live_meta['games_returned']} scheduled games. "
                    f"Estimated DunkAPI request cost: {live_meta['estimated_credits']} credits. "
                    f"The Odds API requests used: {live_meta.get('odds_api', {}).get('requests_used', 'not reported')}."
                )
            except LiveDataError as exc:
                st.error(str(exc))
            except Exception as exc:
                st.error(f"Live fetch failed: {exc}")

    if "live_games" in st.session_state:
        live_meta = st.session_state.get("live_meta", {})
        st.caption(
            f"Source: {live_meta.get('provider', 'DunkAPI')} · "
            f"Fetched: {live_meta.get('fetched_at_utc', 'unknown')} · "
            f"Reported credits used: {live_meta.get('credits_used_reported', 'not supplied')} · "
            f"Credits remaining: {live_meta.get('credits_remaining', 'not supplied')}"
        )
        st.dataframe(st.session_state["live_games"], use_container_width=True, hide_index=True)
        odds_meta = live_meta.get("odds_api", {})
        if odds_meta:
            st.caption(
                f"Odds source: The Odds API · games with totals: {odds_meta.get('games_with_totals', 0)} · "
                f"requests remaining: {odds_meta.get('requests_remaining', 'not reported')}"
            )
        for feed, error in live_meta.get("feed_errors", {}).items():
            st.warning(f"{feed} feed did not return data: {error}")
        for season, error in live_meta.get("referee_feed_errors", {}).items():
            st.warning(f"SportQuanta referee history for season {season} unavailable: {error}")
        for item in live_meta.get("unavailable_inputs", []):
            st.warning(item)

    st.divider()
    st.subheader("CSV input / export template")
    st.write(
        "You can also upload one row per scheduled game. Include the UTC tip-off time and the "
        "UTC timestamp of the statistics snapshot. Recent offensive and defensive ratings should "
        "be calculated from completed games before tip-off. Pace is possessions per 48 minutes."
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
        "All observation timestamps must be UTC and strictly before tip-off. Boolean fields accept "
        "TRUE/FALSE or YES/NO. Leave unavailable fields blank; they remain UNKNOWN/incomplete."
    )
    upload = st.file_uploader("Upload scheduled games CSV (overrides fetched slate)", type=["csv"], key="games_csv")

with tab_method:
    st.subheader("How the total is calculated")
    st.latex(r"P_0=\frac{Pace_H+Pace_A}{2}")
    st.latex(r"P_1=P_0(1-r_{elite}/100),\quad P_{projected}=P_1(1-r_{B2B}/100)")
    st.latex(r"ORtg_H^*=\frac{ORtg_H+DRtg_A}{2},\quad ORtg_A^*=\frac{ORtg_A+DRtg_H}{2}")
    st.latex(r"T_{base}=P_1\times\frac{ORtg_H^*+ORtg_A^*}{100}")
    st.latex(r"T_{final}=T_{base}+I_{B2B}+I_{anchor}+I_{roles}+I_{ref}+I_{altitude}+I_{script}+I_{garbage}+I_{latefoul}+I_{rivalry}")
    st.markdown(
        "- **Pace:** average team pace, reduced for supplied back-to-back and elite-defence flags.\n"
        "- **Efficiency:** recent offensive rating is paired with the opponent's recent defensive rating.\n"
        "- **Player availability:** live injury names/statuses are imported. Role classifications and point impacts remain UNKNOWN until supported by role-level evidence; no player impact is guessed from a name.\n"
        "- **Referees:** live crew assignments are imported. SportQuanta per-official season foul/FTA rates are matched and averaged as an explicitly labelled proxy, not a game-level crew average, when the token is configured.\n"
        "- **Altitude:** Denver/Salt Lake venues trigger the configured Factor 4 altitude adjustment.\n"
        "- **Fatigue / travel:** back-to-back pace effect is a separate Factor 4 point adjustment; 3-in-4, travel distance and time-zone signals are shown without unvalidated point coefficients.\n"
        "- **Supplemental rivalry:** divisional matchups receive a separately disclosed research adjustment; this is outside the six requested factors.\n"        "- **Game script / garbage time / late fouling:** remain UNKNOWN unless explicit supported inputs are supplied."
    )
    st.info(
        "SportQuanta referee data is per-official season history. The displayed assigned-official average is a proxy, not a game-level historical crew average. The 75th-percentile cutoffs are calculated across the returned officials for that season."
    )
    st.subheader("Reverse line movement")
    st.write(
        "The Odds API supplies current totals and prices, not a verified opening total or public ticket "
        "and money percentages. Therefore true reverse line movement remains UNKNOWN; the app "
        "will not infer it from current lines alone."
    )
    st.subheader("Odds and vig")
    st.write(
        "When American Over and Under odds are supplied, the app calculates each side's "
        "break-even probability and the combined market overround. Odds remain evaluation-only."
    )
    st.warning(
        "The numeric modifiers are the starting assumptions in the supplied research, not "
        "historically validated coefficients. Missing inputs are not imputed. Do not duplicate "
        "the same player absence in both the defensive-anchor and role-player point adjustments."
    )

with tab_model:
    games = None
    source_label = None
    if upload is not None:
        try:
            games = pd.read_csv(upload)
            source_label = "Uploaded CSV"
        except Exception as exc:
            st.error(f"Could not read uploaded CSV: {exc}")
    elif "live_games" in st.session_state:
        games = st.session_state["live_games"].copy()
        source_label = "Fetched DunkAPI slate"

    if games is None:
        st.info("Fetch a live NBA slate or upload a scheduled-games CSV in the Live data & CSV tab.")
    else:
        st.caption(f"Input source: {source_label}")
        required = [
            "Game_ID", "Game_Date", "Tipoff_UTC", "Stats_Observed_At", "Home_Team", "Away_Team",
            "Home_Pace", "Away_Pace", "Home_ORtg_Recent", "Away_ORtg_Recent",
            "Home_DRtg_Recent", "Away_DRtg_Recent",
        ]
        complete_mask = games[required].notna().all(axis=1)
        if not complete_mask.all():
            incomplete = games.loc[~complete_mask, ["Game_ID", "Home_Team", "Away_Team"]].copy()
            incomplete["Missing_Required_Inputs"] = games.loc[~complete_mask, required].isna().apply(
                lambda row: ", ".join(row.index[row].tolist()), axis=1
            )
            st.warning("Some games do not have all six required pace/efficiency inputs. They are not forecast.")
            st.dataframe(incomplete, use_container_width=True, hide_index=True)
        valid_games = games.loc[complete_mask].copy()
        if valid_games.empty:
            st.error("No game has a complete set of required pregame pace and efficiency inputs.")
        else:
            try:
                result = project_totals(valid_games, settings)
                st.subheader("Combined-total projections")
                display_cols = [
                    "Game_Date", "Tipoff_UTC", "Away_Team", "Home_Team", "Projected_Possessions",
                    "Baseline_Total", "Total_Adjustment", "Projected_Total",
                    "Current_Total", "Odds_API_Bookmaker_Count", "Model_Market_Difference", "Market_Lean",
                    "Over_Breakeven_Pct", "Under_Breakeven_Pct", "Market_Overround_Pct",
                ]
                st.dataframe(result[display_cols].round(2), use_container_width=True, hide_index=True)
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
                    "Ref_Avg_Fouls", "Ref_Avg_FTA", "Ref_Official_Count", "Ref_Officials_Matched",
                    "Ref_Officials_Unmatched", "Ref_Stats_Games_Min", "Ref_Stats_Season",
                    "Ref_Stats_Method", "Home_FTA_per100_Recent",
                    "Away_FTA_per100_Recent", "League_FTA_per100_Avg",
                    "Stats_Observed_At", "Injury_Observed_At", "Ref_Observed_At", "Market_Observed_At",
                    "Odds_API_Bookmakers", "Odds_API_Event_ID",
                ]
                st.dataframe(result[provenance_cols], use_container_width=True, hide_index=True)
                st.subheader("Six-factor audit — inputs, status and points")
                st.caption(
                    "Factor 1 is the pace/efficiency baseline before the separate back-to-back pace effect. "
                    "Factor 4 shows the B2B pace and altitude effects in points. Divisional rivalry is shown separately as a supplemental context adjustment because it is not one of the six requested factors. Factor 6 is market-only and always contributes "
                    "zero points to the scoring projection. INCOMPLETE means required evidence is missing; it does "
                    "not mean the factor was measured and found to have no effect."
                )
                factor_cols = [
                    "Game_ID",
                    "Factor_1_Status", "Factor_1_Inputs", "Factor_1_Points_Contribution",
                    "Factor_2_Status", "Factor_2_Inputs", "Factor_2_Points_Adjustment",
                    "Factor_3_Status", "Factor_3_Inputs", "Factor_3_Points_Adjustment",
                    "Factor_4_Status", "Factor_4_Inputs", "Factor_4_Points_Adjustment",
                    "Factor_5_Status", "Factor_5_Inputs", "Factor_5_Points_Adjustment",
                    "Factor_6_Status", "Factor_6_Inputs", "Factor_6_Points_Adjustment",
                    "Unadjusted_Base_Total", "Fatigue_Pace_Points_Adjustment",
                    "Baseline_Total", "Total_Adjustment", "Projected_Total",
                    "Supplemental_Rivalry_Adjustment", "Factor_Reconciliation_Total",
                ]
                st.dataframe(result[factor_cols].round(3), use_container_width=True, hide_index=True)
                st.caption(
                    "Reconciliation check: Unadjusted_Base_Total + Factors 2–6 + the separately disclosed rivalry context adjustment = "
                    "Factor_Reconciliation_Total, which should equal Projected_Total. "
                    "A Factor 6 adjustment of 0.00 is intentional: market information is not allowed "
                    "to change the model's basketball score estimate."
                )
                st.subheader("Situational and market signals")
                signal_cols = [
                    "Game_ID", "Projected_Margin", "Blowout_Risk", "Three_Games_In_Four_Nights",
                    "Fatigue_Over_Lean", "Late_Foul_Risk", "Travel_Signal",
                    "First_Half_Travel_Signal", "First_Half_Travel_Lean", "Public_Side",
                    "Reverse_Line_Movement", "Money_Share_Confirmation", "Data_Quality_Warnings",
                ]
                st.dataframe(result[signal_cols], use_container_width=True, hide_index=True)
                st.caption(
                    "A positive Model_Market_Difference means the model is above the current total; "
                    "a negative value means it is below. This comparison is not a validated betting edge."
                )
            except Exception as exc:
                st.error(f"Could not calculate projections: {exc}")

st.divider()
st.caption("Research implementation only. No live data is fabricated, and missing values are not silently imputed.")
