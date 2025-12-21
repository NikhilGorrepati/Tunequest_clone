import os
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase # Change here
from beanie import init_beanie
from app.models import User, Song, DailySchedule, GameStats

async def init_db():
    # 1. Get Connection String from Env
    connection_string = os.getenv("MONGODB_CONNECTION_STRING")
    db_name = os.getenv("DATABASE_NAME", "tunequest")

    if not connection_string:
        raise ValueError("MONGODB_CONNECTION_STRING is not set in .env file")

    # 2. Create Motor Client
    client = AsyncIOMotorClient(connection_string)
    # Use the Motor database type directly
    database: AsyncIOMotorDatabase = client[db_name] 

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