import os
from typing import Any, Dict, Optional

try:
    from olostep import Olostep
except ImportError:
    Olostep = None


def fetch_live_agri_context(
    crop: str,
    district: str,
    scheme_hint: str,
    api_key: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Fetches live web context using Olostep when an API key is provided.
    Falls back safely when no key is entered or if a network/API error occurs.
    """
    key = (api_key or os.getenv("OLOSTEP_API_KEY") or "").strip()
    if not key or Olostep is None:
        return {
            "enabled": False,
            "live": False,
            "summary": "Offline/curated rules active (no Olostep API key entered).",
            "sources": [],
        }

    task = (
        f"Provide a concise, factual update for a farmer in {district}, Maharashtra "
        f"growing {crop} regarding {scheme_hint} and current mandi/relief information."
    )

    try:
        client = Olostep(api_key=key)
        res = client.answers.create(task=task)

        answer_text = getattr(res, "answer", None)
        if not answer_text and getattr(res, "result", None):
            answer_text = getattr(res.result, "answer", None) or getattr(res.result, "json_content", None)

        sources = list(getattr(res, "sources", None) or getattr(getattr(res, "result", None), "sources", None) or [])

        if not answer_text or not str(answer_text).strip():
            return {
                "enabled": True,
                "live": False,
                "summary": "Live lookup returned no update; using built-in curated rules.",
                "sources": sources[:3],
            }

        return {
            "enabled": True,
            "live": True,
            "summary": str(answer_text).strip(),
            "sources": sources[:3],
        }

    except Exception as exc:
        return {
            "enabled": True,
            "live": False,
            "summary": f"Offline fallback active (Olostep unavailable: {type(exc).__name__}).",
            "sources": [],
        }
