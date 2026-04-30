# -*- coding: utf-8 -*-

from store.generic_store_impl import (
    GenericCsvStoreImplement,
    GenericTiebaDbStoreImplement,
    GenericExcelStoreImplement,
    GenericJsonStoreImplement,
    GenericMongoStoreImplement,
)
from database.models import CailianSheComment, CailianSheCreator, CailianSheNote


class CailiansheCsvStoreImplement(GenericCsvStoreImplement):
    def __init__(self, **kwargs):
        super().__init__(platform="cailianshe", **kwargs)


class CailiansheJsonStoreImplement(GenericJsonStoreImplement):
    def __init__(self, **kwargs):
        super().__init__(platform="cailianshe", **kwargs)


class CailiansheExcelStoreImplement(GenericExcelStoreImplement):
    def __init__(self, **kwargs):
        super().__init__(platform="cailianshe", **kwargs)


class CailiansheMongoStoreImplement(GenericMongoStoreImplement):
    def __init__(self, **kwargs):
        super().__init__(platform="cailianshe", **kwargs)


class CailiansheDbStoreImplement(GenericTiebaDbStoreImplement):
    def __init__(self, **kwargs):
        super().__init__(
            platform="cailianshe",
            note_model=CailianSheNote,
            comment_model=CailianSheComment,
            creator_model=CailianSheCreator,
            **kwargs
        )


class CailiansheSqliteStoreImplement(CailiansheJsonStoreImplement):
    pass


class CailianshePostgresStoreImplement(CailiansheJsonStoreImplement):
    pass
