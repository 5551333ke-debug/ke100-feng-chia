import sqlite3
from app.models import get_db_connection

class User:
    @staticmethod
    def create(student_id, email, password_hash, name, phone, student_card_url=""):
        """
        註冊新使用者。
        :param student_id: 學號 (例如 d1101234)
        :param email: 逢甲學校信箱
        :param password_hash: 加密後的密碼
        :param name: 姓名
        :param phone: 聯絡電話
        :param student_card_url: 學生證照片網址
        :return: 新增的使用者 ID 或 None (若重複註冊)
        """
        try:
            with get_db_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "INSERT INTO users (student_id, email, password_hash, name, phone, student_card_url) VALUES (?, ?, ?, ?, ?, ?)",
                    (student_id.strip(), email.strip(), password_hash, name.strip(), phone.strip(), student_card_url.strip())
                )
                conn.commit()
                return cursor.lastrowid
        except sqlite3.IntegrityError:
            return None
        except Exception as e:
            print(f"Error creating user: {e}")
            return None

    @staticmethod
    def get_by_id(user_id):
        """
        透過使用者 ID 取得資料。
        :param user_id: 使用者 ID
        :return: User row 或是 None
        """
        try:
            with get_db_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
                return cursor.fetchone()
        except Exception as e:
            print(f"Error getting user by id: {e}")
            return None

    @staticmethod
    def get_by_student_id(student_id):
        """
        透過學號取得資料（登入驗證用）。
        :param student_id: 學號
        :return: User row 或是 None
        """
        try:
            with get_db_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT * FROM users WHERE student_id = ?", (student_id.strip(),))
                return cursor.fetchone()
        except Exception as e:
            print(f"Error getting user by student_id: {e}")
            return None

    @staticmethod
    def get_by_email(email):
        """
        透過信箱取得資料。
        :param email: 信箱
        :return: User row 或是 None
        """
        try:
            with get_db_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT * FROM users WHERE email = ?", (email.strip(),))
                return cursor.fetchone()
        except Exception as e:
            print(f"Error getting user by email: {e}")
            return None

    @staticmethod
    def get_rating_info(user_id):
        """
        取得使用者的平均星等與總評價數。
        :param user_id: 被評價的使用者 ID
        :return: dict 包含 average_stars (float) 與 total_ratings (int)
        """
        try:
            with get_db_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT AVG(stars), COUNT(id) FROM ratings WHERE evaluatee_id = ?",
                    (user_id,)
                )
                row = cursor.fetchone()
                avg_stars = round(row[0], 1) if row[0] is not None else 0.0
                total_ratings = row[1]
                return {
                    "average_stars": avg_stars,
                    "total_ratings": total_ratings
                }
        except Exception as e:
            print(f"Error getting rating info for user {user_id}: {e}")
            return {"average_stars": 0.0, "total_ratings": 0}
