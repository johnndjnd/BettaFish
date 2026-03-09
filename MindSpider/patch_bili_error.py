import re

with open("/home/zfyi/project/BettaFish/MindSpider/DeepSentimentCrawling/MediaCrawler/media_platform/bilibili/client.py", "r", encoding="utf-8") as f:
    content = f.read()

find_code = """        if data.get("code") != 0:
            raise DataFetchError(data.get("message", "unkonw error"))
        else:
            return data.get("data", {})"""

replace_code = """        if data.get("code") != 0:
            # -112 is standard web-interface restriction ("被降级过滤的请求")
            # If we hit this, it usually means standard unauthenticated API doesn't work, so return empty data rather than completely throwing
            error_msg = data.get("message", "unkonw error")
            utils.logger.error(f"[BilibiliClient.request] API Error: code={data.get('code')}, message={error_msg}")
            if "被降级" in error_msg or data.get("code") == -112:
                return {} # return empty data instead of breaking everything
            raise DataFetchError(error_msg)
        else:
            return data.get("data", {})"""

content = content.replace(find_code, replace_code)

with open("/home/zfyi/project/BettaFish/MindSpider/DeepSentimentCrawling/MediaCrawler/media_platform/bilibili/client.py", "w", encoding="utf-8") as f:
    f.write(content)
print("done")
