# Public-Web Data Collection Policy

## Objective

Make the six-factor totals research pipeline web-first and independent of mandatory paid data APIs wherever a source can lawfully and reliably support the required field. This policy applies only to the `research/six-factor-totals` branch.

## Non-negotiable collection rules

1. A page being publicly viewable does not automatically grant permission to automate extraction, retain the data, or use it in a betting-related model.
2. Before enabling a source, record its owner, exact URL, applicable terms/licence, permitted purpose, retrieval method, update cadence, and attribution/retention requirements.
3. Store source URL, retrieval timestamp (UTC), source publication/observation timestamp, game/player identifiers, raw response hash, parser version, and normalized value.
4. Never infer a missing value from an unrelated field. Missing, stale, ambiguous, or unlicensed data remains UNKNOWN.
5. Preserve point-in-time observations. Historical validation may use only information available before the relevant tip-off.
6. Do not bypass authentication, paywalls, robots restrictions, rate limits, CAPTCHAs, or access controls.
7. No paid API calls or paid subscriptions are introduced without explicit user approval.

## Source assessment

| Factor | Candidate public source | Current decision | Reason / next requirement |
|---|---|---|---|
| 1. Pace and efficiency | NBA.com/stats and stats.nba.com | BLOCKED pending written permission/licence | NBA.com Terms of Use restrict NBA Statistics use in gambling activity; its FAQ says stats are not downloadable. Do not scrape or use these feeds for this betting model without permission. |
| 1. Pace and efficiency | Public historical datasets / independent statistical sites | REVIEW REQUIRED | Verify dataset licence, source provenance, completeness, current-season coverage, and permitted use before ingestion. |
| 1. Pace and efficiency | SportsDataverse ESPN-derived NBA releases | BLOCKED pending upstream authorization | SportsDataverse's CC BY 4.0 covers its compilation, but explicitly does not override ESPN/Disney terms. Disney's current terms prohibit automated extraction and use of Disney Products for AI/ML training, testing, benchmarking or validation without written permission. Do not ingest these releases into the model unless written permission clears the upstream use. |
| 2. Injuries and player roles | NBA official injury report | REVIEW REQUIRED | Public page/PDF availability is not itself a reuse licence. Verify permitted automated collection, retention, and betting-related use. Injury status alone does not quantify player role impact. |
| 2. Injuries and player roles | Team announcements | REVIEW REQUIRED | Verify each source's terms and timestamp reliability. Keep reported status separate from modelled role impact. |
| 2. Injuries and player roles | Fine Print Analytics API | REVIEW REQUIRED — commercial plan and upstream rights | Its API page says the direct no-key endpoint is for testing/personal use and directs commercial products to a paid RapidAPI plan. It uses NBA box scores and the official injury report; upstream rights and explicit betting-model use still need written confirmation. |
| 1. Pace and efficiency | SportStatsAPI | PAID OPTIONAL — not approved | Its free tier is non-commercial and covers schedule/results/standings only; box scores, play-by-play, player stats and injuries require a paid plan. Review paid-plan commercial and upstream terms first. |
| 3. Referees | NBA Official referee assignments | REVIEW REQUIRED | Verify automated collection/reuse permission. Assignments alone are not crew foul/FTA tendencies; historical game-level data is still needed. |
| 4. Fatigue and travel | Schedule plus licensed/open venue coordinates and time-zone data | PARTIALLY FEASIBLE | Venue coordinates and time-zone calculations can be derived from sources with suitable licences. Rest/travel history still requires reliable historical schedule/location data. |
| 5. Game script | Public play-by-play / box-score datasets | REVIEW REQUIRED | Verify licence and historical coverage. Need event-level timestamps, substitutions, score state and late-game fouling labels. |
| 6. Reverse line movement | Public sportsbook pages and archived odds snapshots | REVIEW REQUIRED | Verify terms and archive availability. A current line alone is not an opener. Ticket and money percentages require a source that actually publishes those values and permits reuse. |
| 4. Fatigue and travel | SportStatsAPI schedule history | PAID OPTIONAL — not approved | The free schedule tier is explicitly non-commercial. Paid access and permission for historical schedule/venue use must be confirmed before calculating travel and rest features. |
| 5. Game script | SportStatsAPI play-by-play | PAID OPTIONAL — not approved | Play-by-play requires a paid plan. Contract scope and retention rights must be checked before deriving blowout, bench-pace or late-foul features. |
| 6. Reverse line movement | SportsDataIO betting splits | PAID OPTIONAL — not approved | Candidate for historical line movement and public ticket/handle shares. Exact fields, archive depth, betting-model rights, price and contract must be confirmed before ingestion. |
| 1–3. Basketball data | Sportradar NBA feed | PAID OPTIONAL — not approved | Sportradar describes itself as the official NBA data provider; authenticated access and a commercial contract are required. No contract or user approval is recorded. |
| 1–3. Basketball data | DunkAPI | PAID OPTIONAL — user approval required | Provider terms say use inside the user's own product/model is permitted, but requests consume credits. Do not call it until a specific credit budget is authorized. |

## Additional provider checks (2026-12-21)\n\n- Fine Print Analytics: its API terms state that direct no-key access is for trying the service and personal use; commercial products should use a paid RapidAPI plan. The service says its data is rebuilt from NBA box scores and the official injury report. The commercial plan instruction does not, by itself, prove that upstream rights or betting-model use are cleared.\n- SportStatsAPI: its free tier is explicitly non-commercial and limited to schedule/results/standings. Box scores, play-by-play, player stats and injuries require a paid plan; the paid plan and underlying rights have not been approved.\n- Sportradar: its NBA API documentation describes Sportradar as the official NBA data provider and requires authentication. No commercial contract is available in this project.\n- DunkAPI: provider terms say use inside a user's own product/model is permitted within its terms, but calls consume credits. No credits are to be spent without a specific user-approved budget.\n- SportsDataIO: candidate for line movement and betting splits, but the precise ticket/handle fields, historical depth, licence, price and betting-model permissions must be confirmed.\n\n## NBA.com legal boundary

The NBA.com Terms of Use state that NBA Statistics may only be used for legitimate news reporting or private, non-commercial purposes and expressly exclude use in connection with gambling activity. The same terms restrict broader reuse of Basketball Content. The NBA Stats FAQ says its statistics are available for viewing, not download. Therefore this project must not automate collection or use NBA.com statistical feeds for its betting-related prediction workflow unless the necessary written permission/licence is obtained.

References checked on 2026-12-21:
- https://disneytermsofuse.com/english/ (ESPN is a Disney Product; automated extraction and AI/ML restrictions)
- https://github.com/sportsdataverse/sportsdataverse-data/blob/main/DATA-USE.md (CC BY 4.0 compilation licence does not override upstream provider terms)
- https://www.nba.com/termsofuse
- https://www.nba.com/stats/help/faq\n- https://fineprintanalytics.com/api\n- https://fineprintanalytics.com/terms\n- https://sportstatsapi.com/nba-api/\n- https://developer.sportradar.com/basketball/reference/nba-overview\n- https://dunkapi.com/

## Implementation gate

A source is eligible for automatic ingestion only after its terms/licence and technical reliability have been checked. Until then, the app must display the factor as PARTIAL or INCOMPLETE and must not manufacture an adjustment. This document is a source-governance checkpoint, not a claim that the six factors are now automatically populated.
