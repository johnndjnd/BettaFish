
import asyncio
import dataclasses
from typing import Optional, List, Dict
from playwright.async_api import Page, BrowserContext, async_playwright, BrowserType

import config
from base.base_crawler import AbstractCrawler
from model.m_guba import GubaNote, GubaComment
from tools import utils
from proxy.proxy_ip_pool import create_ip_pool, IpInfoModel
from var import crawler_type_var
from store.guba import GubaStoreFactory

class GubaCrawler(AbstractCrawler):
    context_page: Page
    browser_context: BrowserContext

    def __init__(self) -> None:
        self.index_url = "https://guba.eastmoney.com"
        self.user_agent = utils.get_user_agent()

    async def launch_browser(self, chromium: BrowserType, playwright_proxy: Optional[Dict], user_agent: Optional[str], headless: bool = True) -> BrowserContext:
        """
        launch browser
        :param chromium: chromium browser
        :param playwright_proxy: playwright proxy
        :param user_agent: user agent
        :param headless: headless mode
        :return: browser context
        """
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
            # await self.context_page.goto(self.index_url) # Skip index page to avoid timeout

            # 简单的搜索逻辑
            await self.search()
            
            # 关闭资源
            await self.browser_context.close()

    async def get_comments(self, note_id: str, url: str) -> List[GubaComment]:
        """
        Get comments for a specific note
        """
        comments = []
        if not url or not url.startswith("http"):
             return comments

        new_page = None
        try:
            new_page = await self.browser_context.new_page()
            await new_page.goto(url)
            try:
                await new_page.wait_for_load_state("domcontentloaded")
                await asyncio.sleep(2)
            except:
                utils.logger.info(f"[GubaCrawler] Timeout waiting for page load {url}")
                if new_page: await new_page.close()
                return comments

            # DEBUG: Dump HTML to see why comments are missing
            # content_html = await new_page.content()
            # debug_file = f"guba_debug_{note_id}.html"
            # with open(debug_file, "w", encoding="utf-8") as f:
            #    f.write(content_html)
            # utils.logger.info(f"[GubaCrawler] Dumped debug HTML to {debug_file}")

            # Guba comment selectors
            # Usually .reply_item or .main_reply_text
            comment_items = await new_page.query_selector_all(".reply_item, .article_comment_list li, .comment_list li, .reply_list .reply_item")
            
            for item in comment_items:
                try:
                    content_el = await item.query_selector(".reply_text, .zwlitext, .comment_content, .short_text, .reply_title, .reply_title_span")
                    content = await content_el.inner_text() if content_el else ""
                    
                    author_el = await item.query_selector(".reply_author a, .user_name a, .item_reuser a") 
                    author_name = await author_el.inner_text() if author_el else "Unknown"
                    author_id = "unknown"
                    
                    time_el = await item.query_selector(".publish_time, .time, .pubtime, .publishtime")
                    publish_time = await time_el.inner_text() if time_el else utils.get_current_date()
                    
                    comment_id = utils.generate_uuid() 
                    
                    comment = GubaComment(
                        comment_id=comment_id,
                        note_id=note_id,
                        content=content.strip(),
                        publish_time=publish_time,
                        author_id=author_id,
                        author_name=author_name,
                        like_count="0",
                        create_time=utils.get_current_timestamp()
                    )
                    if content: # Only adding non-empty comments
                        comments.append(comment)
                except Exception:
                    continue
                    
        except Exception as e:
            utils.logger.error(f"[GubaCrawler] Error fetching comments for {url}: {e}")
        finally:
            if new_page:
                await new_page.close()
            
        return comments


    async def search(self) -> None:
        utils.logger.info("[GubaCrawler] Starting search...")
        store = GubaStoreFactory.create_store(config.SAVE_DATA_OPTION)
        
        if config.CRAWLER_TYPE == "search":
             for keyword in config.KEYWORDS.split(","):
                 utils.logger.info(f"[GubaCrawler] Searching for keyword: {keyword}")
                 try:
                     # Navigate to search page directly (Updated to Tiezi search for specific posts)
                     search_url = f"https://so.eastmoney.com/tiezi/s?keyword={keyword}"
                     await self.context_page.goto(search_url)
                     
                     # Wait for the results - targeting the feed list in the 'tiezi' search page
                     # Wait for page readiness
                     await self.context_page.wait_for_load_state("domcontentloaded")
                     
                     # Common classes in Eastmoney Guba search results
                     # Updating selectors for stricter matching and waiting longer
                     try:
                        await self.context_page.wait_for_selector(".input_item, .guba_item, .article_item, .search_list, .main-content", timeout=30000)
                     except:
                        utils.logger.info(f"[GubaCrawler] Timeout or no results for keyword {keyword}")
                        continue
                     
                     # Get all result items
                     items = await self.context_page.query_selector_all(".input_item") # Old style
                     if not items:
                         items = await self.context_page.query_selector_all(".guba_item") # New style
                     if not items:
                         items = await self.context_page.query_selector_all(".article_item") # Another possibility
                     if not items:
                         items = await self.context_page.query_selector_all(".search_info_list li") # General search

                     utils.logger.info(f"[GubaCrawler] Found {len(items)} items for {keyword}")
                     
                     for item in items:
                         try:
                             # Extract data using selectors
                             # Title
                             title_el = await item.query_selector(".title, .article_title")
                             title = await title_el.inner_text() if title_el else "No Title"
                             
                             # Link
                             link_el = await item.query_selector("a.title_link, a")
                             url = await link_el.get_attribute("href") if link_el else ""
                             
                             # Content/Process
                             desc_el = await item.query_selector(".digest, .article_desc, .article_content span")
                             content = await desc_el.inner_text() if desc_el else ""
                             
                             # Time
                             time_el = await item.query_selector(".time, .publish_time, .article_content label")
                             publish_time = await time_el.inner_text() if time_el else utils.get_current_date()
                             
                             # Author
                             author_el = await item.query_selector(".author, .user_name")
                             author_name = await author_el.inner_text() if author_el else "Unknown"

                             note_id = utils.generate_uuid()
                             note = GubaNote(
                                 note_id=note_id, # Generate ID as it might not be in the list
                                 title=title,
                                 content=content,
                                 publish_time=publish_time,
                                 read_count="0", # Not always available in search list
                                 comment_count="0",
                                 author_id="unknown",
                                 author_name=author_name,
                                 stock_code="",
                                 url=url,
                                 create_time=utils.get_current_timestamp(),
                                 last_modify_time=utils.get_current_timestamp()
                             )
                             
                             await store.store_content(dataclasses.asdict(note))
                             
                             # Fetch comments
                             utils.logger.info(f"[GubaCrawler] Fetching comments for note {note_id}")
                             comments = await self.get_comments(note_id, url)
                             utils.logger.info(f"[GubaCrawler] Found {len(comments)} comments for note {note_id}")
                             if comments:
                                 for comment in comments:
                                     await store.store_comment(dataclasses.asdict(comment))

                         except Exception as e_item:
                             utils.logger.error(f"[GubaCrawler] Error parsing item: {e_item}")
                             continue
                             
                 except Exception as e:
                     utils.logger.error(f"[GubaCrawler] Error processing keyword {keyword}: {e}")
                     continue

                 utils.logger.info(f"[GubaCrawler] Finished processing keyword: {keyword}")
                 # Add a small delay between keywords
                 await asyncio.sleep(2)
                 
        elif config.CRAWLER_TYPE == "detail":
            # 详情页抓取
             pass
             
    async def get_specified_notes(self):
        pass
