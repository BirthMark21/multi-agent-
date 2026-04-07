"""Initialize the database - create database and all tables"""
import asyncio
import sys
from sqlalchemy import create_engine, text
from sqlalchemy.ext.asyncio import create_async_engine

from infrastructure.db.models import Base
from config.settings import settings


async def create_database():
    """Create the database if it doesn't exist"""
    # Parse the database URL to get connection details
    db_url = settings.DATABASE_URL
    
    # Extract database name from URL
    # Format: postgresql+asyncpg://user:pass@host:port/dbname
    parts = db_url.split('/')
    db_name = parts[-1]
    base_url = '/'.join(parts[:-1])
    
    print(f"Creating database: {db_name}")
    
    # Connect to postgres database to create our database
    postgres_url = f"{base_url}/postgres"
    
    try:
        engine = create_async_engine(postgres_url, isolation_level="AUTOCOMMIT")
        
        async with engine.connect() as conn:
            # Check if database exists
            result = await conn.execute(
                text(f"SELECT 1 FROM pg_database WHERE datname = '{db_name}'")
            )
            exists = result.fetchone()
            
            if not exists:
                await conn.execute(text(f"CREATE DATABASE {db_name}"))
                print(f"✓ Database '{db_name}' created successfully!")
            else:
                print(f"✓ Database '{db_name}' already exists")
        
        await engine.dispose()
        
    except Exception as e:
        print(f"✗ Error creating database: {e}")
        print("\nPlease ensure:")
        print("1. PostgreSQL is running")
        print("2. The connection details in .env are correct")
        print("3. The postgres user has permission to create databases")
        sys.exit(1)


async def create_tables():
    """Create all tables defined in models"""
    print("\nCreating tables...")
    
    try:
        engine = create_async_engine(settings.DATABASE_URL, echo=True)
        
        async with engine.begin() as conn:
            # Drop all tables (optional - comment out if you want to keep existing data)
            # await conn.run_sync(Base.metadata.drop_all)
            
            # Create all tables
            await conn.run_sync(Base.metadata.create_all)
        
        await engine.dispose()
        
        print("\n✓ All tables created successfully!")
        print("\nCreated tables:")
        print("  - users")
        print("  - research_tasks")
        print("  - reports")
        print("  - agent_logs")
        print("  - content_templates")
        print("  - content_pieces")
        print("  - media_assets")
        print("  - seo_analysis")
        print("  - brand_voices")
        print("  - publish_logs")
        print("  - collaboration")
        print("  - analytics")
        print("  - brand_themes")
        print("  - audio_assets")
        print("  - video_assets")
        
    except Exception as e:
        print(f"\n✗ Error creating tables: {e}")
        sys.exit(1)


async def main():
    """Main function"""
    print("=" * 60)
    print("Database Initialization Script")
    print("=" * 60)
    
    # Step 1: Create database
    await create_database()
    
    # Step 2: Create tables
    await create_tables()
    
    print("\n" + "=" * 60)
    print("Database initialization complete!")
    print("=" * 60)
    print("\nYou can now start the application with:")
    print("  uvicorn api.main:app --reload --host 0.0.0.0 --port 8000")


if __name__ == "__main__":
    asyncio.run(main())
