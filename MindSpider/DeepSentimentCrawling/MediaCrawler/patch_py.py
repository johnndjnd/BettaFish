with open('media_platform/xueqiu/core.py', 'r', encoding='utf-8') as f:
    text = f.read()

old_str = """                    search_url = f"https://xueqiu.com/k?q={keyword}&type=status"
                     await self.context_page.goto(search_url)"""
new_str = """                    # First visit general search to initialize context/WAF cookies
                     init_url = f"https://xueqiu.com/k?q={keyword}"
                     await self.context_page.goto(init_url)
                     await self.context_page.wait_for_timeout(3000)

                     # Then explicitly visit the discussion (status) tab
                     search_url = f"https://xueqiu.com/k?q={keyword}&type=status"
                     await self.context_page.goto(search_url)"""

if old_str in text:
    print("Found! Patching...")
    text = text.replace(old_str, new_str)
    with open('media_platform/xueqiu/core.py', 'w', encoding='utf-8') as f:
        f.write(text)
else:
    print("Not found! Here is what we have:")
    import re
    print(re.findall(r'.*search_url = .*', text))
