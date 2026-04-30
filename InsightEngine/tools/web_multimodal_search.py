"""
Bocha web multimodal search adapter.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from loguru import logger

try:
    from MediaEngine.tools.search import (
        BochaMultimodalSearch,
        bocha_response_to_search_result_dicts,
    )
except Exception as e:  # pragma: no cover
    BochaMultimodalSearch = None  # type: ignore
    bocha_response_to_search_result_dicts = None  # type: ignore
    _import_error = e
else:
    _import_error = None


@dataclass
class WebMultimodalSearchResult:
    query: str
    items: List[Dict[str, Any]]


def web_multimodal_search(
    query: str,
    api_key: str,
    base_url: Optional[str] = None,
    max_webpages: int = 6,
    max_images: int = 4,
) -> WebMultimodalSearchResult:
    if _import_error is not None or BochaMultimodalSearch is None or bocha_response_to_search_result_dicts is None:
        raise RuntimeError(f"Bocha multimodal search adapter import failed: {_import_error}")

    normalized_query = str(query or "").strip()
    if not normalized_query:
        return WebMultimodalSearchResult(query="", items=[])

    client = BochaMultimodalSearch(api_key=api_key)
    if base_url:
        try:
            client.BOCHA_BASE_URL = base_url  # type: ignore[attr-defined]
        except Exception:
            pass

    logger.info(f"  → 网络多模态检索(Bocha): {normalized_query}")
    resp = client.comprehensive_search(query=normalized_query, max_results=max(max_webpages, 10))
    if not resp:
        return WebMultimodalSearchResult(query=normalized_query, items=[])

    raw_items = bocha_response_to_search_result_dicts(
        resp,
        max_webpages=max_webpages,
        max_images=max_images,
    )
    items: List[Dict[str, Any]] = []
    for item in raw_items:
        if not isinstance(item, dict):
            continue
        out = dict(item)
        out.setdefault("platform", "Bocha")
        out.setdefault("content_type", "web_multimodal")
        items.append(out)

    return WebMultimodalSearchResult(query=normalized_query, items=items)
