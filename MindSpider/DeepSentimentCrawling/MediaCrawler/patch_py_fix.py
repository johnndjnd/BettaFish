with open('media_platform/xueqiu/core.py', 'r', encoding='utf-8') as f:
    text = f.read()

import re
# remove lines 151 to 155
# actually, just replace the block
fixed_text = re.sub(
    r'(\s*# First visit general search to initialize context/WAF cookies\s+init_url = f"https://xueqiu\.com/k\?q=\{keyword\}"\s+await self\.context_page\.goto\(init_url\)\s+await self\.context_page\.wait_for_timeout\(3000\)\s+# Then explicitly visit the discussion \(status\) tab\s+){2,}',
    r'\1',
    text
)

# wait let's just do a simple string replace
block_to_remove = """                     init_url = f"https://xueqiu.com/k?q={keyword}"
                     await self.context_page.goto(init_url)
                     await self.context_page.wait_for_timeout(3000)

                     # Then explicitly visit the discussion (status) tab
"""
if text.count(block_to_remove) > 1:
    text = text.replace(block_to_remove, "", 1)
    
with open('media_platform/xueqiu/core.py', 'w', encoding='utf-8') as f:
    f.write(text)
