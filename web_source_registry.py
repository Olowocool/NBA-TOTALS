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
