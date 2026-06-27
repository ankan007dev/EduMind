# init_db.py
from core.database import init_db
import os

print("Initializing SQL Database...")
init_db()

if os.path.exists("data/edumind.db"):
    print("Success! 'edumind.db' has been created inside the data/ folder.")
else:
    print("Something went wrong. Database file not found.")