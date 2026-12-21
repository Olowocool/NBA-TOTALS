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
| 3. Referees | NBA Official referee assignments | REVIEW REQUIRED | Verify automated collection/reuse permission. Assignments alone are not crew foul/FTA tendencies; historical game-level data is still needed. |
| 4. Fatigue and travel | Schedule plus licensed/open venue coordinates and time-zone data | PARTIALLY FEASIBLE | Venue coordinates and time-zone calculations can be derived from sources with suitable licences. Rest/travel history still requires reliable historical schedule/location data. |
| 5. Game script | Public play-by-play / box-score datasets | REVIEW REQUIRED | Verify licence and historical coverage. Need event-level timestamps, substitutions, score state and late-game fouling labels. |
| 6. Reverse line movement | Public sportsbook pages and archived odds snapshots | REVIEW REQUIRED | Verify terms and archive availability. A current line alone is not an opener. Ticket and money percentages require a source that actually publishes those values and permits reuse. |

## NBA.com legal boundary

The NBA.com Terms of Use state that NBA Statistics may only be used for legitimate news reporting or private, non-commercial purposes and expressly exclude use in connection with gambling activity. The same terms restrict broader reuse of Basketball Content. The NBA Stats FAQ says its statistics are available for viewing, not download. Therefore this project must not automate collection or use NBA.com statistical feeds for its betting-related prediction workflow unless the necessary written permission/licence is obtained.

References checked on 2026-12-21:
- https://disneytermsofuse.com/english/ (ESPN is a Disney Product; automated extraction and AI/ML restrictions)
- https://github.com/sportsdataverse/sportsdataverse-data/blob/main/DATA-USE.md (CC BY 4.0 compilation licence does not override upstream provider terms)
- https://www.nba.com/termsofuse
- https://www.nba.com/stats/help/faq

## Implementation gate

A source is eligible for automatic ingestion only after its terms/licence and technical reliability have been checked. Until then, the app must display the factor as PARTIAL or INCOMPLETE and must not manufacture an adjustment. This document is a source-governance checkpoint, not a claim that the six factors are now automatically populated.
