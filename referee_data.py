"""SportQuanta NBA referee-history adapter.

The API returns per-official season averages, not historical game-level crew
combinations. This module therefore exposes an explicitly labelled average of
the assigned officials' individual rates; it must not be described as a
crew-specific historical game average.
"""
from __future__ import annotations

import os
import re
from datetime import datetime, timezone
from statistics import mean
from typing import Any

import requests

BASE_URL = "https://api.sportquanta.com/v1/nba/referees"
TIMEOUT_SECONDS = 20


class RefereeDataError(RuntimeError):
    """Raised when SportQuanta referee history cannot be used."""


def _normalise_name(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", str(value or "").casefold())


def _number(value: Any):
    try:
        return float(value) if value is not None else None
    except (TypeError, ValueError):
        return None


def fetch_referee_season(season: int, token: str | None = None,
                         session: requests.Session | None = None) -> dict[str, Any]:
    """Fetch the complete referee population for one NBA season.

    One request per season. The endpoint requires the SportQuanta stats
    entitlement; an API token alone does not guarantee that entitlement.
    """
    api_token = (token or os.getenv("SPORTQUANTA_API_TOKEN", "")).strip()
    if not api_token:
        raise RefereeDataError(
            "SPORTQUANTA_API_TOKEN is not configured. Add it as a private "
            "environment variable; do not paste it into chat or commit it."
        )
    client = session or requests.Session()
    try:
        response = client.get(
            BASE_URL,
            params={"season": int(season), "limit": 2000},
            headers={"Authorization": f"Bearer {api_token}", "Accept": "application/json"},
            timeout=TIMEOUT_SECONDS,
        )
    except requests.RequestException as exc:
        raise RefereeDataError(f"SportQuanta referee request failed: {exc}") from exc

    try:
        payload = response.json()
    except ValueError as exc:
        raise RefereeDataError(
            f"SportQuanta referee endpoint returned non-JSON (HTTP {response.status_code})."
        ) from exc

    if response.status_code == 401:
        raise RefereeDataError("SportQuanta rejected the token (HTTP 401). Check the private token setting.")
    if response.status_code == 403:
        error = payload.get("error", {}) if isinstance(payload, dict) else {}
        code = error.get("code", "feature_not_in_plan")
        raise RefereeDataError(
            f"SportQuanta denied NBA referee statistics (HTTP 403, {code}). "
            "The workspace needs the paid stats entitlement."
        )
    if not response.ok:
        error = payload.get("error", {}) if isinstance(payload, dict) else {}
        message = error.get("message") or response.reason
        raise RefereeDataError(f"SportQuanta referee request failed (HTTP {response.status_code}): {message}")

    data = payload.get("data") if isinstance(payload, dict) else None
    if not isinstance(data, dict) or not isinstance(data.get("items"), list):
        raise RefereeDataError("SportQuanta referee response did not contain data.items.")
    items = [row for row in data["items"] if isinstance(row, dict)]
    if not items:
        raise RefereeDataError(f"SportQuanta returned no referee history for season {season}.")
    return {
        "season": int(data.get("season", season)),
        "items": items,
        "observed_at_utc": datetime.now(timezone.utc).isoformat(),
        "request_id": (payload.get("_meta") or {}).get("request_id") if isinstance(payload, dict) else None,
    }


def match_referee_history(crew_text: str, season_data: dict[str, Any]) -> dict[str, Any]:
    """Match assigned crew names to season rows and compute an official-rate proxy."""
    names = [part.strip() for part in re.split(r";|,|\\n", str(crew_text or "")) if part.strip()]
    by_name = {
        _normalise_name(row.get("refereeName")): row
        for row in season_data.get("items", [])
        if row.get("refereeName")
    }
    matched = []
    unmatched = []
    for name in names:
        key = _normalise_name(name)
        row = by_name.get(key)
        if row:
            matched.append(row)
        else:
            unmatched.append(name)

    items = season_data.get("items", [])
    foul_values = [_number(row.get("foulsPerGame")) for row in items]
    fta_values = [_number(row.get("freeThrowAttemptsPerGame")) for row in items]
    foul_values = [x for x in foul_values if x is not None]
    fta_values = [x for x in fta_values if x is not None]

    def percentile(values, q):
        if not values:
            return None
        # Linear interpolation, matching pandas' default quantile convention.
        ordered = sorted(values)
        pos = (len(ordered) - 1) * q
        low, high = int(pos), min(int(pos) + 1, len(ordered) - 1)
        return ordered[low] + (ordered[high] - ordered[low]) * (pos - low)

    fouls = [_number(row.get("foulsPerGame")) for row in matched]
    ftas = [_number(row.get("freeThrowAttemptsPerGame")) for row in matched]
    fouls = [x for x in fouls if x is not None]
    ftas = [x for x in ftas if x is not None]
    return {
        "Ref_Avg_Fouls": mean(fouls) if fouls else None,
        "Ref_Avg_FTA": mean(ftas) if ftas else None,
        "League_Ref_Foul_P75": percentile(foul_values, 0.75),
        "League_Ref_FTA_P75": percentile(fta_values, 0.75),
        "Ref_Official_Count": len(names),
        "Ref_Officials_Matched": len(matched),
        "Ref_Officials_Unmatched": "; ".join(unmatched),
        "Ref_Stats_Games_Min": min((int(row.get("games") or 0) for row in matched), default=None),
        "Ref_Stats_Season": season_data.get("season"),
        "Ref_Stats_Observed_At": season_data.get("observed_at_utc"),
        "Ref_Stats_Method": "Mean of matched officials' individual season rates; not a game-level crew average",
    }
