# -*- coding: utf-8 -*-

import config
from media_platform.dom_base import BaseDomCrawler
from store import xueqiu as xueqiu_store

from .client import XueQiuClient
from .help import XueQiuExtractor


class XueQiuCrawler(BaseDomCrawler):
    platform_name = "xueqiu"
    index_url = "https://xueqiu.com"
    search_page_size = config.XUEQIU_SEARCH_PAGE_SIZE
    client_cls = XueQiuClient
    extractor_cls = XueQiuExtractor
    store_module = xueqiu_store
    specified_url_config_key = "XUEQIU_SPECIFIED_URL_LIST"
    creator_url_config_key = "XUEQIU_CREATOR_URL_LIST"
