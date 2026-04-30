# -*- coding: utf-8 -*-

import config
from base.base_crawler import AbstractLogin
from tools import utils


class JiuYangGongSheLogin(AbstractLogin):
    def __init__(self, login_type: str, **kwargs):
        config.LOGIN_TYPE = login_type

    async def begin(self):
        utils.logger.info("[JiuYangGongSheLogin.begin] use persisted browser cookies")

    async def login_by_qrcode(self):
        return None

    async def login_by_mobile(self):
        return None

    async def login_by_cookies(self):
        return None
