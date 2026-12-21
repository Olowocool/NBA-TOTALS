# NBA Combined-Total Research Model

This research branch implements the supplied six-factor NBA totals research as a transparent Streamlit calculation tool. It is isolated from the repository's default branch.

## Run

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Live data connection

The app has an on-demand DunkAPI REST integration. It does not poll in the background. A user must press **Fetch live NBA slate** for a selected NBA date before the app makes provider requests.

Configure `DUNKAPI_API_KEY` and `ODDS_API_KEY` as private environment variables in the research deployment. The Odds API key is not copied from another service automatically. Do not place the key in source code, a CSV, or a committed `.env` file.

For referee history, configure `SPORTQUANTA_API_TOKEN` as a separate private environment variable. The token must belong to a SportQuanta workspace with the paid NBA stats entitlement. The app makes one referee-history request per NBA season represented in the fetched slate (not one request per game).

The live fetch uses paid providers and is separate from the public-web candidate registry. The app now requires an unchecked-by-default confirmation before any live provider requests can run. This confirmation covers DunkAPI credits and any configured Odds API / SportQuanta usage. No provider requests occur from the app unless the user checks that authorization and presses Fetch. The public-web registry itself currently has no APPROVED source and performs no fetches.\n\nThe live fetch currently imports:

| Research input | Live source / treatment |
|---|---|
| Schedule | DunkAPI `get_schedule`: game ID, teams, date, UTC tip-off, venue |
| Pace and efficiency | DunkAPI `get_team_stats`: each team's last 10 completed games before the selected date |
| Injuries | DunkAPI `get_injuries`: current official status and player names reported out/doubtful/inactive |
| Referee assignment | DunkAPI `get_officials`: assigned crew names per scheduled game |
| Referee historical rates | SportQuanta `/v1/nba/referees?season=...`: individual officials’ season fouls/game and FTA/game, plus league comparisons |
| Travel and fatigue | DunkAPI `get_rest_and_travel`: rest, back-to-back, 3-in-4, distance and time-zone movement where present; distance alone is not used to infer a first-half disadvantage |
| Market totals | The Odds API current NBA featured totals market: median current total across returned US bookmakers, Over/Under prices at the median line, bookmaker count/names and source timestamp |

The DunkAPI refresh estimate is now 14 credits plus 5 credits per scheduled game: schedule (2), injuries (2), team stats (5), travel (5), and one referee-assignment lookup per game (5 each). The paid DunkAPI daily-odds call has been removed. Current totals are requested from The Odds API only when `ODDS_API_KEY` is configured. Its reported request usage/balance is displayed when returned. No API requests occur until the user checks the paid-provider authorization box and presses the fetch button.

### Inputs not yet connected

These remain explicitly UNKNOWN and are not fabricated:

- Public ticket/bet percentages and money percentages. The Odds API supplies bookmaker prices/lines, not public ticket or handle shares, so a genuine public-share reverse-line-movement signal cannot yet be calculated. The current endpoint also does not provide a verified opening total; the app leaves the opener blank rather than inferring it.
- Game-level historical foul and free-throw tendencies for the assigned referee crew. SportQuanta returns per-official season aggregates, not historical crew-combination game aggregates. The app matches the assigned officials by name, averages their individual rates, and compares that proxy with the 75th percentile across all returned officials. The UI and exported fields label this as an individual-rate proxy; unmatched names and minimum official sample size are exposed. This is not a true crew-specific game average, so Factor 3 cannot be marked COMPLETE on this source alone.
- Player role classifications and quantified point impacts. Injury names/statuses are imported; no role or points impact is guessed from a name.
- Game-script, garbage-time and late-foul point adjustments. These remain blank unless explicitly supplied.

The live integration therefore populates the supported schedule, recent team-stat, injury, referee-assignment, referee-history proxy (when entitled), travel and market-total fields; it does not claim that all six research factors are fully sourced yet.

## Public-web collection policy

The research branch now has a fail-closed source registry in `web_source_registry.py`. It records each candidate's factor, source URL, licence/terms assessment, freshness target and approval status. A source cannot be fetched through the registry unless its status is explicitly `APPROVED` and automated fetching is enabled. Current candidates are deliberately disabled:

- SportsDataverse NBA data: its own compilation is CC BY 4.0, but its data-use policy says upstream provider terms still apply. NBA-derived data has not been cleared for this betting-related model.
- Official NBA injury report: publicly viewable and frequently updated, but NBA.com terms restrict Basketball Content use in connection with gambling activity. Do not automate ingestion without written permission.
- NBA Official referee assignments: public page, but automated extraction and reuse for this betting-related model have not been cleared.
- The Odds API historical snapshots: paid-plan data, so not a no-cost public-web source.

### Six-factor candidate coverage added

The registry now records explicit candidates for every requested factor, not just the first few:
- **Factor 1 — pace / efficiency:** SportStatsAPI, Sportradar, and DunkAPI are recorded as paid or review-required candidates. SportStatsAPI's free tier is non-commercial and does not include box scores/player statistics.
- **Factor 2 — injuries / player roles:** Fine Print Analytics is a candidate for injury/rotation context. Its direct no-key endpoint is described as testing/personal use; commercial products are directed to its paid RapidAPI plan. Upstream rights and betting-model use remain unconfirmed.
- **Factor 3 — referees:** official assignment page remains review-required; historical crew rates are not cleared.
- **Factor 4 — fatigue / travel:** SportStatsAPI schedule history is recorded as a paid/review-required candidate. Travel values are not derived without an authorized schedule and venue source.
- **Factor 5 — game script:** SportStatsAPI play-by-play is recorded as paid/review-required. No blowout/bench/late-foul features are populated from an unapproved feed.
- **Factor 6 — reverse line movement:** SportsDataIO is recorded as a paid/review-required candidate. No source with verified, permitted ticket-share and money-share history is currently approved.

