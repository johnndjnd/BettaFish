# -*- coding: utf-8 -*-

from typing import Dict, List
from urllib.parse import quote

from media_platform.dom_base import DomApiClient


class CailianSheClient(DomApiClient):
    base_url = "https://www.cls.cn"

    async def get_notes_by_keyword(self, keyword: str, page: int, page_size: int) -> List[Dict]:
        url = f"{self.base_url}/searchPage?keyword={quote(keyword)}&type=all&page={page}"
        html = await self.get_html(url)
        notes = self.extractor.extract_search_notes(url, html, keyword)[:page_size]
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
