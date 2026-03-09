
import asyncio
import dataclasses
from typing import Optional, List, Dict
from playwright.async_api import Page, BrowserContext, async_playwright, BrowserType

import config
from base.base_crawler import AbstractCrawler
from model.m_xueqiu import XueqiuNote, XueqiuComment
from tools import utils
from proxy.proxy_ip_pool import create_ip_pool, IpInfoModel
from var import crawler_type_var
from store.xueqiu import XueqiuStoreFactory

class XueqiuCrawler(AbstractCrawler):
    context_page: Page
    browser_context: BrowserContext

    def __init__(self) -> None:
        self.index_url = "https://xueqiu.com"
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
        # 类似 GubaCrawler 的启动逻辑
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
            await asyncio.sleep(3)

            await self.search()
            
            await self.browser_context.close()

    async def get_comments(self, note_id: str, url: str) -> List[XueqiuComment]:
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
                # Wait for comment list
                await new_page.wait_for_selector(".comment__item", timeout=5000)
            except:
                utils.logger.info(f"[XueqiuCrawler] Timeout waiting for comments {url}")
                # Fallback: maybe no comments or different structure
            
            # Use selectors found in debug HTML:
            # Container: .comment__item
            # User: .user-name
            # Content: .comment__item__main p
            # Time: .time
            
            comment_items = await new_page.query_selector_all(".comment__item")
            utils.logger.info(f"[XueqiuCrawler] Found {len(comment_items)} comments for note {note_id}")
            
            for item in comment_items:
                try:
                    # Content
                    content_el = await item.query_selector(".comment__item__main p")
                    content = await content_el.inner_text() if content_el else ""
                    
                    # Author
                    author_el = await item.query_selector(".user-name") 
                    author_name = await author_el.inner_text() if author_el else "Unknown"
                    author_id = "unknown"
                    
                    # Time
                    time_el = await item.query_selector(".time")
                    publish_time = await time_el.inner_text() if time_el else ""
                    
                    # Likes
                    like_el = await item.query_selector(".comment__item__like span")
                    like_count = await like_el.inner_text() if like_el else "0"
                    
                    comment_id = utils.generate_uuid() 
                    
                    comment = XueqiuComment(
                        comment_id=comment_id,
                        note_id=note_id,
                        content=content.strip(),
                        publish_time=publish_time,
                        author_id=author_id,
                        author_name=author_name,
                        like_count=like_count,
                        create_time=utils.get_current_timestamp()
                    )
                    comments.append(comment)
                except Exception as e:
                    #utils.logger.error(f"[XueqiuCrawler] Error parsing comment: {e}")
                    continue
            
        except Exception as e:
             utils.logger.error(f"[XueqiuCrawler] Error fetching comments for {url}: {e}")
        finally:
            if new_page:
                await new_page.close()
            
        return comments


    async def search(self) -> None:
        utils.logger.info("[XueqiuCrawler] Starting search...")
        store = XueqiuStoreFactory.create_store(config.SAVE_DATA_OPTION)
        
        if config.CRAWLER_TYPE == "search":
             for keyword in config.KEYWORDS.split(","):
                 utils.logger.info(f"[XueqiuCrawler] Searching for keyword: {keyword}")
                 try:
                     # Use the specific search URL provided by the user (general search behavior)
                     # First visit general search to initialize context/WAF cookies
                     # First visit general search to initialize context/WAF cookies
                     init_url = f"https://xueqiu.com/k?q={keyword}"
                     await self.context_page.goto(init_url)
                     await self.context_page.wait_for_timeout(3000)

                     # Then explicitly visit the discussion (status) tab
                     search_url = f"https://xueqiu.com/k?q={keyword}&type=status"
                     await self.context_page.goto(search_url)

                     # Check if it redirected to a stock page or staying on search list
                     # Xueqiu might redirect if it's an exact stock match, but generally /k?q= keeps it in search
                     
                     # Wait for the search results container
                     # Update selectors for Xueqiu search result items
                     # Common classes: .search__list__item (old), .search-result__item (new)
                     # or specific feed items
                     await self.context_page.wait_for_load_state("domcontentloaded")
                     await asyncio.sleep(2)
                     
                     # DEBUG: Dump search page HTML
                     content = await self.context_page.content()
                     with open("xueqiu_search_debug.html", "w", encoding="utf-8") as f:
                         f.write(content)
                     
                     await self.context_page.wait_for_selector(".search__list__item, .timeline__item, .status-list-item", timeout=10000)
                     
                     items = await self.context_page.query_selector_all(".search__list__item")
                     if not items:
                         items = await self.context_page.query_selector_all(".timeline__item") # Correct class based on dump
                     
                     utils.logger.info(f"[XueqiuCrawler] Found {len(items)} items for {keyword}")
                     
                     for item in items:
                         try:
                             # Extract basic info
                             # Update selectors based on dump: .timeline__item__title
                             title_el = await item.query_selector(".timeline__item__title, .title, .search__list__item__title")
                             title = await title_el.inner_text() if title_el else "No Title"
                             
                             # Update selectors: .timeline__item__content
                             content_el = await item.query_selector(".timeline__item__content, .content, .search__list__item__description")
                             content = await content_el.inner_text() if content_el else "No Content"
                             
                             # Link extraction - Try multiple strategies
                             url = ""
                             
                             # Strategy 1: Look for common link elements
                             link_selectors = [
                                "a.date-and-source", "a.fake-anchor", # Added based on HTML dump
                                "a.date", "a.timestamp", "a.title", 
                                ".time a", ".user-name a",  # Sometimes user link is the only one, but we prefer post link
                                "a[href*='/box/']", "a[href*='/s/']" # Generic link search
                             ]
                             
                             link_el = None
                             for selector in link_selectors:
                                 link_el = await item.query_selector(selector)
                                 if link_el:
                                     href = await link_el.get_attribute("href")
                                     if href and ("/S/" not in href and "/u/" not in href): # Filter out stock and user links if possible, but keep if nothing else
                                         url = href
                                         break
                                     elif href and not url: # Keep as fallback
                                         url = href
                             
                             # Strategy 2: Check the item itself if it's an anchor
                             if not url:
                                 tag_name = await item.evaluate("element => element.tagName")
                                 if tag_name == "A":
                                     url = await item.get_attribute("href")

                             # Normalize URL
                             if url and not url.startswith("http"):
                                 url = "https://xueqiu.com" + url
                                 
                             # Validation: Xueqiu post URLs typically contain /target/ or /status/ or numeric ID
                             # e.g. https://xueqiu.com/12345/67890
                             
                             utils.logger.info(f"[XueqiuCrawler] Extracted URL: {url}") # DEBUG log

                             author_el = await item.query_selector(".user-name, .search__list__item__user")
                             author_name = await author_el.inner_text() if author_el else "Unknown"
                             
                             time_el = await item.query_selector(".timestamp, .date")
                             publish_time = await time_el.get_attribute("data-time") if time_el else utils.get_current_date()
                             # If data-time attribute is missing, try inner text
                             if not publish_time and time_el:
                                 publish_time = await time_el.inner_text()

                             # Generate ID from URL if possible, else UUID
                             note_id = url.split("/")[-1] if url else utils.generate_uuid()

                             note = XueqiuNote(
                                 note_id=note_id,
                                 title=title,
                                 content=content,
                                 publish_time=publish_time,
                                 author_id="unknown",
                                 author_name=author_name,
                                 like_count="0", # Difficult to get reliably from search list
                                 reply_count="0",
                                 share_count="0",
                                 symbol="", # Could try extracting from $Symbol$ in content
                                 url=url,
                                 create_time=utils.get_current_timestamp(),
                                 last_modify_time=utils.get_current_timestamp()
                             )
                             
                             await store.store_content(dataclasses.asdict(note))
                             
                             # Fetch comments if enabled or just always
                             utils.logger.info(f"[XueqiuCrawler] Fetching comments for note {note_id} url={url}")
                             comments = await self.get_comments(note_id, url)
                             utils.logger.info(f"[XueqiuCrawler] Found {len(comments)} comments for note {note_id}")
                             for comment in comments:
                                 await store.store_comment(dataclasses.asdict(comment))
                             
                         except Exception as e_item:
                             utils.logger.error(f"[XueqiuCrawler] Error parsing item: {e_item}")
                             continue

                 except Exception as e:
                     utils.logger.error(f"[XueqiuCrawler] Error processing keyword {keyword}: {e}")
                     continue

                 utils.logger.info(f"[XueqiuCrawler] Finished processing keyword: {keyword}")
                 await asyncio.sleep(2)

