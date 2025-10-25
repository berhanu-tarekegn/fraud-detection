import os
print("DATABASE_URL from os.environ:", os.getenv("DATABASE_URL", "NOT SET"))

from app.core.config import settings
print("DATABASE_URL from settings:", settings.DATABASE_URL)
