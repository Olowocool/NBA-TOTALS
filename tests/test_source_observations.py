import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from source_observations import (
    ObservationValidationError,
    assert_pregame_eligible,
    build_source_observation,
)


HASH = "a" * 64


def make_observation(observed_at_utc="2026-12-21T18:00:00Z"):
    return build_source_observation(
        source_id="approved_fixture",
        source_url="https://data.example.test/boxscores.csv",
        retrieved_at_utc="2026-12-21T18:05:00Z",
        observed_at_utc=observed_at_utc,
        entity_type="game",
        entity_id="fixture-001",
        field_name="pace",
        value=99.2,
        unit="possessions_per_48",
        payload_sha256=HASH,
        parser_version="fixture-parser/1.0",
    )


def test_observation_retains_source_and_parser_provenance():
    row = make_observation().to_dict()
    assert row["source_id"] == "approved_fixture"
    assert row["payload_sha256"] == HASH
    assert row["parser_version"] == "fixture-parser/1.0"
    assert row["timestamp_quality"] == "SOURCE_TIMESTAMPED"


def test_observation_must_be_strictly_before_tipoff():
    assert_pregame_eligible(make_observation(), "2026-12-21T19:00:00Z")
    with pytest.raises(ObservationValidationError, match="strictly before"):
        assert_pregame_eligible(make_observation(), "2026-12-21T18:00:00Z")


def test_unknown_source_timestamp_is_not_treated_as_pregame():
    row = make_observation(observed_at_utc=None)
    assert row.timestamp_quality == "UNKNOWN_SOURCE_TIMESTAMP"
    with pytest.raises(ObservationValidationError, match="timestamp"):
        assert_pregame_eligible(row, "2026-12-21T19:00:00Z")


def test_future_observation_timestamp_is_rejected():
    with pytest.raises(ObservationValidationError, match="later than retrieval"):
        make_observation(observed_at_utc="2026-12-21T18:06:00Z")


def test_timezone_is_required_and_hash_must_be_sha256():
    with pytest.raises(ObservationValidationError, match="timezone"):
        build_source_observation(
            source_id="x", source_url="https://example.test/data.csv",
            retrieved_at_utc="2026-12-21T18:05:00",
            observed_at_utc=None, entity_type="game", entity_id="1",
            field_name="pace", value=99, payload_sha256=HASH,
            parser_version="1",
        )
    with pytest.raises(ObservationValidationError, match="SHA-256"):
        build_source_observation(
            source_id="x", source_url="https://example.test/data.csv",
            retrieved_at_utc="2026-12-21T18:05:00Z",
            observed_at_utc=None, entity_type="game", entity_id="1",
            field_name="pace", value=99, payload_sha256="bad",
            parser_version="1",
        )
