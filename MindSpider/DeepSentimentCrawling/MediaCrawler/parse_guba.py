from playwright.sync_api import sync_playwright

def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto('https://sou.eastmoney.com/s?keyword=%E8%85%BE%E8%AE%AF%E6%8E%A7%E8%82%A1')
        try:
            page.wait_for_selector('.bg_s_main', timeout=5000)
        except Exception:
            pass
        with open('guba_debug.html', 'w', encoding='utf-8') as f:
            f.write(page.content())
        browser.close()

if __name__ == "__main__":
    main()
