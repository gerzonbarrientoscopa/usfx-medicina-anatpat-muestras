from motor.motor_asyncio import AsyncIOMotorClient
from typing import Optional
import os

class Database:
    client: Optional[AsyncIOMotorClient] = None
    
    @classmethod
    async def connect_to_database(cls, db_url: str, db_name: str):
        """Conectar a MongoDB"""
        cls.client = AsyncIOMotorClient(db_url)
        return cls.client[db_name]
    
    @classmethod
    async def close_database_connection(cls):
        """Cerrar conexión a MongoDB"""
        if cls.client:
            cls.client.close()

async def get_database(db_name: str):
    """Dependency para obtener la base de datos"""
    mongo_url = os.environ.get('MONGO_URL', 'mongodb://localhost:27017')
    db = await Database.connect_to_database(mongo_url, db_name)
    try:
        yield db
    finally:
        pass  # La conexión se mantiene abierta para reutilización
