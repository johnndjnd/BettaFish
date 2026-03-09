import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=["--disable-blink-features=AutomationControlled"])
        ctx = await browser.new_context()
        page = await ctx.new_page()
        res = await page.goto("https://xueqiu.com/")
        print("XQ status:", res.status)
        cookies = await ctx.cookies()
        print("XQ cookies:", [c['name'] for c in cookies])
        # wait a bit for xueqiu to set cookies
        await asyncio.sleep(2)
        
        await page.goto("https://xueqiu.com/k?q=%E8%85%BE%E8%AE%AF%E6%8E%A7%E8%82%A1")
        await page.wait_for_selector('.profiles__timeline__bd', timeout=10000)
        await page.wait_for_timeout(5000)
        print("Waited 5s after selector")
        content = await page.content()
        with open('xq_test.html','w',encoding='utf-8') as f:
            f.write(content)
        await browser.close()

asyncio.run(main())
