"""Database initialization and schema"""
import aiosqlite
from pathlib import Path
from asura.config.settings import settings


async def init_database(db_path: str = None) -> None:
    """初始化数据库"""
    if db_path is None:
        db_path = settings.database_path

    # Ensure parent directory exists
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    async with aiosqlite.connect(db_path) as db:
        # Events table
        await db.execute("""
            CREATE TABLE IF NOT EXISTS events (
                event_id TEXT PRIMARY KEY,
                event_type TEXT NOT NULL,
                priority TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                snapshot_id TEXT,
                facts TEXT,
                action_taken TEXT,
                agent_response TEXT,
                created_at TEXT NOT NULL
            )
        """)

        # Conversation sessions table
        await db.execute("""
            CREATE TABLE IF NOT EXISTS conversation_sessions (
                session_id TEXT PRIMARY KEY,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                metadata TEXT
            )
        """)

        # Conversation messages table
        await db.execute("""
            CREATE TABLE IF NOT EXISTS conversation_messages (
                message_id TEXT PRIMARY KEY,
                session_id TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                intent TEXT,
                snapshot_id TEXT,
                data_sources TEXT,
                FOREIGN KEY (session_id) REFERENCES conversation_sessions(session_id)
            )
        """)

        # Environment snapshots table (for reference)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS environment_snapshots (
                snapshot_id TEXT PRIMARY KEY,
                timestamp TEXT NOT NULL,
                data TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)

        await db.commit()


async def get_database():
    """获取数据库连接"""
    db_path = settings.database_path
    return await aiosqlite.connect(db_path)
