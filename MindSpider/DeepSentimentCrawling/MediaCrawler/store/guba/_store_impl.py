# -*- coding: utf-8 -*-

from store.generic_store_impl import (
    GenericCsvStoreImplement,
    GenericTiebaDbStoreImplement,
    GenericExcelStoreImplement,
    GenericJsonStoreImplement,
    GenericMongoStoreImplement,
)
from database.models import GuBaComment, GuBaCreator, GuBaNote


class GubaCsvStoreImplement(GenericCsvStoreImplement):
    def __init__(self, **kwargs):
        super().__init__(platform="guba", **kwargs)


class GubaJsonStoreImplement(GenericJsonStoreImplement):
    def __init__(self, **kwargs):
        super().__init__(platform="guba", **kwargs)


class GubaExcelStoreImplement(GenericExcelStoreImplement):
    def __init__(self, **kwargs):
        super().__init__(platform="guba", **kwargs)


class GubaMongoStoreImplement(GenericMongoStoreImplement):
    def __init__(self, **kwargs):
        super().__init__(platform="guba", **kwargs)


class GubaDbStoreImplement(GenericTiebaDbStoreImplement):
    def __init__(self, **kwargs):
        super().__init__(
            platform="guba",
            note_model=GuBaNote,
            comment_model=GuBaComment,
            creator_model=GuBaCreator,
            **kwargs
        )


class GubaSqliteStoreImplement(GubaJsonStoreImplement):
    pass


class GubaPostgresStoreImplement(GubaJsonStoreImplement):
    pass
