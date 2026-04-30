"""
Database healthcheck utilities for startup diagnostics.
"""

from __future__ import annotations

import asyncio
from typing import Dict, List, Tuple

from loguru import logger


def _mask_secret(value: str) -> str:
    if not value:
        return ""
    if len(value) <= 2:
        return "*" * len(value)
    return f"{value[0]}***{value[-1]}"


def _load_db_configs() -> Tuple[Dict[str, str], Dict[str, str]]:
    from config import settings as app_settings
    from InsightEngine.utils.config import settings as insight_settings

    app_conf = {
        "DB_DIALECT": str(getattr(app_settings, "DB_DIALECT", "") or ""),
        "DB_HOST": str(getattr(app_settings, "DB_HOST", "") or ""),
        "DB_PORT": str(getattr(app_settings, "DB_PORT", "") or ""),
        "DB_USER": str(getattr(app_settings, "DB_USER", "") or ""),
        "DB_PASSWORD": str(getattr(app_settings, "DB_PASSWORD", "") or ""),
        "DB_NAME": str(getattr(app_settings, "DB_NAME", "") or ""),
        "DB_CHARSET": str(getattr(app_settings, "DB_CHARSET", "") or ""),
    }
    insight_conf = {
        "DB_DIALECT": str(getattr(insight_settings, "DB_DIALECT", "") or ""),
        "DB_HOST": str(getattr(insight_settings, "DB_HOST", "") or ""),
        "DB_PORT": str(getattr(insight_settings, "DB_PORT", "") or ""),
        "DB_USER": str(getattr(insight_settings, "DB_USER", "") or ""),
        "DB_PASSWORD": str(getattr(insight_settings, "DB_PASSWORD", "") or ""),
        "DB_NAME": str(getattr(insight_settings, "DB_NAME", "") or ""),
        "DB_CHARSET": str(getattr(insight_settings, "DB_CHARSET", "") or ""),
    }
    return app_conf, insight_conf


def _diff_configs(left: Dict[str, str], right: Dict[str, str]) -> List[str]:
    diffs: List[str] = []
    for key in sorted(set(left.keys()) | set(right.keys())):
        if str(left.get(key, "")) != str(right.get(key, "")):
            diffs.append(key)
    return diffs


async def _ping_db() -> Dict[str, str]:
    from InsightEngine.utils.db import fetch_all

    rows = await fetch_all("SELECT 1 AS ok")
    if not rows:
        return {"ok": "0"}
    first = rows[0]
    return {"ok": str(first.get("ok", ""))}


def run_startup_db_healthcheck(source: str = "startup") -> bool:
    """
    Log effective DB config and run a lightweight connectivity ping.
    Returns True when DB ping succeeds.
    """
    app_conf, insight_conf = _load_db_configs()

    logger.info(
        f"[DB-Health][{source}] app config => dialect={app_conf['DB_DIALECT']} "
        f"host={app_conf['DB_HOST']} port={app_conf['DB_PORT']} user={app_conf['DB_USER']} "
        f"db={app_conf['DB_NAME']} charset={app_conf['DB_CHARSET']} "
        f"password={_mask_secret(app_conf['DB_PASSWORD'])}"
    )
    logger.info(
        f"[DB-Health][{source}] insight config => dialect={insight_conf['DB_DIALECT']} "
        f"host={insight_conf['DB_HOST']} port={insight_conf['DB_PORT']} user={insight_conf['DB_USER']} "
        f"db={insight_conf['DB_NAME']} charset={insight_conf['DB_CHARSET']} "
        f"password={_mask_secret(insight_conf['DB_PASSWORD'])}"
    )

    diff_keys = _diff_configs(app_conf, insight_conf)
    if diff_keys:
        logger.warning(f"[DB-Health][{source}] config mismatch keys: {', '.join(diff_keys)}")

    try:
        result = asyncio.run(asyncio.wait_for(_ping_db(), timeout=5.0))
        ok = result.get("ok") == "1"
        if ok:
            logger.success(f"[DB-Health][{source}] SELECT 1 succeeded")
            return True
        logger.error(f"[DB-Health][{source}] SELECT 1 returned unexpected payload: {result}")
        return False
    except Exception as exc:
        logger.error(f"[DB-Health][{source}] SELECT 1 failed: {exc}")
        return False

