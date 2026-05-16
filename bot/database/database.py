import aiosqlite
from typing import Optional, List
from ..config import Config


class Database:
    """Управление базой данных SQLite"""
    
    def __init__(self, db_path: str = None):
        self.db_path = db_path or Config.DATABASE_PATH
        self._connection: Optional[aiosqlite.Connection] = None
    
    async def connect(self):
        """Подключение к БД"""
        self._connection = await aiosqlite.connect(self.db_path)
        self._connection.row_factory = aiosqlite.Row
        await self._create_tables()
    
    async def disconnect(self):
        """Отключение от БД"""
        if self._connection:
            await self._connection.close()
    
    async def _create_tables(self):
        """Создание таблиц"""
        await self._connection.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                telegram_id INTEGER UNIQUE NOT NULL,
                username TEXT,
                first_name TEXT,
                last_name TEXT,
                is_approved INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        await self._connection.execute("""
            CREATE TABLE IF NOT EXISTS access_requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                telegram_id INTEGER NOT NULL,
                username TEXT,
                first_name TEXT,
                last_name TEXT,
                status TEXT DEFAULT 'pending',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                reviewed_at TIMESTAMP,
                reviewed_by INTEGER
            )
        """)
        
        await self._connection.execute("""
            CREATE TABLE IF NOT EXISTS search_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                query TEXT NOT NULL,
                provider TEXT NOT NULL,
                results_count INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
        """)
        
        await self._connection.execute("""
            CREATE TABLE IF NOT EXISTS part_analogues (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                original_article TEXT NOT NULL,
                analogue_article TEXT NOT NULL,
                provider TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(original_article, analogue_article, provider)
            )
        """)
        
        await self._connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_search_user 
            ON search_history(user_id, created_at)
        """)
        
        await self._connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_analogues_original 
            ON part_analogues(original_article, provider)
        """)
        
        await self._connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_users_approved 
            ON users(is_approved, telegram_id)
        """)
        
        await self._connection.commit()
    
    # ========== Пользователи ==========
    
    async def add_user(
        self, 
        telegram_id: int, 
        username: str = None,
        first_name: str = None,
        last_name: str = None
    ) -> int:
        """Добавить пользователя или обновить данные"""
        cursor = await self._connection.execute("""
            INSERT INTO users (telegram_id, username, first_name, last_name)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(telegram_id) DO UPDATE SET
                username = excluded.username,
                first_name = excluded.first_name,
                last_name = excluded.last_name,
                updated_at = CURRENT_TIMESTAMP
        """, (telegram_id, username, first_name, last_name))
        
        await self._connection.commit()
        return cursor.lastrowid
    
    async def get_user(self, telegram_id: int) -> Optional[dict]:
        """Получить пользователя по telegram_id"""
        cursor = await self._connection.execute(
            "SELECT * FROM users WHERE telegram_id = ?",
            (telegram_id,)
        )
        row = await cursor.fetchone()
        return dict(row) if row else None
    
    async def get_all_users(self) -> List[dict]:
        """Получить всех пользователей"""
        cursor = await self._connection.execute("SELECT * FROM users ORDER BY created_at DESC")
        return [dict(row) for row in await cursor.fetchall()]
    
    # ========== История поиска ==========
    
    async def add_search(
        self, 
        user_id: int, 
        query: str, 
        provider: str,
        results_count: int = 0
    ) -> int:
        """Добавить запись в историю поиска"""
        cursor = await self._connection.execute("""
            INSERT INTO search_history (user_id, query, provider, results_count)
            VALUES (?, ?, ?, ?)
        """, (user_id, query, provider, results_count))
        
        await self._connection.commit()
        return cursor.lastrowid
    
    async def get_search_history(
        self, 
        user_id: int, 
        limit: int = 10
    ) -> List[dict]:
        """Получить историю поиска пользователя"""
        cursor = await self._connection.execute("""
            SELECT * FROM search_history 
            WHERE user_id = ? 
            ORDER BY created_at DESC 
            LIMIT ?
        """, (user_id, limit))
        
        return [dict(row) for row in await cursor.fetchall()]
    
    # ========== Аналоги запчастей ==========
    
    async def add_analogue(
        self, 
        original_article: str, 
        analogue_article: str,
        provider: str
    ) -> int:
        """Добавить аналог запчасти"""
        cursor = await self._connection.execute("""
            INSERT OR IGNORE INTO part_analogues 
            (original_article, analogue_article, provider)
            VALUES (?, ?, ?)
        """, (original_article, analogue_article, provider))
        
        await self._connection.commit()
        return cursor.lastrowid
    
    async def get_analogues(
        self, 
        original_article: str,
        provider: str = None
    ) -> List[dict]:
        """Получить все аналоги для оригинального артикула"""
        if provider:
            cursor = await self._connection.execute("""
                SELECT * FROM part_analogues 
                WHERE original_article = ? AND provider = ?
            """, (original_article, provider))
        else:
            cursor = await self._connection.execute("""
                SELECT * FROM part_analogues 
                WHERE original_article = ?
            """, (original_article,))
        
        return [dict(row) for row in await cursor.fetchall()]
    
    async def clear_analogues(self, original_article: str, provider: str = None):
        """Удалить аналоги для артикула"""
        if provider:
            await self._connection.execute("""
                DELETE FROM part_analogues
                WHERE original_article = ? AND provider = ?
            """, (original_article, provider))
        else:
            await self._connection.execute("""
                DELETE FROM part_analogues
                WHERE original_article = ?
            """, (original_article,))

        await self._connection.commit()

    # ========== Заявки на доступ ==========

    async def create_access_request(
        self,
        telegram_id: int,
        username: str = None,
        first_name: str = None,
        last_name: str = None
    ) -> int:
        """Создать заявку на доступ"""
        cursor = await self._connection.execute("""
            INSERT INTO access_requests (telegram_id, username, first_name, last_name)
            VALUES (?, ?, ?, ?)
        """, (telegram_id, username, first_name, last_name))

        await self._connection.commit()
        return cursor.lastrowid

    async def get_pending_requests(self) -> List[dict]:
        """Получить все ожидающие заявки"""
        cursor = await self._connection.execute("""
            SELECT * FROM access_requests
            WHERE status = 'pending'
            ORDER BY created_at ASC
        """)
        return [dict(row) for row in await cursor.fetchall()]

    async def review_request(
        self,
        request_id: int,
        approved: bool,
        reviewer_id: int
    ) -> bool:
        """Рассмотреть заявку (одобрить/отклонить)"""
        cursor = await self._connection.execute(
            "SELECT telegram_id, username, first_name, last_name FROM access_requests WHERE id = ?",
            (request_id,)
        )
        row = await cursor.fetchone()
        if not row:
            return False

        telegram_id, username, first_name, last_name = row
        status = 'approved' if approved else 'declined'

        # Обновляем заявку
        await self._connection.execute("""
            UPDATE access_requests
            SET status = ?, reviewed_at = CURRENT_TIMESTAMP, reviewed_by = ?
            WHERE id = ?
        """, (status, reviewer_id, request_id))

        # Если одобрено - добавляем/обновляем пользователя
        if approved:
            await self._connection.execute("""
                INSERT INTO users (telegram_id, username, first_name, last_name, is_approved)
                VALUES (?, ?, ?, ?, 1)
                ON CONFLICT(telegram_id) DO UPDATE SET
                    username = excluded.username,
                    first_name = excluded.first_name,
                    last_name = excluded.last_name,
                    is_approved = 1,
                    updated_at = CURRENT_TIMESTAMP
            """, (telegram_id, username, first_name, last_name))

        await self._connection.commit()
        return True

    async def is_user_approved(self, telegram_id: int) -> bool:
        """Проверить есть ли у пользователя доступ"""
        cursor = await self._connection.execute(
            "SELECT is_approved FROM users WHERE telegram_id = ?",
            (telegram_id,)
        )
        row = await cursor.fetchone()
        return row is not None and row[0] == 1
