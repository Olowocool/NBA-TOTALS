import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from web_data_collector import (
    WebCollectionError,
    fetch_registered_source,
)


def test_unapproved_source_is_rejected_before_network_call():
    class NoNetwork:
        def get(self, *args, **kwargs):
            raise AssertionError("network must not be called for an unapproved source")

    with pytest.raises(Exception, match="not approved for automated ingestion"):
        fetch_registered_source("nba_injury_report", session=NoNetwork())


def test_invalid_max_bytes_is_rejected():
    with pytest.raises(ValueError, match="positive"):
        fetch_registered_source("nba_injury_report", max_bytes=0)


def test_html_is_not_accepted_as_a_data_payload():
    # No live source is approved yet; the allowlist is intentionally limited to
    # structured/downloadable data formats once a source is cleared.
    from web_data_collector import ALLOWED_CONTENT_TYPES
    assert "text/html" not in ALLOWED_CONTENT_TYPES
