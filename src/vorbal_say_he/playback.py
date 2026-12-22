"""Plays a list of recordings on a Vorbal call (Session) or Room."""

from __future__ import annotations

import json
import urllib.request

DEFAULT_BASE_URL = "https://api.vorbal.io"


def playback_body(urls: list[str]) -> dict:
    """The body of ``playback/play`` for a playlist. Vorbal plays the URLs in order."""
    if not urls:
        raise ValueError("urls must not be empty")
    return {"type": "files", "urls": list(urls)}


def play(
    api_key: str,
    app_uuid: str,
    urls: list[str],
    *,
    session_uuid: str | None = None,
    room_id: str | None = None,
    idempotency_key: str | None = None,
    base_url: str = DEFAULT_BASE_URL,
    timeout: float = 10.0,
) -> dict:
    """Plays ``urls`` in a Session or in a Room. A new playback replaces the current one.

    Give exactly one of ``session_uuid`` and ``room_id``. Returns the response JSON.
    Raises ``urllib.error.HTTPError`` when Vorbal refuses the request.
    """
    if (session_uuid is None) == (room_id is None):
        raise ValueError("give exactly one of session_uuid and room_id")
    target = f"sessions/{session_uuid}" if session_uuid else f"rooms/{room_id}"
    url = f"{base_url.rstrip('/')}/v1/apps/{app_uuid}/{target}/playback/play"
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    if idempotency_key:
        headers["Idempotency-Key"] = idempotency_key
    data = json.dumps(playback_body(urls)).encode()
    request = urllib.request.Request(url, data=data, headers=headers, method="POST")
    with urllib.request.urlopen(request, timeout=timeout) as response:
        raw = response.read()
    return json.loads(raw) if raw else {}
