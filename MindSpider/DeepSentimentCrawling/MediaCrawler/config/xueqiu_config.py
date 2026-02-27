# -*- coding: utf-8 -*-
# 雪球平台配置

# 每天爬取帖子数量控制
MAX_NOTES_PER_DAY = 20

# 指定雪球股票代码列表 (如: SH600519)
# 格式参考: https://xueqiu.com/S/SH600519
XUEQIU_SYMBOL_LIST = [
    "SH600519", # 贵州茅台
    "SZ000001", # 平安银行
]

# 搜索模式
# time: 按最新排序
# alpha: 按热度/相关性
XUEQIU_SEARCH_MODE = "time" 

# 单个帖子最大爬取评论数
CRAWLER_MAX_COMMENTS_COUNT_SINGLENOTES = 50

# 是否爬取用户信息
XUEQIU_CRAWLER_CREATOR = False
