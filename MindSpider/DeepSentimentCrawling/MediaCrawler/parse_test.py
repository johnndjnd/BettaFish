import asyncio
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        await page.goto("https://www.jiuyangongshe.com/search/new?k=%E8%85%BE%E8%AE%AF%E6%8E%A7%E8%82%A1")
        await page.wait_for_load_state("domcontentloaded")
        await asyncio.sleep(5)
        html = await page.content()
        with open("jiu_test.html", "w", encoding="utf-8") as f:
            f.write(html)
        await browser.close()

asyncio.run(main())
