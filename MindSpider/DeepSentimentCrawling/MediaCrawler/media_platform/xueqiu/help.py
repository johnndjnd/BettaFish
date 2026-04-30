# -*- coding: utf-8 -*-

import re
from typing import Dict, List

from parsel import Selector

from media_platform.dom_helpers import clean_text, dedup_by_key


class XueQiuExtractor:
    base_url = "https://xueqiu.com"

    def extract_search_notes(self, page_url: str, html: str, keyword: str) -> List[Dict]:
        selector = Selector(text=html)
        notes: List[Dict] = []
        hrefs = selector.xpath("//a[contains(@href,'/S/') or contains(@href,'/status/') or contains(@href,'/timeline')]/@href").getall()
        if not hrefs:
            hrefs = re.findall(r"https://xueqiu\.com/\d+/\d+", html)
        for href in hrefs:
            if href.startswith("//"):
                href = "https:" + href
            if href.startswith("/"):
                href = self.base_url + href
            match = re.search(r"/(\d+)$", href)
            note_id = match.group(1) if match else href
            text = clean_text(
                "".join(
                    selector.xpath(f"//a[@href='{href}']//text()").getall()
                    or selector.xpath(f"//a[@href='{href.replace('https://xueqiu.com', '')}']//text()").getall()
                )
            )
            notes.append(
                {
                    "note_id": note_id,
                    "title": text[:120] or note_id,
                    "desc": text[:500],
                    "note_url": href,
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
        title = clean_text(
            selector.xpath("//meta[@property='og:title']/@content").get(default="")
            or selector.xpath("//title/text()").get(default="")
        )
        desc = clean_text(
            selector.xpath("//meta[@property='og:description']/@content").get(default="")
            or "".join(selector.xpath("//article//text()").getall())
            or "".join(selector.xpath("//div[contains(@class,'status')]//text()").getall())
        )
        note_id_match = re.search(r"/(\d+)$", page_url)
        note_id = note_id_match.group(1) if note_id_match else page_url
        return {
            "note_id": note_id,
            "title": title or note_id,
            "desc": desc[:5000],
            "note_url": page_url,
            "publish_time": "",
            "user_nickname": "",
            "user_link": "",
            "ip_location": "",
        }

    def extract_note_comments(self, page_url: str, html: str, note: Dict) -> List[Dict]:
        selector = Selector(text=html)
        comments: List[Dict] = []
        for index, item in enumerate(selector.xpath("//*[contains(@class,'comment') and .//text()]"), 1):
            content = clean_text("".join(item.xpath(".//text()").getall()))
            if len(content) < 3:
                continue
            user_nickname = clean_text("".join(item.xpath(".//a[1]//text()").getall()))
            comments.append(
                {
                    "comment_id": f"{note.get('note_id','')}_{index}",
                    "note_id": note.get("note_id", ""),
                    "content": content[:1000],
                    "publish_time": "",
                    "user_nickname": user_nickname,
                    "user_link": "",
                    "parent_comment_id": "",
                    "ip_location": "",
                }
            )
        return comments

    def extract_creator(self, creator_url: str, html: str) -> Dict:
        selector = Selector(text=html)
        user_id = creator_url.rstrip("/").split("/")[-1]
        nickname = clean_text(
            selector.xpath("//meta[@property='og:title']/@content").get(default="")
            or selector.xpath("//title/text()").get(default="")
        )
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
# -*- coding: utf-8 -*-

import re
from typing import Dict, List

from parsel import Selector

from media_platform.dom_helpers import clean_text, dedup_by_key


class XueQiuExtractor:
    base_url = "https://xueqiu.com"

    def extract_search_notes(self, page_url: str, html: str, keyword: str) -> List[Dict]:
        selector = Selector(text=html)
        notes: List[Dict] = []
        hrefs = selector.xpath("//a[contains(@href,'/S/') or contains(@href,'/status/') or contains(@href,'/timeline')]/@href").getall()
        if not hrefs:
            hrefs = re.findall(r"https://xueqiu\.com/\d+/\d+", html)
        for href in hrefs:
            if href.startswith("//"):
                href = "https:" + href
            if href.startswith("/"):
                href = self.base_url + href
            match = re.search(r"/(\d+)$", href)
            note_id = match.group(1) if match else href
            text = clean_text(
                "".join(
                    selector.xpath(f"//a[@href='{href}']//text()").getall()
                    or selector.xpath(f"//a[@href='{href.replace('https://xueqiu.com', '')}']//text()").getall()
                )
            )
            notes.append(
                {
                    "note_id": note_id,
                    "title": text[:120] or note_id,
                    "desc": text[:500],
                    "note_url": href,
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
        title = clean_text(
            selector.xpath("//meta[@property='og:title']/@content").get(default="")
            or selector.xpath("//title/text()").get(default="")
        )
        desc = clean_text(
            selector.xpath("//meta[@property='og:description']/@content").get(default="")
            or "".join(selector.xpath("//article//text()").getall())
            or "".join(selector.xpath("//div[contains(@class,'status')]//text()").getall())
        )
        note_id_match = re.search(r"/(\d+)$", page_url)
        note_id = note_id_match.group(1) if note_id_match else page_url
        return {
            "note_id": note_id,
            "title": title or note_id,
            "desc": desc[:5000],
            "note_url": page_url,
            "publish_time": "",
            "user_nickname": "",
            "user_link": "",
            "ip_location": "",
        }

    def extract_note_comments(self, page_url: str, html: str, note: Dict) -> List[Dict]:
        selector = Selector(text=html)
        comments: List[Dict] = []
        for index, item in enumerate(selector.xpath("//*[contains(@class,'comment') and .//text()]"), 1):
            content = clean_text("".join(item.xpath(".//text()").getall()))
            if len(content) < 3:
                continue
            user_nickname = clean_text("".join(item.xpath(".//a[1]//text()").getall()))
            comments.append(
                {
                    "comment_id": f"{note.get('note_id','')}_{index}",
                    "note_id": note.get("note_id", ""),
                    "content": content[:1000],
                    "publish_time": "",
                    "user_nickname": user_nickname,
                    "user_link": "",
                    "parent_comment_id": "",
                    "ip_location": "",
                }
            )
        return comments

    def extract_creator(self, creator_url: str, html: str) -> Dict:
        selector = Selector(text=html)
        user_id = creator_url.rstrip("/").split("/")[-1]
        nickname = clean_text(
            selector.xpath("//meta[@property='og:title']/@content").get(default="")
            or selector.xpath("//title/text()").get(default="")
        )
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
