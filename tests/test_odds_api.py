import pathlib
import sys
from datetime import datetime, timezone

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from odds_api import normalize_nba_totals


def test_normalize_current_totals_by_home_away_teams_and_eastern_date():
    events = [{
        "id": "evt-1",
        "commence_time": "2026-12-22T00:30:00Z",
        "home_team": "Boston Celtics",
        "away_team": "New York Knicks",
        "bookmakers": [
            {"key": "book-a", "title": "Book A", "markets": [{
                "key": "totals", "last_update": "2026-12-21T23:00:00Z",
                "outcomes": [
                    {"name": "Over", "point": 224.5, "price": -110},
                    {"name": "Under", "point": 224.5, "price": -110},
                ],
            }]},
            {"key": "book-b", "title": "Book B", "markets": [{
                "key": "totals", "last_update": "2026-12-21T23:01:00Z",
                "outcomes": [
                    {"name": "Over", "point": 225.5, "price": -105},
                    {"name": "Under", "point": 225.5, "price": -115},
                ],
            }]},
            {"key": "book-c", "title": "Book C", "markets": [{
                "key": "totals", "last_update": "2026-12-21T23:02:00Z",
                "outcomes": [
                    {"name": "Over", "point": 224.5, "price": -108},
                    {"name": "Under", "point": 224.5, "price": -112},
                ],
            }]},
        ],
    }]
    normalized = normalize_nba_totals(events, "2026-12-21", "2026-12-21T23:03:00+00:00")
    row = normalized[("BOS", "NY")]
    assert row["Current_Total"] == 224.5
    assert row["Over_Odds"] == -109
    assert row["Under_Odds"] == -111
    assert row["Odds_API_Bookmaker_Count"] == 3
    assert row["Odds_API_Bookmakers"] == "Book A; Book B; Book C"
    assert row["Odds_API_Event_ID"] == "evt-1"


def test_normalizer_does_not_fabricate_opening_line_or_public_splits():
    normalized = normalize_nba_totals([{
        "id": "evt-2",
        "commence_time": "2026-12-22T00:30:00Z",
        "home_team": "Los Angeles Lakers",
        "away_team": "Golden State Warriors",
        "bookmakers": [{
            "key": "book-a", "markets": [{
                "key": "totals",
                "outcomes": [
                    {"name": "Over", "point": 230.5, "price": -110},
                    {"name": "Under", "point": 230.5, "price": -110},
                ],
            }],
        }],
    }], "2026-12-21")
    row = normalized[("LAL", "GS")]
    assert row["Current_Total"] == 230.5
    assert "Opening_Total" not in row
    assert "Public_Over_Pct" not in row
