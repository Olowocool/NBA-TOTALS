# NBA Combined-Total Research Model

This branch implements the supplied six-factor totals research as a transparent Streamlit calculation tool. It replaces the prior demo/gradient-boosting interface on this branch only.

## Run

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Input

Upload one CSV row per scheduled game. Download the template from the app or use the column list below.

### Required pregame fields

| Column | Meaning |
|---|---|
| `Game_ID` | Unique game identifier |
| `Game_Date` | Scheduled game date |
| `Tipoff_UTC` | Scheduled tip-off timestamp in UTC |
| `Stats_Observed_At` | UTC timestamp when the core team-stat snapshot was observed; must be before tip-off |
| `Home_Team`, `Away_Team` | Team names |
| `Home_Pace`, `Away_Pace` | Recent pace, possessions per 48 minutes |
| `Home_ORtg_Recent`, `Away_ORtg_Recent` | Recent offensive rating, points per 100 possessions |
| `Home_DRtg_Recent`, `Away_DRtg_Recent` | Recent defensive rating allowed, points per 100 possessions |

Recent ORtg/DRtg should be calculated over the last 5–10 completed games before tip-off. Do not include the target game or any post-tip information.

### Optional context and signal fields

| Column | Meaning |
|---|---|
| `Home_B2B`, `Away_B2B` | Back-to-back status |
| `Home_Elite_Defense`, `Away_Elite_Defense` | Whether either team is an elite defensive matchup |
| `Home_Defensive_Anchor_Out`, `Away_Defensive_Anchor_Out` | Pregame defensive-anchor absence |
| `Home_Absent_Player_Names`, `Away_Absent_Player_Names` | Names of unavailable players |
| `Home_Absent_Role_Notes`, `Away_Absent_Role_Notes` | Role details for unavailable players |
| `Home_Key_Rebounder_Out`, `Away_Key_Rebounder_Out` | Key rebounder absence |
| `Home_Foul_Drawing_Defender_Out`, `Away_Foul_Drawing_Defender_Out` | Absence of defender whose role affects foul-drawing/free-throw opportunities |
| `Home_Elite_Perimeter_Defender_Out`, `Away_Elite_Perimeter_Defender_Out` | Elite perimeter-defender absence |
| `Home_Role_Absence_Pts_Impact`, `Away_Role_Absence_Pts_Impact` | Explicit estimated points added to the opponent because that team is missing role players |
| `Home_3in4`, `Away_3in4` | Third game in four nights flag |
| `Ref_Crew` | Assigned referee crew identifier/names |
| `Ref_Avg_Fouls`, `Ref_Avg_FTA` | Assigned crew's average fouls and free-throw attempts per game |
| `League_Ref_Foul_P75`, `League_Ref_FTA_P75` | League 75th-percentile thresholds for crew foul and free-throw rates |
| `Home_FTA_per100_Recent`, `Away_FTA_per100_Recent` | Each team's recent free-throw attempts per 100 possessions |
| `League_FTA_per100_Avg` | League-average free-throw attempts per 100 possessions |
| `Injury_Observed_At`, `Ref_Observed_At`, `Market_Observed_At` | UTC observation timestamps for injury, referee and market inputs; each must precede tip-off when supplied |
| `Divisional_Rivalry` | Divisional matchup flag |
| `Venue` | Venue/city; Denver and Salt Lake City trigger the altitude modifier |
| `East_to_West_Travel` | East-to-West travel flag |
| `First_Half_Travel_Spot` | First-half travel-fatigue spot flag |
| `Expected_Game_Script_Pts` | Explicit supplied game-script points adjustment |
| `Garbage_Time_Adjustment_Pts` | Explicit supplied garbage-time points adjustment |
| `Late_Foul_Risk` | Late intentional-foul risk flag |
| `Late_Foul_Adjustment_Pts` | Explicit supplied late-foul points adjustment |
| `Opening_Total`, `Current_Total` | Opening and current market totals |
| `Public_Over_Pct`, `Public_Under_Pct` | Public ticket/bet percentages, 0–100 |
| `Public_Over_Money_Pct`, `Public_Under_Money_Pct` | Public money percentages, 0–100; compared with ticket share as a separate market signal |
| `Over_Odds`, `Under_Odds` | Optional American odds used to calculate break-even probabilities and market overround |

The role-player point-impact fields are additional to the fixed defensive-anchor adjustment; do not count the same absence in both fields. Boolean inputs accept TRUE/FALSE or YES/NO. Core statistics require a UTC observation timestamp strictly before tip-off. Any supplied injury, referee or market observation timestamp is also checked against tip-off. Blank optional fields remain UNKNOWN and generate data-quality warnings.

## Implemented calculation

1. Base projected possessions = average of the two team pace values.
2. Apply supplied back-to-back and elite-defence pace reductions multiplicatively.
3. Home expected efficiency = average of home recent ORtg and away recent DRtg.
4. Away expected efficiency = average of away recent ORtg and home recent DRtg.
5. Base total = projected possessions × (home expected efficiency + away expected efficiency) / 100.
6. Apply explicit research modifiers:
   - +1.5 points to the opponent for each defensive-anchor absence.
   - Explicit role-player absence impacts are added to the opponent, with flags for key rebounders, foul-drawing defenders and elite perimeter defenders.
   - Third-game-in-four-nights status is displayed as a fatigue signal; no numeric point effect is invented.
   - +1.5 points when the crew is top-quartile for fouls or free throws and the two teams' combined recent free-throw tendency is at/above league average.
   - −1.5 points for a divisional rivalry.
   - +3 points for Denver or Salt Lake City.
   - Add separately supplied game-script, garbage-time and late-foul point estimates.
7. Display travel, first-half travel, projected margin/blowout risk, and late-foul signals. A favourite on a back-to-back receives a reduced-blowout-risk label. A 3-in-4 schedule spot is labelled an Over lean; an East-to-West first-half travel spot is labelled a first-half Over lean.
8. Detect reverse line movement from public ticket share versus opening/current total movement, and compare ticket share with money share.

Market totals, public percentages and odds are used only for market comparison, reverse-line-movement signals, break-even probabilities and overround. They are never used in the scoring projection.

## Starting assumptions

The numeric modifiers are the starting values stated in the supplied research, not validated historical coefficients. The app exposes them in the sidebar. Game-script, garbage-time and late-foul point values are not invented: they must be supplied per game if they are to affect the total. East-to-West travel is displayed as a first-half situational signal; no unprovided full-game travel point adjustment is applied.

A reverse-line-movement flag indicates that line movement contradicts the public ticket-share direction. It does not independently prove that professional/sharp bettors caused the move.

## Current implementation boundary

The app calculates from the uploaded pregame CSV. It does not yet fetch schedules, injury reports, referee assignments, travel data, public betting percentages or odds automatically. No live feed, forecast, performance result or profitability claim is fabricated. This branch is research-only; the repository default branch is not changed.
