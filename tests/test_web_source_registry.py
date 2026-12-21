import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from web_source_registry import (
    SOURCE_REGISTRY,
    SourceNotApprovedError,
    assert_source_fetchable,
    get_source,
    source_status_rows,
)


def test_registry_contains_six_factor_source_categories():
    factors = {spec.factor for spec in SOURCE_REGISTRY.values()}
    assert {1, 2, 3, 6}.issubset(factors)


def test_unreviewed_sources_fail_closed():
    for source_id, spec in SOURCE_REGISTRY.items():
        if spec.status != "APPROVED":
            with pytest.raises(SourceNotApprovedError):
                assert_source_fetchable(source_id)


def test_current_candidates_are_not_silently_enabled():
    assert all(not spec.automated_fetch_enabled for spec in SOURCE_REGISTRY.values())


def test_source_lookup_and_audit_rows_are_stable():
    spec = get_source("nba_injury_report")
    assert spec.factor == 2
    assert spec.status == "BLOCKED_PENDING_PERMISSION"
    rows = source_status_rows()
    assert {row["source_id"] for row in rows} == set(SOURCE_REGISTRY)


def test_unknown_source_is_rejected():
    with pytest.raises(KeyError, match="Unknown data source"):
        get_source("not-a-real-source")

def test_all_six_factors_have_explicit_source_governance_rows():
    factors = {spec.factor for spec in SOURCE_REGISTRY.values()}
    assert factors == {1, 2, 3, 4, 5, 6}


def test_free_noncommercial_endpoints_are_not_enabled_for_this_model():
    assert SOURCE_REGISTRY["fineprint_player_roles"].status == (
        "REVIEW_REQUIRED_COMMERCIAL_PLAN_AND_UPSTREAM_RIGHTS"
    )
    assert SOURCE_REGISTRY["sportstatsapi_nba"].status == "PAID_OPTIONAL_REVIEW_REQUIRED"
    assert not SOURCE_REGISTRY["fineprint_player_roles"].automated_fetch_enabled
    assert not SOURCE_REGISTRY["sportstatsapi_nba"].automated_fetch_enabled


def test_paid_sources_require_separate_user_approval_and_remain_disabled():
    paid_sources = [
        "dunkapi_nba",
        "sportradar_nba",
        "sportsdataio_betting_splits",
        "sportstatsapi_play_by_play",
        "sportstatsapi_schedule_travel",
    ]
    for source_id in paid_sources:
        spec = SOURCE_REGISTRY[source_id]
        assert spec.status.startswith("PAID_OPTIONAL")
        assert spec.automated_fetch_enabled is False
