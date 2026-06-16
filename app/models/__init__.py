import sqlite3
import os

# 定義資料庫檔案路徑，確保與 instance/database.db 相符
DATABASE_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'instance', 'database.db')

def get_db_connection():
    """
    建立並回傳 SQLite 資料庫連線。
    設定 Row Factory 以便用欄位名稱取值，並啟用 PRAGMA foreign_keys = ON 以支持外鍵約束。
    """
    os.makedirs(os.path.dirname(DATABASE_PATH), exist_ok=True)
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn
