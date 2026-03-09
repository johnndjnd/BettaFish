import asyncio
import json
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context()
        page = await context.new_page()
        
        # go to bili search
        print("Navigating to bilibili...")
        await page.goto("https://search.bilibili.com/all?keyword=腾讯", wait_until="domcontentloaded")
        
        # let's inject a script to intercept JSON responses or just take a screenshot
        await page.wait_for_timeout(5000)
        content = await page.content()
        if "被降级" in content or "验证码" in content or "-112" in content or "没找到" in content and "腾讯" not in content[:5000]:
            print("Failed to load page properly or got captcha.")
            # see if we can get the API response
        else:
            print("Page loaded successfully without API error in main HTML.")
            
        print("Title:", await page.title())
        await browser.close()

if __name__ == "__main__":
    asyncio.run(main())
