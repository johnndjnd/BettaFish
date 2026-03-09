import asyncio
import dataclasses
from typing import Optional, List, Dict
from playwright.async_api import Page, BrowserContext, async_playwright, BrowserType
import config
from base.base_crawler import AbstractCrawler
from model.m_jiuyangongshe import JiuyangongsheNote, JiuyangongsheComment
from tools import utils
from proxy.proxy_ip_pool import create_ip_pool, IpInfoModel
from var import crawler_type_var
from store.jiuyangongshe import JiuyangongsheStoreFactory

class JiuyangongsheCrawler(AbstractCrawler):
    context_page: Page
    browser_context: BrowserContext

    def __init__(self) -> None:
        self.index_url = "https://www.jiuyangongshe.com/"
        self.user_agent = utils.get_user_agent()

    async def launch_browser(self, chromium: BrowserType, playwright_proxy: Optional[Dict], user_agent: Optional[str], headless: bool = True) -> BrowserContext:
        browser = await chromium.launch(
            headless=headless,
            proxy=playwright_proxy,
            args=["--disable-blink-features=AutomationControlled"]
        )
        browser_context = await browser.new_context(
            viewport={"width": 1920, "height": 1080},
            user_agent=user_agent
        )
        return browser_context

    async def start(self) -> None:
        playwright_proxy_format, playwright_proxy_options = None, None
        if config.ENABLE_IP_PROXY:
            ip_proxy_pool = await create_ip_pool(config.IP_PROXY_POOL_COUNT, enable_validate=False)
            ip_proxy_info = await ip_proxy_pool.get_proxy()
            if ip_proxy_info:
                playwright_proxy_format, playwright_proxy_options = await utils.format_proxy_info(ip_proxy_info)

        async with async_playwright() as playwright:
            self.browser_context = await self.launch_browser(
                playwright.chromium,
                playwright_proxy_options,
                self.user_agent,
                headless=config.HEADLESS
            )
            await self.browser_context.add_init_script(path="libs/stealth.min.js")
            self.context_page = await self.browser_context.new_page()
            await self.context_page.goto(self.index_url)

            await self.search()
            
            await self.browser_context.close()

    async def search(self) -> None:
        utils.logger.info("[JiuyangongsheCrawler] Starting search...")
        store = JiuyangongsheStoreFactory.create_store(config.SAVE_DATA_OPTION)
        
        if config.CRAWLER_TYPE == "search":
             for keyword in config.KEYWORDS.split(","):
                 utils.logger.info(f"[JiuyangongsheCrawler] Searching for keyword: {keyword}")
                 try:
                     search_url = f"https://www.jiuyangongshe.com/search/new?k={keyword}"
                     await self.context_page.goto(search_url)

                     await self.context_page.wait_for_load_state("domcontentloaded")
                     await asyncio.sleep(3)
                     
                     # Extract items
                     items = await self.context_page.query_selector_all("xpath=//div[contains(@class, 'drvi')]/parent::*")
                     
                     utils.logger.info(f"[JiuyangongsheCrawler] Found {len(items)} roughly matched items for {keyword}")
                     if not items:
                         content = await self.context_page.content()
                         with open("jiuyangongshe_debug.html", "w", encoding="utf-8") as f:
                             f.write(content)
                         utils.logger.info("[JiuyangongsheCrawler] Saved debug html because no items were found.")
                     
                     for item in items[:10]: # Limit for test
                         try:
                             title_el = await item.query_selector(".book-title, .title, h2, h3")
                             title = await title_el.inner_text() if title_el else ""
                             
                             content_el = await item.query_selector(".html-text, .text-box")
                             content_text = await content_el.inner_text() if content_el else ""
                             
                             # fallback title if missing
                             if not title and content_text:
                                 title = content_text[:30] + "..." if len(content_text) > 30 else content_text
                             if not title:
                                 title = "No Title"

                             if not content_text:
                                 content_text = "No Content"

                             author_el = await item.query_selector(".fs16-bold, .name")
                             author = await author_el.inner_text() if author_el else "Unknown"

                             time_el = await item.query_selector(".fs13-ash")
                             publish_time = await time_el.inner_text() if time_el else utils.get_current_time()

                             url = ""
                             link_el = await item.query_selector("a[href^='/a/']")
                             if link_el:
                                 href = await link_el.get_attribute("href")
                                 if href:
                                     url = href if href.startswith("http") else f"https://www.jiuyangongshe.com{href}"
                             
                             note_id = utils.generate_uuid()
                             if url and "/a/" in url:
                                 note_id = url.split("/a/")[-1].split("?")[0]
                                 
                             note = JiuyangongsheNote(
                                 note_id=note_id,
                                 title=title.replace("\n", " ").strip(),
                                 content=content_text.strip(),
                                 publish_time=publish_time.strip(),
                                 author_name=author.replace("\n", " ").strip(),
                                 like_count="0",
                                 reply_count="0",
                                 share_count="0",
                                 source_keyword=keyword,
                                 url=url,
                                 create_time=utils.get_current_timestamp()
                             )
                             
                             utils.logger.info(f"[JiuyangongsheCrawler] Parsed note: {title[:20]}... URL: {url}")
                             await store.store_content(dataclasses.asdict(note))
                             
                         except Exception as e:
                             utils.logger.error(f"[JiuyangongsheCrawler] Error parsing item: {e}")
                 except Exception as e:
                     utils.logger.error(f"[JiuyangongsheCrawler] Search failed for {keyword}: {e}")

