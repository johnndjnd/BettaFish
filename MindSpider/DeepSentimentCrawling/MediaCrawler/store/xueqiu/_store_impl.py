# -*- coding: utf-8 -*-

from store.generic_store_impl import (
    GenericCsvStoreImplement,
    GenericTiebaDbStoreImplement,
    GenericExcelStoreImplement,
    GenericJsonStoreImplement,
    GenericMongoStoreImplement,
)
from database.models import XueQiuComment, XueQiuCreator, XueQiuNote


class XueqiuCsvStoreImplement(GenericCsvStoreImplement):
    def __init__(self, **kwargs):
        super().__init__(platform="xueqiu", **kwargs)


class XueqiuJsonStoreImplement(GenericJsonStoreImplement):
    def __init__(self, **kwargs):
        super().__init__(platform="xueqiu", **kwargs)


class XueqiuExcelStoreImplement(GenericExcelStoreImplement):
    def __init__(self, **kwargs):
        super().__init__(platform="xueqiu", **kwargs)


class XueqiuMongoStoreImplement(GenericMongoStoreImplement):
    def __init__(self, **kwargs):
        super().__init__(platform="xueqiu", **kwargs)


class XueqiuDbStoreImplement(GenericTiebaDbStoreImplement):
    def __init__(self, **kwargs):
        super().__init__(
            platform="xueqiu",
            note_model=XueQiuNote,
            comment_model=XueQiuComment,
            creator_model=XueQiuCreator,
            **kwargs
        )


class XueqiuSqliteStoreImplement(XueqiuJsonStoreImplement):
    pass


class XueqiuPostgresStoreImplement(XueqiuJsonStoreImplement):
    pass
