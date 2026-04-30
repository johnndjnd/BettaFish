# -*- coding: utf-8 -*-

from typing import Dict

from base.base_crawler import AbstractStore
from store.generic_store_impl import (
    GenericCsvStoreImplement,
    GenericTiebaDbStoreImplement,
    GenericExcelStoreImplement,
    GenericJsonStoreImplement,
    GenericMongoStoreImplement,
)
from database.models import JiuYangGongSheComment, JiuYangGongSheCreator, JiuYangGongSheNote


class JygCsvStoreImplement(GenericCsvStoreImplement):
    def __init__(self, **kwargs):
        super().__init__(platform="jiuyangongshe", **kwargs)


class JygJsonStoreImplement(GenericJsonStoreImplement):
    def __init__(self, **kwargs):
        super().__init__(platform="jiuyangongshe", **kwargs)


class JygExcelStoreImplement(GenericExcelStoreImplement):
    def __init__(self, **kwargs):
        super().__init__(platform="jiuyangongshe", **kwargs)


class JygMongoStoreImplement(GenericMongoStoreImplement):
    def __init__(self, **kwargs):
        super().__init__(platform="jiuyangongshe", **kwargs)


class JygDbStoreImplement(GenericTiebaDbStoreImplement):
    def __init__(self, **kwargs):
        super().__init__(
            platform="jiuyangongshe",
            note_model=JiuYangGongSheNote,
            comment_model=JiuYangGongSheComment,
            creator_model=JiuYangGongSheCreator,
            **kwargs
        )


class JygSqliteStoreImplement(JygJsonStoreImplement):
    pass


class JygPostgresStoreImplement(JygJsonStoreImplement):
    pass
