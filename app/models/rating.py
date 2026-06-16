import sqlite3
from app.models import get_db_connection

class Rating:
    @staticmethod
    def create(match_id, evaluator_id, evaluatee_id, stars, comment):
        """
        新增共乘評價。
        :param match_id: 對應的共乘匹配 ID
        :param evaluator_id: 評價發起人 ID
        :param evaluatee_id: 被評價人 ID
        :param stars: 星等 (1-5)
        :param comment: 評語
        """
        try:
            with get_db_connection() as conn:
                cursor = conn.cursor()
                
                # 檢查是否已評價過該匹配行程以防止重複評價
                cursor.execute(
                    "SELECT id FROM ratings WHERE match_id = ? AND evaluator_id = ?",
                    (match_id, evaluator_id)
                )
                if cursor.fetchone():
                    return None
                
                cursor.execute(
                    """INSERT INTO ratings (match_id, evaluator_id, evaluatee_id, stars, comment)
                       VALUES (?, ?, ?, ?, ?)""",
                    (match_id, evaluator_id, evaluatee_id, stars, comment.strip() if comment else "")
                )
                conn.commit()
                return cursor.lastrowid
        except Exception as e:
            print(f"Error creating rating: {e}")
            return None

    @staticmethod
    def get_by_evaluatee_id(evaluatee_id):
        """
        取得特定使用者收到的所有評價列表，包含評價者的姓名。
        """
        try:
            with get_db_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """SELECT r.*, u.name as evaluator_name, u.student_id as evaluator_student_id
                       FROM ratings r
                       JOIN users u ON r.evaluator_id = u.id
                       WHERE r.evaluatee_id = ?
                       ORDER BY r.created_at DESC""",
                    (evaluatee_id,)
                )
                return cursor.fetchall()
        except Exception as e:
            print(f"Error getting ratings for user {evaluatee_id}: {e}")
            return []

    @staticmethod
    def has_user_rated(match_id, evaluator_id):
        """
        檢查使用者是否已經針對此匹配行程寫過評價。
        """
        try:
            with get_db_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT 1 FROM ratings WHERE match_id = ? AND evaluator_id = ?",
                    (match_id, evaluator_id)
                )
                return cursor.fetchone() is not None
        except Exception as e:
            print(f"Error checking user rating: {e}")
            return False
