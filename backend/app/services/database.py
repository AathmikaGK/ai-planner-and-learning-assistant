import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

url: str = os.environ.get("SUPABASE_URL")
key: str = os.environ.get("SUPABASE_KEY")
IS_LOCAL = not url

if IS_LOCAL:
    # No Supabase configured: keep data in a local SQLite file.
    from app.services.local_db import LocalDB

    default_path = Path(__file__).resolve().parents[2] / "data" / "planner.db"
    supabase = LocalDB(os.environ.get("LOCAL_DB_PATH") or default_path)
else:
    from supabase import create_client

    supabase = create_client(url, key)
