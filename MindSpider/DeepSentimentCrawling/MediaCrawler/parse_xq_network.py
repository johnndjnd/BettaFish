import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=["--disable-blink-features=AutomationControlled"])
        ctx = await browser.new_context(user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36")
        page = await ctx.new_page()
        
        async def handle_response(response):
            if "status.json" in response.url:
                try:
                    data = await response.json()
                    if 'list' in data:
                        print("FOUND LIST! length:", len(data['list']))
                    else:
                        print("KEYS:", data.keys())
                except:
                    pass

        page.on("response", handle_response)
        
        await page.goto("https://xueqiu.com/")
        await asyncio.sleep(2)
        
        await page.goto("https://xueqiu.com/k?q=%E8%85%BE%E8%AE%AF%E6%8E%A7%E8%82%A1")
        await page.wait_for_timeout(5000)
        await browser.close()

asyncio.run(main())
