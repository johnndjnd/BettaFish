# -*- coding: utf-8 -*-

import re
from typing import Dict, List

from parsel import Selector

from media_platform.dom_helpers import abs_url, clean_text, dedup_by_key


class JiuYangGongSheExtractor:
    base_url = "https://www.jiuyangongshe.com"

    def extract_search_notes(self, page_url: str, html: str, keyword: str) -> List[Dict]:
        selector = Selector(text=html)
        notes: List[Dict] = []
        for anchor in selector.xpath("//a[contains(@href,'/a/')]"):
            href = anchor.xpath("./@href").get(default="")
            note_url = abs_url(self.base_url, href)
            note_id = href.split("/a/")[-1].split("?")[0] if "/a/" in href else ""
            title = clean_text("".join(anchor.xpath(".//span/text()").getall()))
            excerpt = clean_text("".join(anchor.xpath(".//text()").getall()))
            if not note_id or not title:
                continue
            notes.append(
                {
                    "note_id": note_id,
                    "title": title,
                    "desc": excerpt[:500],
                    "note_url": note_url,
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
        note_id = page_url.split("/a/")[-1].split("?")[0]
        title = clean_text(
            selector.xpath("//div[contains(@class,'fs28-bold')]/text()").get(default="")
            or selector.xpath("//title/text()").get(default="")
        )
        desc = clean_text("".join(selector.xpath("//section//text()").getall()))
        user_link = abs_url(
            self.base_url, selector.xpath("//a[contains(@href,'/u/')][1]/@href").get(default="")
        )
        user_nickname = clean_text(
            selector.xpath("//div[contains(@class,'username-box')]//div[contains(@class,'name')]//text()").get(default="")
        )
        publish_time = clean_text(
            selector.xpath("//div[contains(@class,'username-box')]//*[contains(@class,'fs13')]/text()").get(default="")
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
        for index, item in enumerate(selector.xpath("//div[contains(@class,'commentContent')]"), 1):
            content = clean_text("".join(item.xpath(".//text()").getall()))
            if not content:
                continue
            parent = item.xpath("./ancestor::li[1]")
            user_link = abs_url(self.base_url, parent.xpath(".//a[contains(@href,'/u/')][1]/@href").get(default=""))
            user_nickname = clean_text(parent.xpath(".//a[contains(@href,'/u/')][1]/text()").get(default=""))
            comment_id = f"{note.get('note_id','')}_{index}"
            comments.append(
                {
                    "comment_id": comment_id,
                    "note_id": note.get("note_id", ""),
                    "content": content,
                    "publish_time": "",
                    "user_nickname": user_nickname,
                    "user_link": user_link,
                    "parent_comment_id": "",
                    "ip_location": "",
                }
            )
        return comments

    def extract_creator(self, creator_url: str, html: str) -> Dict:
        selector = Selector(text=html)
        user_id_match = re.search(r"/u/([^/?]+)", creator_url)
        user_id = user_id_match.group(1) if user_id_match else creator_url
        nickname = clean_text(selector.xpath("//title/text()").get(default="")).replace(" - 韭研公社", "")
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
