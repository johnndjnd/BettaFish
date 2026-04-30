# -*- coding: utf-8 -*-

import re
from typing import Dict, List

from parsel import Selector

from media_platform.dom_helpers import abs_url, clean_text, dedup_by_key


class CailianSheExtractor:
    base_url = "https://www.cls.cn"

    def extract_search_notes(self, page_url: str, html: str, keyword: str) -> List[Dict]:
        selector = Selector(text=html)
        notes: List[Dict] = []
        for href in selector.xpath("//a[contains(@href,'/detail/')]/@href").getall():
            note_url = abs_url(self.base_url, href)
            note_id = href.split("/detail/")[-1].split("?")[0]
            title = clean_text("".join(selector.xpath(f"//a[@href='{href}']//text()").getall()))
            notes.append(
                {
                    "note_id": note_id,
                    "title": title or note_id,
                    "desc": title,
                    "note_url": note_url,
                    "publish_time": "",
                    "user_nickname": "",
                    "user_link": "",
                    "ip_location": "",
                    "source_keyword": keyword,
                }
            )
        if not notes:
            for note_id in re.findall(r"/detail/(\d+)", html):
                notes.append(
                    {
                        "note_id": note_id,
                        "title": note_id,
                        "desc": "",
                        "note_url": f"{self.base_url}/detail/{note_id}",
                        "publish_time": "",
                        "user_nickname": "",
                        "user_link": "",
                        "ip_location": "",
                        "source_keyword": keyword,
                    }
                )
        return dedup_by_key(notes, "note_id")

    def extract_note_detail(self, page_url: str, html: str) -> Dict:
        selector = Selector(text=html)
        note_id = page_url.split("/detail/")[-1].split("?")[0]
        title = clean_text(
            selector.xpath("//h1/text()").get(default="")
            or selector.xpath("//title/text()").get(default="")
            or selector.xpath("//meta[@property='og:title']/@content").get(default="")
        )
        desc = clean_text(
            "".join(selector.xpath("//article//text()").getall())
            or "".join(selector.xpath("//div[contains(@class,'article')]//text()").getall())
            or selector.xpath("//meta[@name='description']/@content").get(default="")
        )
        publish_time = clean_text(
            selector.xpath("//*[contains(@class,'time')][1]//text()").get(default="")
        )
        user_nickname = clean_text(
            selector.xpath("//*[contains(@class,'author')][1]//text()").get(default="")
        )
        user_link = abs_url(
            self.base_url, selector.xpath("//a[contains(@href,'/user/')][1]/@href").get(default="")
        )
        return {
            "note_id": note_id,
            "title": title or note_id,
            "desc": desc[:5000],
            "note_url": page_url,
            "publish_time": publish_time,
            "user_nickname": user_nickname,
            "user_link": user_link,
            "ip_location": "",
        }

    def extract_note_comments(self, page_url: str, html: str, note: Dict) -> List[Dict]:
        selector = Selector(text=html)
        comments: List[Dict] = []
        for index, item in enumerate(selector.xpath("//*[contains(@class,'comment') and .//text()]"), 1):
            content = clean_text("".join(item.xpath(".//text()").getall()))
            if len(content) < 3:
                continue
            comments.append(
                {
                    "comment_id": f"{note.get('note_id','')}_{index}",
                    "note_id": note.get("note_id", ""),
                    "content": content[:1000],
                    "publish_time": "",
                    "user_nickname": clean_text("".join(item.xpath(".//a[1]//text()").getall())),
                    "user_link": "",
                    "parent_comment_id": "",
                    "ip_location": "",
                }
            )
        return comments

    def extract_creator(self, creator_url: str, html: str) -> Dict:
        selector = Selector(text=html)
        user_id = creator_url.rstrip("/").split("/")[-1]
        nickname = clean_text(selector.xpath("//title/text()").get(default=""))
        return {
            "user_id": user_id,
            "nickname": nickname or user_id,
            "user_link": creator_url,
            "avatar": "",
            "desc": "",
            "follows": 0,
            "fans": 0,
            "ip_location": "",
        }

    def extract_creator_notes(self, creator_url: str, html: str) -> List[Dict]:
        creator = self.extract_creator(creator_url, html)
        return self.extract_search_notes(creator_url, html, creator.get("nickname", ""))
