import os
from typing import cast
from motor.motor_asyncio import AsyncIOMotorClient
from beanie import init_beanie
from beanie.typings import AsyncDatabase
from app.models import User, Song, DailySchedule, GameStats

async def init_db():
    # 1. Get Connection String from Env
    # Note: In production, we might use a proper config loader, but os.getenv is fine for now
    connection_string = os.getenv("MONGODB_CONNECTION_STRING")
    db_name = os.getenv("DATABASE_NAME", "tunequest")

    if not connection_string:
        raise ValueError("MONGODB_CONNECTION_STRING is not set in .env file")

    # 2. Create Motor Client
    client = AsyncIOMotorClient(connection_string)
    database: AsyncDatabase = cast(AsyncDatabase, client[db_name])

    # 3. Initialize Beanie with the Document classes
    await init_beanie(
        database=database,
        document_models=[
            User,
            Song,
            DailySchedule,
            GameStats
        ]
    )
    print("✅ Connected to Azure Cosmos DB (MongoDB)")