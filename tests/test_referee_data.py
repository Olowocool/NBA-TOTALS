import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from referee_data import match_referee_history, fetch_referee_season


class FakeResponse:
    status_code = 200
    ok = True
    reason = "OK"

    def json(self):
        return {"data": {"season": 2025, "items": [
            {"refereeName": "Ref A", "games": 40, "foulsPerGame": 38.0, "freeThrowAttemptsPerGame": 42.0},
            {"refereeName": "Ref B", "games": 35, "foulsPerGame": 36.0, "freeThrowAttemptsPerGame": 40.0},
            {"refereeName": "Ref C", "games": 30, "foulsPerGame": 34.0, "freeThrowAttemptsPerGame": 38.0},
            {"refereeName": "Ref D", "games": 20, "foulsPerGame": 32.0, "freeThrowAttemptsPerGame": 36.0},
        ]}}


class FakeSession:
    def __init__(self):
        self.call = None

    def get(self, url, **kwargs):
        self.call = (url, kwargs)
        return FakeResponse()


def test_sportquanta_fetch_uses_bearer_auth_and_season_parameter():
    session = FakeSession()
    data = fetch_referee_season(2025, token="secret-test-token", session=session)
    assert data["season"] == 2025
    assert len(data["items"]) == 4
    assert session.call[1]["params"] == {"season": 2025, "limit": 2000}
    assert session.call[1]["headers"]["Authorization"] == "Bearer secret-test-token"


def test_assigned_official_rates_are_matched_and_compared_with_population_p75():
    season_data = {
        "season": 2025,
        "observed_at_utc": "2026-12-21T12:00:00+00:00",
        "items": [
            {"refereeName": "Ref A", "games": 40, "foulsPerGame": 38.0, "freeThrowAttemptsPerGame": 42.0},
            {"refereeName": "Ref B", "games": 35, "foulsPerGame": 36.0, "freeThrowAttemptsPerGame": 40.0},
            {"refereeName": "Ref C", "games": 30, "foulsPerGame": 34.0, "freeThrowAttemptsPerGame": 38.0},
            {"refereeName": "Ref D", "games": 20, "foulsPerGame": 32.0, "freeThrowAttemptsPerGame": 36.0},
        ],
    }
    result = match_referee_history("Ref A; Ref B; Unknown Official", season_data)
    assert result["Ref_Avg_Fouls"] == 37.0
    assert result["Ref_Avg_FTA"] == 41.0
    assert result["Ref_Officials_Matched"] == 2
    assert result["Ref_Officials_Unmatched"] == "Unknown Official"
    assert result["Ref_Stats_Games_Min"] == 35
    assert result["Ref_Stats_Method"].startswith("Mean of matched officials")
    assert result["Ref_Avg_Fouls"] > result["League_Ref_Foul_P75"]
    assert result["Ref_Avg_FTA"] > result["League_Ref_FTA_P75"]
