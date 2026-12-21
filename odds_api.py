"""The Odds API adapter for current NBA game totals.

Only current featured-market snapshots are requested. This module does not infer
opening lines, public ticket percentages, or money percentages.
"""
from __future__ import annotations

import os
from datetime import datetime, timezone
from statistics import median
from typing import Any
from zoneinfo import ZoneInfo

import requests

BASE_URL = "https://api.the-odds-api.com/v4"
NBA_TEAM_NAMES = {
    "ATL": "Atlanta Hawks", "BOS": "Boston Celtics", "BKN": "Brooklyn Nets",
    "CHA": "Charlotte Hornets", "CHI": "Chicago Bulls", "CLE": "Cleveland Cavaliers",
    "DAL": "Dallas Mavericks", "DEN": "Denver Nuggets", "DET": "Detroit Pistons",
    "GS": "Golden State Warriors", "GSW": "Golden State Warriors",
    "HOU": "Houston Rockets", "IND": "Indiana Pacers", "LAC": "Los Angeles Clippers",
    "LAL": "Los Angeles Lakers", "MEM": "Memphis Grizzlies", "MIA": "Miami Heat",
    "MIL": "Milwaukee Bucks", "MIN": "Minnesota Timberwolves", "NO": "New Orleans Pelicans",
    "NOP": "New Orleans Pelicans", "NY": "New York Knicks", "NYK": "New York Knicks",
    "OKC": "Oklahoma City Thunder", "ORL": "Orlando Magic", "PHI": "Philadelphia 76ers",
    "PHX": "Phoenix Suns", "POR": "Portland Trail Blazers", "SAC": "Sacramento Kings",
    "SA": "San Antonio Spurs", "SAS": "San Antonio Spurs", "TOR": "Toronto Raptors",
    "UTA": "Utah Jazz", "WAS": "Washington Wizards", "WSH": "Washington Wizards",
}


class OddsAPIError(RuntimeError):
    """Raised when The Odds API cannot provide a valid NBA totals response."""


def _float(value):
    try:
        return float(value) if value is not None else None
    except (TypeError, ValueError):
        return None


def _event_local_date(event: dict[str, Any]) -> str | None:
    try:
        value = datetime.fromisoformat(str(event["commence_time"]).replace("Z", "+00:00"))
        return value.astimezone(ZoneInfo("America/New_York")).date().isoformat()
    except (KeyError, TypeError, ValueError):
        return None


def normalize_nba_totals(events: list[dict[str, Any]], requested_date: str,
                          observed_at: str | None = None) -> dict[tuple[str, str], dict[str, Any]]:
    """Return totals keyed by (home abbreviation, away abbreviation)."""
    observed_at = observed_at or datetime.now(timezone.utc).isoformat()
    reverse_names = {name: code for code, name in NBA_TEAM_NAMES.items()
                     if code not in {"GSW", "NOP", "NYK", "SAS", "WSH"}}
    result = {}
    for event in events:
        if _event_local_date(event) != requested_date:
            continue
        home_name, away_name = event.get("home_team"), event.get("away_team")
        home_code, away_code = reverse_names.get(home_name), reverse_names.get(away_name)
        if not home_code or not away_code:
            continue
        lines = []
        updates = []
        for bookmaker in event.get("bookmakers", []) or []:
            for market in bookmaker.get("markets", []) or []:
                if market.get("key") != "totals":
                    continue
                outcomes = {str(o.get("name", "")).lower(): o for o in market.get("outcomes", [])}
                over = outcomes.get("over")
                under = outcomes.get("under")
                if not over or not under:
                    continue
                point = _float(over.get("point"))
                under_point = _float(under.get("point"))
                if point is None or under_point is None or point != under_point:
                    continue
                lines.append({
                    "point": point,
                    "over_price": _float(over.get("price")),
                    "under_price": _float(under.get("price")),
                    "book": bookmaker.get("title") or bookmaker.get("key"),
                })
                if market.get("last_update") or bookmaker.get("last_update"):
                    updates.append(market.get("last_update") or bookmaker.get("last_update"))
        if not lines:
            continue
        median_line = median([x["point"] for x in lines])
        matched = [x for x in lines if x["point"] == median_line]
        result[(home_code, away_code)] = {
            "Current_Total": median_line,
            "Over_Odds": median([x["over_price"] for x in matched if x["over_price"] is not None])
                if any(x["over_price"] is not None for x in matched) else None,
            "Under_Odds": median([x["under_price"] for x in matched if x["under_price"] is not None])
                if any(x["under_price"] is not None for x in matched) else None,
            "Odds_API_Bookmaker_Count": len(lines),
            "Odds_API_Bookmakers": "; ".join(sorted({str(x["book"]) for x in lines if x["book"]})),
            "Odds_API_Observed_At": max(updates) if updates else observed_at,
            "Odds_API_Event_ID": event.get("id"),
        }
    return result


def fetch_nba_totals(game_date: str, api_key: str | None = None,
                     session: requests.Session | None = None) -> tuple[dict, dict]:
    key = (api_key or os.getenv("ODDS_API_KEY", "")).strip()
    if not key:
        raise OddsAPIError("ODDS_API_KEY is not configured for this research deployment.")
    client = session or requests.Session()
    try:
        response = client.get(
            f"{BASE_URL}/sports/basketball_nba/odds/",
            params={
                "apiKey": key, "regions": "us", "markets": "totals",
                "oddsFormat": "american", "dateFormat": "iso",
            },
            timeout=25,
        )
    except requests.RequestException as exc:
        raise OddsAPIError(f"The Odds API request failed: {exc}") from exc
    try:
        payload = response.json()
    except ValueError as exc:
        raise OddsAPIError(f"The Odds API returned non-JSON data (HTTP {response.status_code}).") from exc
    if not response.ok:
        message = payload.get("message", response.reason) if isinstance(payload, dict) else response.reason
        raise OddsAPIError(f"The Odds API failed (HTTP {response.status_code}): {message}")
    if not isinstance(payload, list):
        raise OddsAPIError("The Odds API returned an unexpected NBA odds response.")
    observed_at = datetime.now(timezone.utc).isoformat()
    normalized = normalize_nba_totals(payload, game_date, observed_at)
    meta = {
        "provider": "The Odds API",
        "observed_at_utc": observed_at,
        "events_returned": len(payload),
        "games_with_totals": len(normalized),
        "requests_remaining": response.headers.get("x-requests-remaining"),
        "requests_used": response.headers.get("x-requests-used"),
        "requests_last": response.headers.get("x-requests-last"),
    }
    return normalized, meta
