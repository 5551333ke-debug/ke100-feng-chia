import sqlite3
from app.models import get_db_connection

class Notification:
    @staticmethod
    def send(user_id, message):
        """
        向指定使用者發送通知。
        """
        try:
            with get_db_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "INSERT INTO notifications (user_id, message, is_read) VALUES (?, ?, 0)",
                    (user_id, message.strip())
                )
                conn.commit()
                return cursor.lastrowid
        except Exception as e:
            print(f"Error sending notification to user {user_id}: {e}")
            return None

    @staticmethod
    def get_unread_by_user(user_id):
        """
        獲取特定使用者的所有未讀通知。
        """
        try:
            with get_db_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT * FROM notifications WHERE user_id = ? AND is_read = 0 ORDER BY created_at DESC",
                    (user_id,)
                )
                return cursor.fetchall()
        except Exception as e:
            print(f"Error getting unread notifications: {e}")
            return []

    @staticmethod
    def get_all_by_user(user_id, limit=50):
        """
        獲取使用者的所有通知（包含已讀與未讀）。
        """
        try:
            with get_db_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT * FROM notifications WHERE user_id = ? ORDER BY created_at DESC LIMIT ?",
                    (user_id, limit)
                )
                return cursor.fetchall()
        except Exception as e:
            print(f"Error getting all notifications: {e}")
            return []

    @staticmethod
    def mark_as_read(notification_id):
        """
        將單一通知標記為已讀。
        """
        try:
            with get_db_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "UPDATE notifications SET is_read = 1 WHERE id = ?",
                    (notification_id,)
                )
                conn.commit()
                return cursor.rowcount > 0
        except Exception as e:
            print(f"Error marking notification {notification_id} as read: {e}")
            return False

    @staticmethod
    def mark_all_as_read(user_id):
        """
        將該使用者所有通知標記為已讀。
        """
        try:
            with get_db_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "UPDATE notifications SET is_read = 1 WHERE user_id = ?",
                    (user_id,)
                )
                conn.commit()
                return True
        except Exception as e:
            print(f"Error marking all notifications for user {user_id} as read: {e}")
            return False
