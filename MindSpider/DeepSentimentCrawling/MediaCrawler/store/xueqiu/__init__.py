from ._store_impl import *

class XueqiuStoreFactory:
    STORES = {
        "csv": XueqiuCsvStoreImplement,
        "db": XueqiuDbStoreImplement,
        "json": XueqiuJsonStoreImplement,
        "sqlite": XueqiuDbStoreImplement,
        "postgresql": XueqiuDbStoreImplement,
    }

    @staticmethod
    def create_store(type_name: str) -> AbstractStore:
        store_class = XueqiuStoreFactory.STORES.get(type_name)
        if not store_class:
            raise ValueError(
                "Invalid Store Type Currently only supported csv or db or json ..."
            )
        return store_class()
