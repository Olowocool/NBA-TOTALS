"""Controlled HTTP retrieval for sources explicitly cleared in web_source_registry.

This module intentionally does not scrape arbitrary pages. Only registered HTTPS
sources marked APPROVED and automated_fetch_enabled=True can be requested.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
from typing import Optional

import requests

from web_source_registry import assert_source_fetchable


DEFAULT_TIMEOUT = (5, 20)
DEFAULT_MAX_BYTES = 10 * 1024 * 1024
ALLOWED_CONTENT_TYPES = {
    "application/json",
    "text/csv",
    "application/pdf",
    "application/octet-stream",
}


class WebCollectionError(RuntimeError):
    """Raised when a registered source cannot be safely retrieved."""


@dataclass(frozen=True)
class RetrievedPayload:
    source_id: str
    source_url: str
    retrieved_at_utc: str
    content_type: str
    sha256: str
    byte_count: int
    body: bytes


def fetch_registered_source(
    source_id: str,
    *,
    session: Optional[requests.Session] = None,
    timeout=DEFAULT_TIMEOUT,
    max_bytes: int = DEFAULT_MAX_BYTES,
) -> RetrievedPayload:
    """Retrieve a registered, approved source without following redirects.

    No credentials, cookies, arbitrary URLs, HTML pages, or unapproved sources
    are accepted. The caller is responsible for parsing the returned bytes and
    preserving the retrieval metadata alongside derived observations.
    """
    if max_bytes <= 0:
        raise ValueError("max_bytes must be positive")
    spec = assert_source_fetchable(source_id)

    client = session or requests
    try:
        response = client.get(
            spec.url,
            headers={
                "User-Agent": "NBA-Totals-Research/1.0 (source-compliant data retrieval)",
                "Accept": "application/json,text/csv,application/pdf,application/octet-stream",
            },
            timeout=timeout,
            allow_redirects=False,
            stream=True,
        )
        if 300 <= response.status_code < 400:
            raise WebCollectionError(
                f"{source_id} returned a redirect; redirects are disabled for source safety."
            )
        response.raise_for_status()

        content_type = response.headers.get("Content-Type", "").split(";", 1)[0].strip().lower()
        if content_type not in ALLOWED_CONTENT_TYPES:
            raise WebCollectionError(
                f"{source_id} returned unsupported content type: {content_type or 'missing'}."
            )

        declared_length = response.headers.get("Content-Length")
        if declared_length:
            try:
                if int(declared_length) > max_bytes:
                    raise WebCollectionError(f"{source_id} exceeds the {max_bytes}-byte limit.")
            except ValueError:
                raise WebCollectionError(f"{source_id} returned an invalid Content-Length.")

        chunks = []
        byte_count = 0
        for chunk in response.iter_content(chunk_size=64 * 1024):
            if not chunk:
                continue
            byte_count += len(chunk)
            if byte_count > max_bytes:
                raise WebCollectionError(f"{source_id} exceeds the {max_bytes}-byte limit.")
            chunks.append(chunk)

        body = b"".join(chunks)
        if not body:
            raise WebCollectionError(f"{source_id} returned an empty response.")

        return RetrievedPayload(
            source_id=source_id,
            source_url=spec.url,
            retrieved_at_utc=datetime.now(timezone.utc).isoformat(),
            content_type=content_type,
            sha256=hashlib.sha256(body).hexdigest(),
            byte_count=byte_count,
            body=body,
        )
    except WebCollectionError:
        raise
    except requests.RequestException as exc:
        raise WebCollectionError(f"Could not retrieve {source_id}: {exc}") from exc
