import re

with open("/home/zfyi/project/BettaFish/MindSpider/DeepSentimentCrawling/MediaCrawler/media_platform/bilibili/core.py", "r", encoding="utf-8") as f:
    content = f.read()

# Let's find the loop
search_func = """
        start_page = config.START_PAGE  # start page number
        for keyword in config.KEYWORDS.split(","):
            source_keyword_var.set(keyword)
            utils.logger.info(f"[BilibiliCrawler.search_by_keywords] Current search keyword: {keyword}")
            page = 1
            while (page - start_page + 1) * bili_limit_count <= config.CRAWLER_MAX_NOTES_COUNT:"""

replacement = """
        start_page = config.START_PAGE  # start page number
        for keyword in config.KEYWORDS.split(","):
            source_keyword_var.set(keyword)
            utils.logger.info(f"[BilibiliCrawler.search_by_keywords] Current search keyword: {keyword}")
            page = 1
            total_notes_crawled_for_keyword = 0
            while True:"""

content = content.replace(search_func, replacement)

loop_search = """                for video_item in video_items:
                    if video_item:
                        video_id_list.append(video_item.get("View").get("aid"))
                        await bilibili_store.update_bilibili_video(video_item)
                        await bilibili_store.update_up_info(video_item)
                        await self.get_bilibili_video(video_item, semaphore)
                page += 1
                
                # Sleep after page navigation
                await asyncio.sleep(config.CRAWLER_MAX_SLEEP_SEC)"""

loop_replacement = """                for video_item in video_items:
                    if video_item:
                        if total_notes_crawled_for_keyword >= config.CRAWLER_MAX_NOTES_COUNT:
                            break
                        video_id_list.append(video_item.get("View").get("aid"))
                        await bilibili_store.update_bilibili_video(video_item)
                        await bilibili_store.update_up_info(video_item)
                        await self.get_bilibili_video(video_item, semaphore)
                        total_notes_crawled_for_keyword += 1
                page += 1
                
                # Sleep after page navigation
                await asyncio.sleep(config.CRAWLER_MAX_SLEEP_SEC)"""

content = content.replace(loop_search, loop_replacement)

# Also check for loop break condition
post_sleep_search = """                utils.logger.info(f"[BilibiliCrawler.search_by_keywords] Sleeping for {config.CRAWLER_MAX_SLEEP_SEC} seconds after page {page-1}")
                await self.batch_get_video_comments(video_id_list)"""

post_sleep_replace = """                utils.logger.info(f"[BilibiliCrawler.search_by_keywords] Sleeping for {config.CRAWLER_MAX_SLEEP_SEC} seconds after page {page-1}")
                await self.batch_get_video_comments(video_id_list)
                if total_notes_crawled_for_keyword >= config.CRAWLER_MAX_NOTES_COUNT:
                    break"""

content = content.replace(post_sleep_search, post_sleep_replace)

# remove limit forced to 20
limit_search = """        bili_limit_count = 20  # bilibili limit page fixed value
        if config.CRAWLER_MAX_NOTES_COUNT < bili_limit_count:
            config.CRAWLER_MAX_NOTES_COUNT = bili_limit_count"""

limit_replace = """        bili_limit_count = 20  # bilibili limit page fixed value"""

content = content.replace(limit_search, limit_replace)

with open("/home/zfyi/project/BettaFish/MindSpider/DeepSentimentCrawling/MediaCrawler/media_platform/bilibili/core.py", "w", encoding="utf-8") as f:
    f.write(content)
print("done")
