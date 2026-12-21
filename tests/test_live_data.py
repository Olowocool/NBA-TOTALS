import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from live_data import (
    _index_injuries,
    _index_team_stats,
    _travel_flags,
    estimate_refresh_credits,
)


def test_refresh_credit_estimate_includes_per_game_official_calls():
    assert estimate_refresh_credits(0) == 14
    assert estimate_refresh_credits(8) == 54


def test_team_stats_are_indexed_by_abbreviation():
    indexed = _index_team_stats({
        "teams": [
            {"abbrev": "BOS", "pace": 98.2},
            {"abbrev": "LAL", "pace": 99.1},
        ]
    })
    assert indexed["BOS"]["pace"] == 98.2
    assert indexed["LAL"]["pace"] == 99.1


def test_injuries_are_grouped_by_team():
    indexed = _index_injuries({
        "injuries": [
            {"team": "BOS", "player_name": "Player A", "status": "Out"},
            {"team": "LAL", "player_name": "Player B", "status": "Questionable"},
        ]
    })
    assert len(indexed["BOS"]) == 1
    assert indexed["LAL"][0]["player_name"] == "Player B"


def test_travel_flags_preserve_unknowns_and_westbound_direction():
    b2b, three_in_four, travel = _travel_flags({
        "back_to_back": True,
        "three_in_four": False,
        "travel": {"miles": 1200, "time_zone_shift_hours": -2},
    })
    assert b2b is True
    assert three_in_four is False
    assert travel[0] is True
    assert travel[1] is None
    assert travel[2] == 1200
    assert travel[3] == -2


def test_missing_travel_is_not_assumed():
    assert _travel_flags(None) == (None, None, None)
