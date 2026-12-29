"""Idempotently initialize the isolated demo database, then start FastAPI."""
from app.database.init_db import init_database
from app.database.seed import seed_database
from app.database.seed_demo import seed_demo

if __name__ == "__main__":
    import uvicorn
    init_database()
    seed_database()
    seed_demo()
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, workers=1)
