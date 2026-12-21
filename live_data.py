"""Live pregame data adapters for the six-factor NBA totals research app.

DunkAPI and SportQuanta are called only after a user presses the live-fetch button.
The app never silently polls. Public ticket/money splits are not supplied by the
connected DunkAPI feeds and remain missing until a separate source is connected.
"""
from __future__ import annotations

import os
from datetime import date, datetime, timezone
from statistics import median
from typing import Any

import pandas as pd
import requests

from referee_data import RefereeDataError, fetch_referee_season, match_referee_history
from odds_api import OddsAPIError, fetch_nba_totals

BASE_URL = "https://mcp.dunkapi.com/v1"
TIMEOUT_SECONDS = 30

# NBA divisions are used only to identify a divisional matchup.
DIVISIONS = {
    "ATL": "Southeast", "CHA": "Southeast", "MIA": "Southeast", "ORL": "Southeast", "WAS": "Southeast",
    "CHI": "Central", "CLE": "Central", "DET": "Central", "IND": "Central", "MIL": "Central",
    "BOS": "Atlantic", "BKN": "Atlantic", "NY": "Atlantic", "PHI": "Atlantic", "TOR": "Atlantic",
    "DEN": "Northwest", "MIN": "Northwest", "OKC": "Northwest", "POR": "Northwest", "UTA": "Northwest",
    "GS": "Pacific", "LAC": "Pacific", "LAL": "Pacific", "PHX": "Pacific", "SAC": "Pacific",
    "DAL": "Southwest", "HOU": "Southwest", "MEM": "Southwest", "NO": "Southwest", "SA": "Southwest",
}


class LiveDataError(RuntimeError):
    """Raised when a live provider cannot supply a valid response."""


def _now_utc() -> str:
    return datetime.now(timezone.utc).isoformat()


def _first(obj: dict[str, Any], *keys: str, default=None):
    for key in keys:
        value = obj.get(key)
        if value is not None and value != "":
            return value
    return default


def _as_float(value):
    try:
        if value is None or value == "":
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


class DunkAPIClient:
    def __init__(self, api_key: str | None = None):
        self.api_key = api_key or os.getenv("DUNKAPI_API_KEY", "").strip()
        if not self.api_key:
            raise LiveDataError(
                "DUNKAPI_API_KEY is not configured. Add it as a private environment "
                "variable in the app deployment before fetching live data."
            )
        self.session = requests.Session()
        self.session.headers.update({
            "x-api-key": self.api_key,
            "content-type": "application/json",
            "user-agent": "NBA-TOTALS-six-factor-research/1.0",
        })
        self.credits_remaining = None
        self.credits_used = 0

    def call(self, tool: str, **params) -> dict[str, Any]:
        try:
            response = self.session.post(
                f"{BASE_URL}/{tool}", json=params, timeout=TIMEOUT_SECONDS
            )
        except requests.RequestException as exc:
            raise LiveDataError(f"{tool} request failed: {exc}") from exc

        remaining = response.headers.get("x-credits-remaining")
        used = response.headers.get("x-credits-used")
        if remaining is not None:
            try:
                self.credits_remaining = int(remaining)
            except ValueError:
                pass
        if used is not None:
            try:
                self.credits_used += int(used)
            except ValueError:
                pass

        try:
            payload = response.json()
        except ValueError as exc:
            raise LiveDataError(f"{tool} returned a non-JSON response (HTTP {response.status_code}).") from exc

        if not response.ok:
            message = payload.get("message") or payload.get("error") or response.reason
            raise LiveDataError(f"{tool} failed (HTTP {response.status_code}): {message}")
        data = payload.get("data", payload)
        if not isinstance(data, dict):
            raise LiveDataError(f"{tool} returned an unexpected response shape.")
        return data


def estimate_refresh_credits(game_count: int) -> int:
    """Known DunkAPI credit estimate; one officials lookup per scheduled game."""
    # schedule 2 + injury report 2 + team stats 5 + slate travel 5 +
    # No DunkAPI odds request: current totals are supplied by The Odds API.
    # schedule 2 + injuries 2 + team stats 5 + travel 5; officials 5 per game.
    return 14 + (5 * max(0, int(game_count)))


