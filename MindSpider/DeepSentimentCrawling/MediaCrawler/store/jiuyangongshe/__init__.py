from ._store_impl import *

class JiuyangongsheStoreFactory:
    @staticmethod
    def create_store(store_type: str = "db"):
        if store_type == "db":
            return JiuyangongsheDbStoreImplement()
        elif store_type == "csv":
            return JiuyangongsheCsvStoreImplement()
        elif store_type == "json":
            return JiuyangongsheJsonStoreImplement()
        else:
            raise ValueError(f"Unknown store type: {store_type}")

