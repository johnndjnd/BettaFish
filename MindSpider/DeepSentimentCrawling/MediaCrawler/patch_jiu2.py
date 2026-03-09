import sys

file_path = "/home/zfyi/project/BettaFish/MindSpider/DeepSentimentCrawling/MediaCrawler/media_platform/jiuyangongshe/core.py"
with open(file_path, "r", encoding="utf-8") as f:
    lines = f.readlines()

out = []
skip = False
for line in lines:
    if "items = await self.context_page.query_selector_all(\".result-item" in line:
        skip = True
        
        # INSERT NEW LOGIC
        out.append('                     items = await self.context_page.query_selector_all("xpath=//div[contains(@class, \\'drvi\\')]/parent::*")\n')
        out.append('                     \n')
        out.append('                     utils.logger.info(f"[JiuyangongsheCrawler] Found {len(items)} roughly matched items for {keyword}")\n')
        out.append('                     if not items:\n')
        out.append('                         content = await self.context_page.content()\n')
        out.append('                         with open("jiuyangongshe_debug.html", "w", encoding="utf-8") as f:\n')
        out.append('                             f.write(content)\n')
        out.append('                         utils.logger.info("[JiuyangongsheCrawler] Saved debug html because no items were found.")\n')
        out.append('                     \n')
        out.append('                     for item in items[:10]: # Limit for test\n')
        out.append('                         try:\n')
        out.append('                             title_el = await item.query_selector(".book-title, .title, h2, h3")\n')
        out.append('                             title = await title_el.inner_text() if title_el else ""\n')
        out.append('                             \n')
        out.append('                             content_el = await item.query_selector(".html-text, .text-box")\n')
        out.append('                             content_text = await content_el.inner_text() if content_el else ""\n')
        out.append('                             \n')
        out.append('                             # fallback title if missing\n')
        out.append('                             if not title and content_text:\n')
        out.append('                                 title = content_text[:30] + "..." if len(content_text) > 30 else content_text\n')
        out.append('                             if not title:\n')
        out.append('                                 title = "No Title"\n')
        out.append('\n')
        out.append('                             if not content_text:\n')
        out.append('                                 content_text = "No Content"\n')
        out.append('\n')
        out.append('                             author_el = await item.query_selector(".fs16-bold, .name")\n')
        out.append('                             author = await author_el.inner_text() if author_el else "Unknown"\n')
        out.append('\n')
        out.append('                             time_el = await item.query_selector(".fs13-ash")\n')
        out.append('                             publish_time = await time_el.inner_text() if time_el else utils.get_current_time()\n')
        out.append('\n')
        out.append('                             url = ""\n')
        out.append('                             link_el = await item.query_selector("a[href^=\'/a/\']")\n')
        out.append('                             if link_el:\n')
        out.append('                                 href = await link_el.get_attribute("href")\n')
        out.append('                                 if href:\n')
        out.append('                                     url = href if href.startswith("http") else f"https://www.jiuyangongshe.com{href}"\n')
        out.append('                             \n')
        out.append('                             note_id = utils.generate_uuid()\n')
        out.append('                             if url and "/a/" in url:\n')
        out.append('                                 note_id = url.split("/a/")[-1].split("?")[0]\n')
        out.append('                                 \n')
        out.append('                             note = JiuyangongsheNote(\n')
        out.append('                                 note_id=note_id,\n')
        out.append('                                 title=title.replace("\\n", " ").strip(),\n')
        out.append('                                 content=content_text.strip(),\n')
        out.append('                                 publish_time=publish_time.strip(),\n')
        out.append('                                 author_name=author.replace("\\n", " ").strip(),\n')
        out.append('                                 like_count="0",\n')
        out.append('                                 reply_count="0",\n')
        out.append('                                 share_count="0",\n')
        out.append('                                 source_keyword=keyword,\n')
        out.append('                                 url=url,\n')
        out.append('                                 create_time=utils.get_current_timestamp()\n')
        out.append('                             )\n')
        continue
    
    if skip:
        if "utils.logger.info(f\"[JiuyangongsheCrawler] Parsed note" in line:
            skip = False
            out.append(line)
    else:
        out.append(line)

with open(file_path, "w", encoding="utf-8") as f:
    f.writelines(out)
print("done")
