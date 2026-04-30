# -*- coding: utf-8 -*-

import json
import re
from typing import Any, Dict, List
from urllib.parse import urljoin

from parsel import Selector


def clean_text(value: str) -> str:
    return re.sub(r"\s+", " ", (value or "")).strip()


def first_text(selector: Selector, xpath_expr: str) -> str:
    return clean_text(selector.xpath(xpath_expr).get(default=""))


def abs_url(base: str, href: str) -> str:
    if not href:
        return ""
    return urljoin(base, href)


def dedup_by_key(items: List[Dict[str, Any]], key: str) -> List[Dict[str, Any]]:
    seen = set()
    result: List[Dict[str, Any]] = []
    for item in items:
        value = item.get(key)
        if not value or value in seen:
            continue
        seen.add(value)
        result.append(item)
    return result


def extract_json_from_js(js_text: str, var_name: str) -> Dict[str, Any]:
    match = re.search(rf"{re.escape(var_name)}\s*=\s*(\{{.*\}})", js_text, re.S)
    if not match:
        return {}
    try:
        return json.loads(match.group(1))
    except json.JSONDecodeError:
        return {}
