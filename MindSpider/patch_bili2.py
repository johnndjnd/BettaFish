import re

with open("/home/zfyi/project/BettaFish/MindSpider/DeepSentimentCrawling/MediaCrawler/media_platform/bilibili/core.py", "r", encoding="utf-8") as f:
    content = f.read()

search_api = """                videos_res = await self.bili_client.search_video_by_keyword(
                    keyword=keyword,
                    page=page,
                    page_size=bili_limit_count,
                    order=SearchOrderType.DEFAULT,
                    pubtime_begin_s=0,  # 作品发布日期起始时间戳
                    pubtime_end_s=0,  # 作品发布日期结束日期时间戳
                )
                video_list: List[Dict] = videos_res.get("result")"""

replace_api = """                try:
                    videos_res = await self.bili_client.search_video_by_keyword(
                        keyword=keyword,
                        page=page,
                        page_size=bili_limit_count,
                        order=SearchOrderType.DEFAULT,
                        pubtime_begin_s=0,  # 作品发布日期起始时间戳
                        pubtime_end_s=0,  # 作品发布日期结束日期时间戳
                    )
                except Exception as e:
                    utils.logger.error(f"[BilibiliCrawler.search_by_keywords] API Exception for {keyword}: {e}, skipping keywords")
                    break
                
                video_list: List[Dict] = videos_res.get("result", []) if videos_res else []"""
content = content.replace(search_api, replace_api)

search_api2 = """                    videos_res = await self.bili_client.search_video_by_keyword(
                        keyword=keyword,
                        page=page,
                        page_size=bili_limit_count,
                        order=SearchOrderType.DEFAULT,
                        pubtime_begin_s=start_s,  # 作品发布日期起始时间戳
                        pubtime_end_s=end_s,  # 作品发布日期结束日期时间戳
                    )
                    
                    video_list: List[Dict] = videos_res.get("result")"""

replace_api2 = """                    try:
                        videos_res = await self.bili_client.search_video_by_keyword(
                            keyword=keyword,
                            page=page,
                            page_size=bili_limit_count,
                            order=SearchOrderType.DEFAULT,
                            pubtime_begin_s=start_s,  # 作品发布日期起始时间戳
                            pubtime_end_s=end_s,  # 作品发布日期结束日期时间戳
                        )
                    except Exception as e:
                        utils.logger.error(f"[BilibiliCrawler.search_by_keywords_in_time_range] API Exception for {keyword}: {e}, skipping")
                        break
                    
                    video_list: List[Dict] = videos_res.get("result", []) if videos_res else []"""
content = content.replace(search_api2, replace_api2)

with open("/home/zfyi/project/BettaFish/MindSpider/DeepSentimentCrawling/MediaCrawler/media_platform/bilibili/core.py", "w", encoding="utf-8") as f:
    f.write(content)
print("done")