def _team_code(game_side: dict[str, Any]) -> str:
    return str(_first(game_side, "abbrev", "team_abbrev", "code", default="")).strip().upper()


def _list(data: dict[str, Any], key: str) -> list[dict[str, Any]]:
    value = data.get(key, [])
    return value if isinstance(value, list) else []


def _index_team_stats(stats_data: dict[str, Any]) -> dict[str, dict[str, Any]]:
    result = {}
    for row in _list(stats_data, "teams"):
        code = str(_first(row, "abbrev", "team_abbrev", "team", default="")).strip().upper()
        if code:
            result[code] = row
    return result


def _index_injuries(injury_data: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    result: dict[str, list[dict[str, Any]]] = {}
    for row in _list(injury_data, "injuries"):
        team = _first(row, "team_abbrev", "team", "team_code", "abbrev")
        if isinstance(team, dict):
            team = _first(team, "abbrev", "code", "name")
        team = str(team or "").strip().upper()
        if team:
            result.setdefault(team, []).append(row)
    return result


def _injury_names_by_status(rows: list[dict[str, Any]], statuses: tuple[str, ...]) -> str:
    names = []
    for row in rows:
        status = str(_first(row, "status", "injury_status", default="")).strip().lower()
        if any(token in status for token in statuses):
            name = _first(row, "player_name", "player", "name", default="")
            if isinstance(name, dict):
                name = _first(name, "full_name", "name", default="")
            if name:
                names.append(str(name))
    return "; ".join(sorted(set(names)))


def _injury_names(rows: list[dict[str, Any]]) -> str:
    return _injury_names_by_status(rows, ("out", "doubtful", "inactive"))


def _questionable_injury_names(rows: list[dict[str, Any]]) -> str:
    return _injury_names_by_status(rows, ("questionable", "game-time decision", "gtd"))


def _index_travel(travel_data: dict[str, Any]) -> dict[tuple[str, str], dict[str, Any]]:
    """Normalize get_rest_and_travel(date=...) responses by game and team."""
    result: dict[tuple[str, str], dict[str, Any]] = {}
    for row in _list(travel_data, "games"):
        game_id = str(_first(row, "game_id", "id", default=""))
        # The date-slate response is expected to expose home/away team contexts.
        for side in ("home", "away"):
            context = _first(row, side, f"{side}_context", f"{side}_team")
            if isinstance(context, dict):
                code = str(_first(context, "abbrev", "team_abbrev", "team", default="")).upper()
                if isinstance(context.get("team"), dict):
                    code = str(_first(context["team"], "abbrev", "code", default=code)).upper()
                if code:
                    result[(game_id, code)] = context
        # Also accept a flattened one-team row if the provider returns that shape.
        team = row.get("team")
        if isinstance(team, dict):
            code = str(_first(team, "abbrev", "code", default="")).upper()
            if code:
                result[(game_id, code)] = row
    return result


def _officials_text(data: dict[str, Any]) -> str:
    officials = _list(data, "officials")
    names = []
    for official in officials:
        name = _first(official, "name", "full_name")
        if name:
            names.append(str(name))
    if not names and isinstance(data.get("game"), dict):
        names = [str(x) for x in data["game"].get("officials", []) if x]
    return "; ".join(names)


def _median_field(rows: list[dict[str, Any]], *keys: str):
    values = [_as_float(_first(row, *keys)) for row in rows]
    values = [value for value in values if value is not None]
    return median(values) if values else None


def _travel_flags(context: dict[str, Any] | None):
    if not context:
        return None, None, None
    b2b = _first(context, "back_to_back", "b2b")
    three_in_four = _first(context, "three_in_four", "3in4")
    travel = context.get("travel") if isinstance(context.get("travel"), dict) else {}
    zone_shift = _as_float(_first(travel, "time_zone_shift_hours"))
    miles = _as_float(_first(travel, "miles"))
    # Positive shift is eastbound per provider documentation; negative is westbound.
    east_to_west = (zone_shift < 0) if zone_shift is not None else None
    # Distance alone cannot establish a first-half travel disadvantage:
    # tip-off timing, prior-night location and circadian context are also needed.
    first_half_travel = None
    return b2b, three_in_four, (east_to_west, first_half_travel, miles, zone_shift)


def fetch_live_games(game_date: date | str) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Fetch one NBA slate and normalize only source-supported pregame inputs.

    This intentionally does not infer player role impacts, referee tendencies,
    game-script point adjustments, or public ticket/money percentages.
    """
    day = game_date.isoformat() if isinstance(game_date, date) else str(game_date)
    client = DunkAPIClient()

    schedule = client.call("get_schedule", date=day, days=1, league="nba")
    games = [g for g in _list(schedule, "games") if str(g.get("status", "")).lower() == "scheduled"]
    if not games:
        raise LiveDataError(f"No scheduled NBA games were returned for {day}.")

    stats = client.call("get_team_stats", league="nba", season_type="regular", last=10, before=day)
    feed_errors = {}
    try:
        injuries = client.call("get_injuries", league="nba", date=day)
    except LiveDataError as exc:
        injuries = {}
        feed_errors["injuries"] = str(exc)
    try:
        travel = client.call("get_rest_and_travel", league="nba", date=day)
    except LiveDataError as exc:
        travel = {}
        feed_errors["travel"] = str(exc)
    odds_by_teams = {}
    odds_api_meta = {
        "provider": "The Odds API",
        "configured": bool(os.getenv("ODDS_API_KEY", "").strip()),
        "games_with_totals": 0,
    }
    if odds_api_meta["configured"]:
        try:
            odds_by_teams, odds_api_meta = fetch_nba_totals(day)
        except OddsAPIError as exc:
            feed_errors["odds_api"] = str(exc)
            odds_api_meta["error"] = str(exc)
    else:
        odds_api_meta["error"] = "ODDS_API_KEY is not configured for this research deployment."
    stats_by_team = _index_team_stats(stats)
    injuries_by_team = _index_injuries(injuries)
    travel_by_game_team = _index_travel(travel)

    drtg_values = [
        _as_float(_first(row, "def_rating", "defensive_rating", "drtg"))
        for row in stats_by_team.values()
    ]
    drtg_values = [value for value in drtg_values if value is not None]
    elite_cutoff = pd.Series(drtg_values).quantile(0.25) if len(drtg_values) >= 8 else None
    league_fta_per100 = []
    for row in stats_by_team.values():
        pace = _as_float(_first(row, "pace"))
        fta = _as_float(_first(row, "fta", "free_throw_attempts"))
        if pace and fta is not None:
            league_fta_per100.append(fta / pace * 100.0)
    league_fta_avg = sum(league_fta_per100) / len(league_fta_per100) if league_fta_per100 else None

    fetched_at = _now_utc()
    rows = []
    official_status = {}
    referee_cache: dict[int, dict[str, Any]] = {}
    referee_feed_errors: dict[int, str] = {}
    for game in games:
        game_id = str(game.get("game_id", ""))
        home = game.get("home") or {}
        away = game.get("away") or {}
        home_code, away_code = _team_code(home), _team_code(away)
        if not game_id or not home_code or not away_code:
            continue
        home_stats, away_stats = stats_by_team.get(home_code, {}), stats_by_team.get(away_code, {})
        market_game = odds_by_teams.get((home_code, away_code), {})
        current_total = market_game.get("Current_Total")
        opening_total = None
        over_odds = market_game.get("Over_Odds")
        under_odds = market_game.get("Under_Odds")

        try:
            official_data = client.call("get_officials", game_id=game_id, league="nba")
            crew = _officials_text(official_data)
            official_status[game_id] = official_data.get("crew_status", "returned")
        except LiveDataError as exc:
            crew = ""
            official_status[game_id] = f"unavailable: {exc}"

        referee_metrics = {}
        referee_observed_at = fetched_at if crew else None
        if crew and os.getenv("SPORTQUANTA_API_TOKEN", "").strip():
            game_day = date.fromisoformat(str(game.get("date", day))[:10])
            referee_season = game_day.year if game_day.month >= 10 else game_day.year - 1
            # SportQuanta publishes season-to-date aggregates, not historical as-of snapshots.
            # Never attach current season totals to a past game date.
            if game_day < datetime.now(timezone.utc).date():
                referee_feed_errors.setdefault(referee_season, "Skipped: season-to-date referee aggregates are not valid for a past-date replay.")
            if referee_season not in referee_cache and referee_season not in referee_feed_errors:
                try:
                    referee_cache[referee_season] = fetch_referee_season(referee_season)
                except RefereeDataError as exc:
                    referee_feed_errors[referee_season] = str(exc)
            if referee_season in referee_cache:
                referee_metrics = match_referee_history(crew, referee_cache[referee_season])
                referee_observed_at = referee_metrics.get("Ref_Stats_Observed_At") or fetched_at

        home_injuries = injuries_by_team.get(home_code, [])
        away_injuries = injuries_by_team.get(away_code, [])
        home_travel = travel_by_game_team.get((game_id, home_code))
        away_travel = travel_by_game_team.get((game_id, away_code))
        home_b2b, home_3in4, home_trip = _travel_flags(home_travel)
        away_b2b, away_3in4, away_trip = _travel_flags(away_travel)

        home_pace = _as_float(_first(home_stats, "pace"))
        away_pace = _as_float(_first(away_stats, "pace"))
        home_ortg = _as_float(_first(home_stats, "off_rating", "offensive_rating", "ortg"))
        away_ortg = _as_float(_first(away_stats, "off_rating", "offensive_rating", "ortg"))
        home_drtg = _as_float(_first(home_stats, "def_rating", "defensive_rating", "drtg"))
        away_drtg = _as_float(_first(away_stats, "def_rating", "defensive_rating", "drtg"))
        home_fta = _as_float(_first(home_stats, "fta", "free_throw_attempts"))
        away_fta = _as_float(_first(away_stats, "fta", "free_throw_attempts"))
        home_fta100 = home_fta / home_pace * 100 if home_fta is not None and home_pace else None
        away_fta100 = away_fta / away_pace * 100 if away_fta is not None and away_pace else None

        home_code_div, away_code_div = DIVISIONS.get(home_code), DIVISIONS.get(away_code)
        divisional = (home_code_div == away_code_div) if home_code_div and away_code_div else None
        venue = " ".join(str(x) for x in [game.get("venue", ""), game.get("city", "")] if x)
        home_east_west = home_trip[0] if home_trip else None
        away_east_west = away_trip[0] if away_trip else None
        east_west = True if home_east_west is True or away_east_west is True else (
            False if home_east_west is False and away_east_west is False else None
        )
        first_half_spot = True if (
            (home_trip and home_trip[1] is True) or (away_trip and away_trip[1] is True)
        ) else (False if (home_trip and home_trip[1] is False) and (away_trip and away_trip[1] is False) else None)

        rows.append({
            "Game_ID": game_id,
            "Game_Date": game.get("date", day),
            "Tipoff_UTC": game.get("starts_at"),
            "Stats_Observed_At": fetched_at,
            "Home_Team": home_code,
            "Away_Team": away_code,
            "Home_Pace": home_pace,
            "Away_Pace": away_pace,
            "Home_ORtg_Recent": home_ortg,
            "Away_ORtg_Recent": away_ortg,
            "Home_DRtg_Recent": home_drtg,
            "Away_DRtg_Recent": away_drtg,
            "Home_B2B": home_b2b,
            "Away_B2B": away_b2b,
            "Home_Elite_Defense": (home_drtg <= elite_cutoff) if home_drtg is not None and elite_cutoff is not None else None,
            "Away_Elite_Defense": (away_drtg <= elite_cutoff) if away_drtg is not None and elite_cutoff is not None else None,
            "Home_Absent_Player_Names": _injury_names(home_injuries),
            "Away_Absent_Player_Names": _injury_names(away_injuries),
            "Home_Questionable_Player_Names": _questionable_injury_names(home_injuries),
            "Away_Questionable_Player_Names": _questionable_injury_names(away_injuries),
            "Home_Absent_Role_Notes": "",
            "Away_Absent_Role_Notes": "",
            "Home_Key_Rebounder_Out": None,
            "Away_Key_Rebounder_Out": None,
            "Home_Foul_Drawing_Defender_Out": None,
            "Away_Foul_Drawing_Defender_Out": None,
            "Home_Elite_Perimeter_Defender_Out": None,
            "Away_Elite_Perimeter_Defender_Out": None,
            "Home_Defensive_Anchor_Out": None,
            "Away_Defensive_Anchor_Out": None,
            "Home_3in4": home_3in4,
            "Away_3in4": away_3in4,
            "Home_Travel_Miles": home_trip[2] if home_trip else None,
            "Away_Travel_Miles": away_trip[2] if away_trip else None,
            "Home_Time_Zone_Shift_Hours": home_trip[3] if home_trip else None,
            "Away_Time_Zone_Shift_Hours": away_trip[3] if away_trip else None,
            "Home_Role_Absence_Pts_Impact": None,
            "Away_Role_Absence_Pts_Impact": None,
            "Ref_Crew": crew,
            "Ref_Avg_Fouls": referee_metrics.get("Ref_Avg_Fouls"),
            "League_Ref_Foul_P75": referee_metrics.get("League_Ref_Foul_P75"),
            "Ref_Avg_FTA": referee_metrics.get("Ref_Avg_FTA"),
            "League_Ref_FTA_P75": referee_metrics.get("League_Ref_FTA_P75"),
            **referee_metrics,
            "Home_FTA_per100_Recent": home_fta100,
            "Away_FTA_per100_Recent": away_fta100,
            "League_FTA_per100_Avg": league_fta_avg,
            "Injury_Observed_At": fetched_at,
            "Ref_Observed_At": referee_observed_at,
            "Market_Observed_At": market_game.get("Odds_API_Observed_At"), 
            "Odds_API_Bookmaker_Count": market_game.get("Odds_API_Bookmaker_Count"),
            "Odds_API_Bookmakers": market_game.get("Odds_API_Bookmakers", ""),
            "Odds_API_Event_ID": market_game.get("Odds_API_Event_ID", ""),
            "Divisional_Rivalry": divisional,
            "Venue": venue,
            "East_to_West_Travel": east_west,
            "First_Half_Travel_Spot": first_half_spot,
            "Expected_Game_Script_Pts": None,
            "Garbage_Time_Adjustment_Pts": None,
            "Late_Foul_Risk": None,
            "Late_Foul_Adjustment_Pts": None,
            "Opening_Total": opening_total,
            "Current_Total": current_total,
            "Public_Over_Pct": None,
            "Public_Under_Pct": None,
            "Public_Over_Money_Pct": None,
            "Public_Under_Money_Pct": None,
            "Over_Odds": over_odds,
            "Under_Odds": under_odds,
        })

    frame = pd.DataFrame(rows)
    if frame.empty:
        raise LiveDataError("The schedule response contained no usable games.")
    if frame[["Home_Pace", "Away_Pace", "Home_ORtg_Recent", "Away_ORtg_Recent",
              "Home_DRtg_Recent", "Away_DRtg_Recent"]].isna().any().any():
        # Keep the slate visible; the calculation engine will explain any missing
        # required team statistics rather than silently filling them.
        pass

    unavailable_inputs = [
        "Public ticket/bet percentages and money percentages (not provided by The Odds API).",
        "Player-role classifications and point impacts (injury names/statuses are supplied; role impact is not inferred).",
        "Game-script, garbage-time and late-foul point adjustments (not source-provided).",
    ]
    if not referee_cache:
        unavailable_inputs.insert(1, "Referee history is unavailable unless SPORTQUANTA_API_TOKEN is configured with the paid NBA stats entitlement; where loaded, values are the mean of matched officials’ season rates, not a game-level crew average.")
    meta = {
        "provider": "DunkAPI + The Odds API",
        "odds_api": odds_api_meta,
        "game_date": day,
        "fetched_at_utc": fetched_at,
        "games_returned": len(frame),
        "estimated_credits": estimate_refresh_credits(len(frame)),
        "credits_used_reported": client.credits_used,
        "credits_remaining": client.credits_remaining,
        "official_status": official_status,
        "referee_provider": "SportQuanta" if referee_cache else None,
        "referee_seasons_loaded": sorted(referee_cache),
        "referee_feed_errors": referee_feed_errors,
        "feed_errors": feed_errors,
        "unavailable_inputs": unavailable_inputs,
    }
    return frame, meta