The app's source-status table now has candidate rows covering all six factors. These are source evaluations, not live feeds. Free personal-use endpoints are not treated as cleared for this betting-related model; paid plans are not activated. The registry's automated-fetch gate remains OFF for every source.

The retrieval module in `web_data_collector.py` is the controlled HTTP layer for future approved sources. It only accepts registry entries marked approved, requires HTTPS, disables redirects, rejects HTML pages, limits response size, and records the retrieval time, source URL, content type and SHA-256 digest. It does not accept arbitrary URLs or credentials. No candidate is enabled today, so it will not make a network request until a source is explicitly cleared and enabled.

This is intentional. A repository's open-source code licence does not grant rights to the underlying league data. A public page is not automatically licensed for automated extraction, storage, or betting-model use. The source review and legal boundary are recorded in `docs/PUBLIC_WEB_DATA_SOURCE_POLICY.md`.

## CSV input

The app also accepts one row per scheduled game. Download the input template from the app. Required pregame fields:

| Column | Meaning |
|---|---|
| `Game_ID` | Unique game identifier |
| `Game_Date` | Scheduled game date |
| `Tipoff_UTC` | Scheduled tip-off timestamp in UTC |
| `Stats_Observed_At` | UTC timestamp when the core team-stat snapshot was observed; must be before tip-off |
| `Home_Team`, `Away_Team` | Team abbreviations |
| `Home_Pace`, `Away_Pace` | Recent pace, possessions per 48 minutes |
| `Home_ORtg_Recent`, `Away_ORtg_Recent` | Recent offensive rating, points per 100 possessions |
| `Home_DRtg_Recent`, `Away_DRtg_Recent` | Recent defensive rating allowed, points per 100 possessions |

Recent ORtg/DRtg are sourced from the last 10 completed games before the selected game date in the live integration. The target game and post-tip information are excluded.

## Implemented calculation

1. Base projected possessions = average of the two team pace values.
2. Apply supplied back-to-back and elite-defence pace reductions multiplicatively.
3. Home expected efficiency = average of home recent ORtg and away recent DRtg.
4. Away expected efficiency = average of away recent ORtg and home recent DRtg.
5. Base total = projected possessions × (home expected efficiency + away expected efficiency) / 100.
6. Keep injury, referee, fatigue, travel, game-script and market signals separate from the scoring baseline unless a numerical coefficient has been historically validated. User-entered role/game-script estimates remain clearly identified as estimates.
7. Display travel, first-half travel, projected margin/blowout risk, and late-foul signals.
8. Detect reverse line movement only when public ticket shares and a genuine opening/current line pair are supplied.
9. Numerical experimental coefficients (B2B pace, elite-defence pace, defensive-anchor impact, referee impact, altitude and supplemental rivalry) are zero by default. They remain adjustable for controlled research but must not be treated as validated effects. Current Odds API lines and prices never change the scoring projection.

## Starting assumptions

The numeric modifiers are hypotheses, not validated coefficients. They are disabled (zero) by default in the app. Do not enable them for production-quality predictions until walk-forward historical testing demonstrates incremental value. Missing values remain UNKNOWN and generate data-quality warnings. Do not duplicate the same absence in both the defensive-anchor and role-player point adjustments.

## Verification boundary

Automated tests validate the calculation engine, input checks and live-feed normalization logic. A passing test suite does not prove provider credentials are configured or that live sources are currently returning data. Live-feed verification requires a successful user-authorized refresh with a configured key. No paid API credits are spent during repository edits or CI tests.

The source-registry tests verify that unreviewed sources remain disabled. Collector tests verify the fail-closed gate without making live requests. Passing these tests does not constitute a licence grant or proof that a provider's terms permit use.

## Six-factor audit output

Every projection row now includes a factor audit with the source inputs, a completeness status and the point contribution/adjustment:

| Factor | What is exposed |
|---|---|
| 1. Possessions and efficiency | Average pace, recent expected home/away efficiency, elite-defence pace reduction and the unadjusted baseline total. |
| 2. Injuries and player roles | Absent-player names, defensive-anchor flags, role flags, role-impact estimates and their combined points adjustment. |
| 3. Referees | Assigned crew, matched referee foul/FTA rates, league comparison values, team free-throw tendencies and the referee points adjustment. |
| 4. Fatigue and travel | Back-to-back and 3-in-4 flags, per-team travel miles and time-zone shifts, travel signals, B2B pace effect and Denver/Salt Lake altitude adjustment in points. |
| 5. Game script | Supplied game-script, garbage-time and late-foul inputs and their combined points adjustment. |
| 6. Reverse line movement | Opening/current total, public ticket and money shares, RLM signal and an explicit zero scoring adjustment because market data must not alter the basketball projection. |

Each factor has a status: `COMPLETE`, `PARTIAL`, `INCOMPLETE`, or `CALCULATED` for the core baseline. A numeric zero is not treated as proof of completeness. Missing inputs remain visibly incomplete. The exported CSV contains the same audit columns as the on-screen table.

The reconciliation field checks that the pre-fatigue pace/efficiency baseline plus all six factor contributions/adjustments equals the final projected total. Factor 6 is signal-only and contributes zero points by design. B2B fatigue and altitude are shown in Factor 4. Travel and 3-in-4 remain signals unless a supported, validated numeric coefficient is available. Divisional-rivalry adjustment is disclosed separately as supplemental context because it is not one of the six requested factors.
