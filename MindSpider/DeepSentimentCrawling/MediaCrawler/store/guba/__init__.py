from ._store_impl import *

class GubaStoreFactory:
    STORES = {
        "csv": GubaCsvStoreImplement,
        "db": GubaDbStoreImplement,
        "json": GubaJsonStoreImplement,
        "sqlite": GubaDbStoreImplement,
        "postgresql": GubaDbStoreImplement,
    }

    @staticmethod
    def create_store(type_name: str) -> AbstractStore:
        store_class = GubaStoreFactory.STORES.get(type_name)
        if not store_class:
            raise ValueError(
                "Invalid Store Type Currently only supported csv or db or json ..."
            )
        return store_class()
