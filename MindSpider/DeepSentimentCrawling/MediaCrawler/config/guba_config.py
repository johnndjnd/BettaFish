# -*- coding: utf-8 -*-
# 股吧平台配置

# 每天爬取帖子数量控制
MAX_NOTES_PER_DAY = 20

# 指定股吧代码列表 (如: 600519 对应 贵州茅台)
# 格式参考: http://guba.eastmoney.com/list,600519.html
GUBA_CODE_LIST = [
    "600519",  # 贵州茅台
    "000001",  # 平安银行
]

# 搜索模式
# normal: 按默认排序(通常是混合推荐)
# time: 按发帖时间排序
GUBA_SEARCH_MODE = "normal"

# 单个帖子最大爬取评论数
CRAWLER_MAX_COMMENTS_COUNT_SINGLENOTES = 50

# 是否爬取用户信息
GUBA_CRAWLER_CREATOR = False
