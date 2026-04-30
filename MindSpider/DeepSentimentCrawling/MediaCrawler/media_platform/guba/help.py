# -*- coding: utf-8 -*-

import json
import re
from typing import Dict, List

from parsel import Selector

from media_platform.dom_helpers import abs_url, clean_text, dedup_by_key


class GuBaExtractor:
    base_url = "https://guba.eastmoney.com"

    def extract_search_from_jsonp(self, jsonp_text: str, keyword: str) -> List[Dict]:
        match = re.search(r"\((\{.*\})\)\s*$", jsonp_text.strip(), re.S)
        if not match:
            return []
        payload = json.loads(match.group(1))
        result = payload.get("result", {}).get("gubaArticleWeb", [])
        notes: List[Dict] = []
        for item in result:
            note_id = str(item.get("id", ""))
            notes.append(
                {
                    "note_id": note_id,
                    "title": clean_text(item.get("title", "")),
                    "desc": clean_text(re.sub(r"<[^>]+>", "", item.get("content", ""))),
                    "note_url": item.get("url", ""),
                    "publish_time": item.get("createTime", ""),
                    "user_nickname": "",
                    "user_link": "",
                    "ip_location": "",
                    "source_keyword": keyword,
                }
            )
        return notes

    def extract_search_from_html(self, page_url: str, html: str, keyword: str) -> List[Dict]:
        selector = Selector(text=html)
        notes: List[Dict] = []
        for anchor in selector.xpath("//a[contains(@href,'/news,') and contains(@href,'.html')]"):
            href = anchor.xpath("./@href").get(default="")
            note_url = abs_url(self.base_url, href)
            if not note_url:
                continue
            match = re.search(r",(\d+)\.html", note_url)
            note_id = match.group(1) if match else ""
            if not note_id:
                continue
            title = clean_text("".join(anchor.xpath(".//text()").getall()))
            if not title:
                title = clean_text(anchor.xpath("./@title").get(default=""))
            if not title:
                continue
            notes.append(
                {
                    "note_id": note_id,
                    "title": title,
                    "desc": title[:500],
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
        note_id = page_url.rstrip("/").split(",")[-1].split(".")[0]
        title = clean_text(selector.xpath("//title/text()").get(default=""))
        desc = clean_text("".join(selector.xpath("//div[contains(@class,'newstext')]//text()").getall()))
        if not desc:
            script_json = self.extract_post_article_json(html)
            desc = clean_text(re.sub(r"<[^>]+>", "", script_json.get("post_content", "")))
            title = title or clean_text(script_json.get("post_title", ""))
        user_link = abs_url(
            self.base_url, selector.xpath("//div[contains(@class,'author-info')]//a[1]/@href").get(default="")
        )
        user_nickname = clean_text(selector.xpath("//div[contains(@class,'author-info')]//a[contains(@class,'name')]/text()").get(default=""))
        publish_time = clean_text(selector.xpath("//div[contains(@class,'author-info')]//div[contains(@class,'time')]/text()").get(default=""))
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

    def extract_post_article_json(self, html: str) -> Dict:
        match = re.search(r"var post_article=(\{.*?\})</script>", html, re.S)
        if not match:
            return {}
        try:
            return json.loads(match.group(1))
        except json.JSONDecodeError:
            return {}

    def extract_note_comments(self, page_url: str, html: str, note: Dict) -> List[Dict]:
        selector = Selector(text=html)
        comments: List[Dict] = []
        for index, item in enumerate(selector.xpath("//*[contains(@class,'reply') and .//text()]"), 1):
            content = clean_text("".join(item.xpath(".//text()").getall()))
            if len(content) < 4:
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
        return []
