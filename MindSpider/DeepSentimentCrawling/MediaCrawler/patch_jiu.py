import sys

file_path = "/home/zfyi/project/BettaFish/MindSpider/DeepSentimentCrawling/MediaCrawler/media_platform/jiuyangongshe/core.py"
with open(file_path, "r", encoding="utf-8") as f:
    content = f.read()

import re

old_section = """                     # Extract items
                     items = await self.context_page.query_selector_all(".result-item, .article-item, .item-container, .list-item, div[class*=article], div[class*=result]")
                     
                     utils.logger.info(f"[JiuyangongsheCrawler] Found {len(items)} roughly matched items for {keyword}")
                     if not items:
                         content = await self.context_page.content()
                         with open("jiuyangongshe_debug.html", "w", encoding="utf-8") as f:
                             f.write(content)
                         utils.logger.info("[JiuyangongsheCrawler] Saved debug html because no items were found.")
                     
                     for item in items[:10]: # Limit for test
                         try:
                             title_el = await item.query_selector(".title, h2, h3, .name")
                             title = await title_el.inner_text() if title_el else "No Title"
                             
                             content_el = await item.query_selector(".content, .summary, .desc, p")
                             content_text = await content_el.inner_text() if content_el else "No Content"
                             
                             url = ""
                             link_el = await item.query_selector("a")
                             if link_el:
                                 href = await link_el.get_attribute("href")
                                 if href:
                                     url = href if href.startswith("http") else f"https://www.jiuyangongshe.com{href}"
                             
                             note_id = utils.generate_uuid()
                             if url and "a/" in url:
                                 note_id = url.split("/")[-1]
                                 
                             note = JiuyangongsheNote(
                                 note_id=note_id,
                                 title=title.strip(),
                                 content=content_text.strip(),
                                 publish_time=utils.get_current_time(),
                                 author_name="Unknown",
                                 like_count="0",
                                 reply_count="0",
                                 share_count="0",
                                 source_keyword=keyword,
                                 url=url,
                                 create_time=utils.get_current_timestamp()
                             )"""

new_section = """                     # Extract items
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
                                 title=title.replace("\\n", " ").strip(),
                                 content=content_text.strip(),
                                 publish_time=publish_time.strip(),
                                 author_name=author.replace("\\n", " ").strip(),
                                 like_count="0",
                                 reply_count="0",
                                 share_count="0",
                                 source_keyword=keyword,
                                 url=url,
                                 create_time=utils.get_current_timestamp()
                             )"""

if old_section in content:
    content = content.replace(old_section, new_section)
    print("Replaced literally!")
else:
    print("Could not find literal string.")
    
with open(file_path, "w", encoding="utf-8") as f:
    f.write(content)

