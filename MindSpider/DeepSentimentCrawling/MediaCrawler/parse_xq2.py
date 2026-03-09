import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=["--disable-blink-features=AutomationControlled"])
        ctx = await browser.new_context()
        page = await ctx.new_page()
        res = await page.goto("https://xueqiu.com/")
        await asyncio.sleep(2)
        
        await page.goto("https://xueqiu.com/k?q=%E8%85%BE%E8%AE%AF%E6%8E%A7%E8%82%A1")
        # Just wait 5 seconds and dump
        await page.wait_for_timeout(5000)
        content = await page.content()
        with open('xq_test2.html','w',encoding='utf-8') as f:
            f.write(content)
        await browser.close()

asyncio.run(main())
