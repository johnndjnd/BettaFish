# -*- coding: utf-8 -*-

import json
import time
from typing import Dict, List
from urllib.parse import quote

from media_platform.dom_base import DomApiClient


class GuBaClient(DomApiClient):
    base_url = "https://guba.eastmoney.com"
    search_api = "https://search-api-web.eastmoney.com/search/jsonp"

    async def get_notes_by_keyword(self, keyword: str, page: int, page_size: int) -> List[Dict]:
        search_url = f"https://so.eastmoney.com/tiezi/s?keyword={quote(keyword)}&pageindex={page}"
        html_notes: List[Dict] = []
        try:
            html = await self.get_html(
                search_url, wait_selector="a[href*='guba.eastmoney.com/news,']"
            )
            html_notes = self.extractor.extract_search_from_html(search_url, html, keyword)
        except Exception:
            pass
        if html_notes:
            return html_notes

        timestamp = int(time.time() * 1000)
        callback = f"jQuery{timestamp}_{timestamp}"
        param = {
            "uid": "",
            "keyword": keyword,
            "type": ["gubaArticleWeb"],
            "client": "web",
            "clientVersion": "curr",
            "clientType": "web",
            "param": {
                "gubaArticleWeb": {
                    "pageSize": page_size,
                    "pageIndex": page,
                    "postTag": "",
                    "preTag": "",
                    "sortOrder": 2,
                }
            },
        }
        params = {"cb": callback, "param": json.dumps(param, ensure_ascii=False), "_": timestamp}
        response = await self.request(
            "GET",
            self.search_api,
            params=params,
            headers={
                "Referer": search_url,
                "Origin": "https://so.eastmoney.com",
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
            },
        )
        notes = self.extractor.extract_search_from_jsonp(response.text, keyword)
        return notes

    async def get_note_detail(self, note_url: str) -> Dict:
        html = await self.get_html(note_url)
        return self.extractor.extract_note_detail(note_url, html)

    async def get_note_comments(self, note: Dict, max_count: int) -> List[Dict]:
        html = await self.get_html(note.get("note_url", ""))
        return self.extractor.extract_note_comments(note.get("note_url", ""), html, note)[:max_count]

    async def get_creator(self, creator_url: str) -> Dict:
        html = await self.get_html(creator_url)
        return self.extractor.extract_creator(creator_url, html)

    async def get_creator_notes(self, creator_url: str, max_count: int) -> List[Dict]:
        html = await self.get_html(creator_url)
        return self.extractor.extract_creator_notes(creator_url, html)[:max_count]
