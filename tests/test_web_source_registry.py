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
