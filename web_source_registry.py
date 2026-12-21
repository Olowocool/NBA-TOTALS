"""Fail-closed registry for external data sources used by the NBA totals model.

A source is not fetchable merely because it is publicly reachable. Enable ingestion
only after its licence/terms have been reviewed for this project's betting-related
research use and the source's schema has been validated.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Optional
from urllib.parse import urlparse


@dataclass(frozen=True)
class SourceSpec:
    source_id: str
    factor: int
    name: str
    url: str
    licence_note: str
    status: str
    automated_fetch_enabled: bool = False
    max_age_minutes: Optional[int] = None


# None of the currently reviewed NBA-derived public sources is cleared for
# automated ingestion into this betting-related model. Do not flip a source to
# APPROVED without recording the applicable permission/licence and evidence.
SOURCE_REGISTRY: Dict[str, SourceSpec] = {
    "sportsdataverse_nba": SourceSpec(
        source_id="sportsdataverse_nba",
        factor=1,
        name="SportsDataverse NBA datasets",
        url="https://github.com/sportsdataverse/sportsdataverse-data",
        licence_note=(
            "SportsDataverse compilation is CC BY 4.0, but upstream terms still apply. "
            "NBA-derived inputs are not cleared. ESPN-derived releases are also blocked: "
            "Disney terms prohibit automated extraction and AI/ML use without written permission."
        ),
        status="REVIEW_REQUIRED",
    ),
    "nba_injury_report": SourceSpec(
        source_id="nba_injury_report",
        factor=2,
        name="Official NBA injury report",
        url="https://www.nba.com/players/injury-report",
        licence_note=(
            "Publicly viewable and updated throughout the day; NBA.com terms "
            "restrict Basketball Content use in connection with gambling activity. "
            "Written permission required before automated model ingestion."
        ),
        status="BLOCKED_PENDING_PERMISSION",
        max_age_minutes=180,
    ),
    "nba_referee_assignments": SourceSpec(
        source_id="nba_referee_assignments",
        factor=3,
        name="NBA Official referee assignments",
        url="https://official.nba.com/referee-assignments/",
        licence_note=(
            "Public assignment information; automated extraction and reuse for "
            "this betting-related model have not been cleared."
        ),
        status="REVIEW_REQUIRED",
        max_age_minutes=1440,
    ),
    "fineprint_player_roles": SourceSpec(
        source_id="fineprint_player_roles",
        factor=2,
        name="Fine Print Analytics player-role and injury API",
        url="https://fineprintanalytics.com/api",
        licence_note=(
            "The provider's API terms state that the no-key direct endpoint is for trying "
            "the service and personal use; commercial products require a paid RapidAPI plan. "
            "The provider describes upstream NBA box-score and injury-report inputs, but "
            "upstream rights and explicit betting-model use still require written confirmation."
        ),
        status="REVIEW_REQUIRED_COMMERCIAL_PLAN_AND_UPSTREAM_RIGHTS",
        max_age_minutes=60,
    ),
    "sportstatsapi_nba": SourceSpec(
        source_id="sportstatsapi_nba",
        factor=1,
        name="SportStatsAPI licensed NBA data feed",
        url="https://sportstatsapi.com/nba-api/",
        licence_note=(
            "The free tier is explicitly non-commercial and limited to schedule/results/"
            "standings; box scores, play-by-play, player stats and injuries require a paid "
            "plan. Paid-plan commercial terms and upstream scope must be reviewed before use."
        ),
        status="PAID_OPTIONAL_REVIEW_REQUIRED",
    ),
    "dunkapi_nba": SourceSpec(
        source_id="dunkapi_nba",
        factor=1,
        name="DunkAPI NBA data",
        url="https://dunkapi.com/",
        licence_note=(
            "Provider states use inside the user's own product or model is permitted within "
            "its terms, but calls consume credits. Disabled here until the user explicitly "
            "authorizes a defined credit budget; no calls are made by this registry."
        ),
        status="PAID_OPTIONAL_USER_APPROVAL_REQUIRED",
    ),
    "sportsdataio_betting_splits": SourceSpec(
        source_id="sportsdataio_betting_splits",
        factor=6,
        name="SportsDataIO historical odds and betting splits",
        url="https://sportsdata.io/",
        licence_note=(
            "Potential licensed source for line movement and betting splits. Subscription, "
            "permitted betting-model use, historical coverage, and exact ticket/handle fields "
            "must be confirmed in a written plan before ingestion."
        ),
        status="PAID_OPTIONAL_REVIEW_REQUIRED",
    ),
    "sportstatsapi_schedule_travel": SourceSpec(
        source_id="sportstatsapi_schedule_travel",
        factor=4,
        name="SportStatsAPI schedule and venue history",
        url="https://sportstatsapi.com/nba-api/",
        licence_note=(
            "Schedule access is included in the free tier only for non-commercial use; "
            "commercial schedule history and venue use require a reviewed paid licence. "
            "Travel distance/time-zone features must be derived only from licensed schedule "
            "and venue observations."
        ),
        status="PAID_OPTIONAL_REVIEW_REQUIRED",
    ),
    "sportstatsapi_play_by_play": SourceSpec(
        source_id="sportstatsapi_play_by_play",
        factor=5,
        name="SportStatsAPI NBA play-by-play",
        url="https://sportstatsapi.com/nba-api/",
        licence_note=(
            "Play-by-play requires a paid plan. Contract scope, historical retention, "
            "and betting-model use must be confirmed before game-script or late-foul features "
            "can be ingested."
        ),
        status="PAID_OPTIONAL_REVIEW_REQUIRED",
    ),
    "sportradar_nba": SourceSpec(
        source_id="sportradar_nba",
        factor=1,
        name="Sportradar official NBA data",
        url="https://developer.sportradar.com/basketball/reference/nba-overview",
        licence_note=(
            "Official NBA data provider; authenticated feed and commercial contract required. "
            "Not a free public-web source and no contract or user approval is recorded."
        ),
        status="PAID_OPTIONAL_USER_APPROVAL_REQUIRED",
    ),
    "historical_odds_api": SourceSpec(
        source_id="historical_odds_api",
        factor=6,
        name="The Odds API historical snapshots",
        url="https://the-odds-api.com/historical-odds-data/",
        licence_note=(
            "Historical snapshots are documented as paid-plan data. Not a "
            "public-web/no-cost source; disabled unless separately authorized."
        ),
        status="PAID_OPTIONAL",
    ),
}


class SourceNotApprovedError(RuntimeError):
    """Raised when a source has not been cleared for automated ingestion."""


def get_source(source_id: str) -> SourceSpec:
    try:
        return SOURCE_REGISTRY[source_id]
    except KeyError as exc:
        raise KeyError(f"Unknown data source: {source_id}") from exc


def assert_source_fetchable(source_id: str) -> SourceSpec:
    """Fail closed unless a source has explicit approval and fetching is enabled."""
    spec = get_source(source_id)
    if spec.status != "APPROVED" or not spec.automated_fetch_enabled:
        raise SourceNotApprovedError(
            f"{source_id} is not approved for automated ingestion "
            f"(status={spec.status})."
        )
    parsed = urlparse(spec.url)
    if parsed.scheme != "https" or not parsed.hostname:
        raise SourceNotApprovedError(f"{source_id} has an unsafe source URL.")
    return spec


def source_status_rows():
    """Return plain dictionaries suitable for a UI or audit export."""
    return [
        {
            "source_id": spec.source_id,
            "factor": spec.factor,
            "name": spec.name,
            "url": spec.url,
            "status": spec.status,
            "automated_fetch_enabled": spec.automated_fetch_enabled,
            "licence_note": spec.licence_note,
            "max_age_minutes": spec.max_age_minutes,
        }
        for spec in SOURCE_REGISTRY.values()
    ]
