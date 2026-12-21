"""Point-in-time provenance contract for normalized source observations.

A retrieved payload is not automatically a valid pregame feature. Each normalized
value must retain source identity, retrieval time, source observation time, payload
hash and parser version. Unknown publication times remain explicitly ineligible
for strict pregame validation.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import re
from typing import Any, Optional


_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


class ObservationValidationError(ValueError):
    """Raised when provenance metadata is incomplete or internally inconsistent."""


def _parse_aware_utc(value: str, field: str) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise ObservationValidationError(f"{field} must be a non-empty ISO-8601 timestamp.")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ObservationValidationError(f"{field} is not a valid ISO-8601 timestamp.") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ObservationValidationError(f"{field} must include a timezone.")
    return parsed.astimezone(timezone.utc)


@dataclass(frozen=True)
class SourceObservation:
    source_id: str
    source_url: str
    retrieved_at_utc: str
    observed_at_utc: Optional[str]
    entity_type: str
    entity_id: str
    field_name: str
    value: Any
    unit: Optional[str]
    payload_sha256: str
    parser_version: str
    timestamp_quality: str

    def to_dict(self) -> dict:
        return asdict(self)


def build_source_observation(
    *,
    source_id: str,
    source_url: str,
    retrieved_at_utc: str,
    observed_at_utc: Optional[str],
    entity_type: str,
    entity_id: str,
    field_name: str,
    value: Any,
    payload_sha256: str,
    parser_version: str,
    unit: Optional[str] = None,
) -> SourceObservation:
    """Build one normalized value with auditable source and point-in-time metadata."""
    retrieved = _parse_aware_utc(retrieved_at_utc, "retrieved_at_utc")
    if observed_at_utc is None:
        timestamp_quality = "UNKNOWN_SOURCE_TIMESTAMP"
    else:
        observed = _parse_aware_utc(observed_at_utc, "observed_at_utc")
        if observed > retrieved:
            raise ObservationValidationError("observed_at_utc cannot be later than retrieval time.")
        timestamp_quality = "SOURCE_TIMESTAMPED"

    required = {
        "source_id": source_id,
        "source_url": source_url,
        "entity_type": entity_type,
        "entity_id": entity_id,
        "field_name": field_name,
        "parser_version": parser_version,
    }
    for name, item in required.items():
        if not isinstance(item, str) or not item.strip():
            raise ObservationValidationError(f"{name} must be a non-empty string.")
    if not _SHA256_RE.fullmatch(payload_sha256 or ""):
        raise ObservationValidationError("payload_sha256 must be a lowercase SHA-256 hex digest.")

    return SourceObservation(
        source_id=source_id,
        source_url=source_url,
        retrieved_at_utc=retrieved.isoformat(),
        observed_at_utc=(
            _parse_aware_utc(observed_at_utc, "observed_at_utc").isoformat()
            if observed_at_utc is not None else None
        ),
        entity_type=entity_type,
        entity_id=entity_id,
        field_name=field_name,
        value=value,
        unit=unit,
        payload_sha256=payload_sha256,
        parser_version=parser_version,
        timestamp_quality=timestamp_quality,
    )


def assert_pregame_eligible(observation: SourceObservation, tipoff_utc: str) -> None:
    """Reject observations without a known source timestamp or at/after tip-off."""
    if observation.observed_at_utc is None:
        raise ObservationValidationError(
            "Observation has no source timestamp; strict pregame eligibility is UNKNOWN."
        )
    observed = _parse_aware_utc(observation.observed_at_utc, "observed_at_utc")
    tipoff = _parse_aware_utc(tipoff_utc, "tipoff_utc")
    if observed >= tipoff:
        raise ObservationValidationError("Observation is not strictly before tip-off.")
