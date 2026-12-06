from __future__ import annotations

import os
from typing import Any


def fetch_live_scheme_and_mandi_context(
    district: str,
    crop: str,
    api_key: str | None = None,
) -> dict[str, Any]:
    """
    Fetches live scheme & mandi context via Olostep when an API key is explicitly passed.
    Falls back cleanly to curated offline guidance so zero credits are spent when unchecked.
    """
    key = (api_key or "").strip()
    offline_fallback: dict[str, Any] = {
        "live": False,
        "summary": (
            f"Offline/curated Maharashtra guidance active for {crop} in {district}. "
            "Check PMFBY (72-hour crop loss reporting via 14447), PM-KISAN e-KYC, "
            "and local APMC/e-NAM mandi bulletins with a Krishi Sevak."
        ),
        "sources": [
            {"title": "PMFBY Official Portal", "url": "https://pmfby.gov.in/"},
            {"title": "PM-KISAN Portal", "url": "https://pmkisan.gov.in/"},
            {"title": "e-NAM National Agriculture Market", "url": "https://enam.gov.in/"},
        ],
    }

    if not key:
        return offline_fallback

    try:
        from olostep import Olostep

        client = Olostep(api_key=key)
        query = (
            f"Latest Maharashtra government agricultural relief scheme PMFBY compensation "
            f"and {crop} mandi market update for {district} district"
        )
        result = client.answers.create(task=query)
        answer_text = (
            getattr(result, "answer", None)
            or getattr(result, "result", None)
            or getattr(result, "text", None)
            or str(result)
        ).strip()

        raw_sources = getattr(result, "sources", None) or []
        sources: list[dict[str, str]] = []
        for s in raw_sources[:4]:
            if isinstance(s, dict):
                sources.append({"title": s.get("title") or s.get("url", "Source"), "url": s.get("url", "")})
            else:
                url = getattr(s, "url", "")
                title = getattr(s, "title", None) or url
                if url:
                    sources.append({"title": title, "url": url})

        if not sources:
            sources = offline_fallback["sources"]

        return {
            "live": True,
            "summary": answer_text or offline_fallback["summary"],
            "sources": sources,
        }
    except Exception:
        return offline_fallback
