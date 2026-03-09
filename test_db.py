from InsightEngine.utils.db import fetch_all
import asyncio

async def test():
    res = await fetch_all("SELECT COUNT(*) FROM guba_note", [])
    print("guba_note count:", res)
    res = await fetch_all("SELECT COUNT(*) FROM jiuyangongshe_note", [])
    print("jiuyangongshe_note count:", res)

asyncio.run(test())
