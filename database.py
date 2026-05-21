import sqlite3
from datetime import datetime
from loguru import logger

class DatabaseManager:
    def __init__(self, db_path):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        """初始化資料庫，建立已發送文章紀錄表"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS sent_articles (
                        article_id TEXT PRIMARY KEY,
                        board TEXT,
                        title TEXT,
                        sent_at TIMESTAMP
                    )
                ''')
                conn.commit()
        except Exception as e:
            logger.error(f"資料庫初始化失敗: {e}")

    def is_already_sent(self, article_id):
        """檢查文章是否已經發送過"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT 1 FROM sent_articles WHERE article_id = ?", (article_id,))
                return cursor.fetchone() is not None
        except Exception as e:
            logger.error(f"查詢資料庫失敗: {e}")
            return False

    def mark_as_sent(self, article_id, board, title):
        """將文章標記為已發送"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "INSERT INTO sent_articles (article_id, board, title, sent_at) VALUES (?, ?, ?, ?)",
                    (article_id, board, title, datetime.now())
                )
                conn.commit()
        except Exception as e:
            logger.error(f"寫入資料庫失敗: {e}")

if __name__ == "__main__":
    # 簡單測試
    db = DatabaseManager("test_ptt.db")
    test_id = "M.123456.A.789"
    print(f"Is already sent? {db.is_already_sent(test_id)}")
    db.mark_as_sent(test_id, "MacShop", "Test Article")
    print(f"Is already sent now? {db.is_already_sent(test_id)}")
