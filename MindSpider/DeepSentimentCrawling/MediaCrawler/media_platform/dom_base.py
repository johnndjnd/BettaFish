# -*- coding: utf-8 -*-

import asyncio
import os
from typing import Dict, List, Optional

import httpx
from playwright.async_api import (
    BrowserContext,
    BrowserType,
    Page,
    Playwright,
    async_playwright,
)

import config
from base.base_crawler import AbstractApiClient, AbstractCrawler
from tools import utils
from tools.cdp_browser import CDPBrowserManager
from var import crawler_type_var, source_keyword_var


class DomApiClient(AbstractApiClient):
    def __init__(self, page: Page, extractor) -> None:
        self.page = page
        self.extractor = extractor

    async def request(self, method, url, **kwargs):
        timeout = kwargs.pop("timeout", 20)
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.request(method, url, **kwargs)
            response.raise_for_status()
            return response

    async def update_cookies(self, browser_context: BrowserContext):
        cookie_str, _ = utils.convert_cookies(await browser_context.cookies())
        await self.page.set_extra_http_headers({"cookie": cookie_str})

    async def pong(self, browser_context: BrowserContext) -> bool:
        return bool(await browser_context.cookies())

    async def get_html(self, url: str, wait_selector: str = "") -> str:
        await self.page.goto(url, wait_until="domcontentloaded")
        await self.page.wait_for_load_state("domcontentloaded")
        if wait_selector:
            try:
                await self.page.wait_for_selector(wait_selector, timeout=5000)
            except Exception:
                pass
        try:
            return await self.page.content()
        except Exception as ex:
            await self.page.wait_for_load_state("networkidle")
            return await self.page.content()


