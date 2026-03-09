import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=["--disable-blink-features=AutomationControlled"])
        ctx = await browser.new_context(user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36", locale="zh-CN")
        await ctx.add_init_script(path="libs/stealth.min.js")
        page = await ctx.new_page()
        
        print("Visiting xueqiu.com to get cookies...")
        await page.goto("https://xueqiu.com/")
        await asyncio.sleep(3)
        
        print("Fetching API directly...")
        api_url = "https://xueqiu.com/query/v1/search/status.json?sortId=1&q=%E8%85%BE%E8%AE%AF%E6%8E%A7%E8%82%A1&count=10&page=1"
        res = await page.goto(api_url)
        content = await res.text()
        print("API Content length:", len(content))
        print("API Content start:", content[:100])
        
        await browser.close()

asyncio.run(main())
