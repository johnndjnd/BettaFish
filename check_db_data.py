import sys
from pathlib import Path
import asyncio

# Add project root to sys.path to allow imports
current_dir = Path(__file__).parent
sys.path.append(str(current_dir))

from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy import text
from MindSpider.config import settings

async def check_data():
    # Hardcoded credentials from MediaCrawler/config/db_config.py
    DB_USER = "root"
    DB_PASSWORD = "2514394449.."
    DB_HOST = "127.0.0.1"
    DB_PORT = 3306
    DB_NAME = "test"
    
    db_url = f"mysql+asyncmy://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
        
    print(f"Connecting to database: {DB_HOST}:{DB_PORT}/{DB_NAME}")
    
    try:
        engine = create_async_engine(db_url, echo=False)
        
        async with engine.connect() as conn:
            # Check Xueqiu data
            print("\n----- Xueqiu Data (xueqiu_note) -----")
            try:
                result = await conn.execute(text("SELECT count(*) FROM xueqiu_note"))
                count = result.scalar()
                print(f"Total count: {count}")
                
                if count > 0:
                    result = await conn.execute(text("SELECT title, content, publish_time FROM xueqiu_note ORDER BY id DESC LIMIT 3"))
                    rows = result.fetchall()
                    for i, row in enumerate(rows):
                        print(f"[{i+1}] Title: {row[0]}")
                        print(f"    Content: {row[1][:50]}...")
                        print(f"    Time: {row[2]}")
            except Exception as e:
                print(f"Error querying xueqiu_note: {e}")

            # Check Guba data
            print("\n----- Guba Data (guba_note) -----")
            try:
                result = await conn.execute(text("SELECT count(*) FROM guba_note"))
                count = result.scalar()
                print(f"Total count: {count}")
                
                if count > 0:
                    result = await conn.execute(text("SELECT title, content, publish_time FROM guba_note ORDER BY id DESC LIMIT 3"))
                    rows = result.fetchall()
                    for i, row in enumerate(rows):
                        print(f"[{i+1}] Title: {row[0]}")
                        print(f"    Content: {row[1][:50]}...")
                        print(f"    Time: {row[2]}")
            except Exception as e:
                print(f"Error querying guba_note: {e}")
                
    except Exception as e:
        print(f"Database connection error: {e}")

if __name__ == "__main__":
    asyncio.run(check_data())
