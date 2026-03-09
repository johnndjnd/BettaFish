import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=["--disable-blink-features=AutomationControlled"])
        ctx = await browser.new_context(user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36")
        await ctx.add_init_script(path="libs/stealth.min.js")
        page = await ctx.new_page()
        
        await page.goto("https://xueqiu.com/")
        await asyncio.sleep(2)
        
        await page.goto("https://xueqiu.com/k?q=%E8%85%BE%E8%AE%AF%E6%8E%A7%E8%82%A1")
        await page.wait_for_timeout(3000)
        
        # Click the '讨论' tab or something related to it?
        # Or let's see if type=status works
        await page.goto("https://xueqiu.com/k?q=%E8%85%BE%E8%AE%AF%E6%8E%A7%E8%82%A1&type=status")
        await page.wait_for_timeout(3000)
        
        content = await page.content()
        with open('xq_test_status.html', 'w', encoding='utf-8') as f:
            f.write(content)
        await browser.close()

asyncio.run(main())