class BaseDomCrawler(AbstractCrawler):
    platform_name: str = ""
    index_url: str = ""
    search_page_size: int = 20
    client_cls = DomApiClient
    extractor_cls = object
    store_module = None
    specified_url_config_key: str = ""
    creator_url_config_key: str = ""

    def __init__(self) -> None:
        self.user_agent = utils.get_user_agent()
        self.context_page: Optional[Page] = None
        self.browser_context: Optional[BrowserContext] = None
        self.client = None
        self.cdp_manager: Optional[CDPBrowserManager] = None
        self.extractor = self.extractor_cls()

    async def start(self):
        async with async_playwright() as playwright:
            if config.ENABLE_CDP_MODE:
                self.browser_context = await self.launch_browser_with_cdp(
                    playwright, None, self.user_agent, headless=config.CDP_HEADLESS
                )
            else:
                self.browser_context = await self.launch_browser(
                    playwright.chromium, None, self.user_agent, headless=config.HEADLESS
                )
            self.context_page = await self.browser_context.new_page()
            self.client = self.client_cls(self.context_page, self.extractor)
            crawler_type_var.set(config.CRAWLER_TYPE)
            if config.CRAWLER_TYPE == "search":
                await self.search()
            elif config.CRAWLER_TYPE == "detail":
                await self.get_specified_notes()
            elif config.CRAWLER_TYPE == "creator":
                await self.get_creators_and_notes()
            utils.logger.info(f"[{self.platform_name}.start] Crawler finished")

    async def search(self):
        for keyword in config.KEYWORDS.split(","):
            keyword = keyword.strip()
            if not keyword:
                continue
            source_keyword_var.set(keyword)
            page = max(1, config.START_PAGE)
            collected = 0
            seen_note_urls = set()
            while collected < config.CRAWLER_MAX_NOTES_COUNT:
                notes = await self.client.get_notes_by_keyword(
                    keyword=keyword, page=page, page_size=self.search_page_size
                )
                if not notes:
                    break
                fresh_notes = []
                for note in notes:
                    note_url = note.get("note_url", "")
                    if note_url and note_url in seen_note_urls:
                        continue
                    if note_url:
                        seen_note_urls.add(note_url)
                    fresh_notes.append(note)
                if not fresh_notes:
                    break
                for note in fresh_notes:
                    await self.store_module.update_note(note)
                await self.get_specified_notes([n.get("note_url", "") for n in fresh_notes])
                collected += len(fresh_notes)
                page += 1
                await asyncio.sleep(config.CRAWLER_MAX_SLEEP_SEC)

    async def get_specified_notes(self, note_url_list: Optional[List[str]] = None):
        if note_url_list is None:
            note_url_list = getattr(config, self.specified_url_config_key, [])
        note_url_list = [url for url in note_url_list if url]
        if not note_url_list:
            return
        semaphore = asyncio.Semaphore(config.MAX_CONCURRENCY_NUM)
        tasks = [
            self.get_note_detail_async_task(note_url=url, semaphore=semaphore)
            for url in note_url_list
        ]
        details = await asyncio.gather(*tasks)
        detail_items = [item for item in details if item]
        if config.ENABLE_GET_COMMENTS:
            await self.batch_get_note_comments(detail_items)

    async def get_note_detail_async_task(
        self, note_url: str, semaphore: asyncio.Semaphore
    ):
        async with semaphore:
            try:
                detail = await self.client.get_note_detail(note_url)
                if not detail:
                    return None
                await self.store_module.update_note(detail)
                await asyncio.sleep(config.CRAWLER_MAX_SLEEP_SEC)
                return detail
            except Exception as ex:
                utils.logger.error(
                    f"[{self.platform_name}.get_note_detail_async_task] err: {ex}"
                )
                return None

    async def batch_get_note_comments(self, note_detail_list: List[Dict]):
        if not config.ENABLE_GET_COMMENTS:
            return
        for note in note_detail_list:
            note_id = note.get("note_id", "")
            if not note_id:
                continue
            comments = await self.client.get_note_comments(
                note, max_count=config.CRAWLER_MAX_COMMENTS_COUNT_SINGLENOTES
            )
            await self.store_module.batch_update_note_comments(note_id, comments)

    async def get_creators_and_notes(self):
        creator_urls = getattr(config, self.creator_url_config_key, [])
        for creator_url in creator_urls:
            creator = await self.client.get_creator(creator_url)
            if creator:
                await self.store_module.save_creator(creator)
            notes = await self.client.get_creator_notes(
                creator_url, max_count=config.CRAWLER_MAX_NOTES_COUNT
            )
            for note in notes:
                await self.store_module.update_note(note)
            if config.ENABLE_GET_COMMENTS:
                await self.batch_get_note_comments(notes)

    async def launch_browser(
        self,
        chromium: BrowserType,
        playwright_proxy: Optional[Dict],
        user_agent: Optional[str],
        headless: bool = True,
    ) -> BrowserContext:
        if config.SAVE_LOGIN_STATE:
            user_data_dir = os.path.join(
                os.getcwd(), "browser_data", config.USER_DATA_DIR % config.PLATFORM
            )
            return await chromium.launch_persistent_context(
                user_data_dir=user_data_dir,
                accept_downloads=True,
                headless=headless,
                proxy=playwright_proxy,  # type: ignore[arg-type]
                viewport={"width": 1920, "height": 1080},
                user_agent=user_agent,
                channel="chrome",
            )
        browser = await chromium.launch(
            headless=headless,
            proxy=playwright_proxy,  # type: ignore[arg-type]
            channel="chrome",
        )
        return await browser.new_context(
            viewport={"width": 1920, "height": 1080}, user_agent=user_agent
        )

    async def launch_browser_with_cdp(
        self,
        playwright: Playwright,
        playwright_proxy: Optional[Dict],
        user_agent: Optional[str],
        headless: bool = True,
    ) -> BrowserContext:
        try:
            self.cdp_manager = CDPBrowserManager()
            return await self.cdp_manager.launch_and_connect(
                playwright=playwright,
                playwright_proxy=playwright_proxy,
                user_agent=user_agent,
                headless=headless,
            )
        except Exception as ex:
            utils.logger.warning(
                f"[{self.platform_name}.launch_browser_with_cdp] fallback due to: {ex}"
            )
            return await self.launch_browser(
                playwright.chromium, playwright_proxy, user_agent, headless
            )
