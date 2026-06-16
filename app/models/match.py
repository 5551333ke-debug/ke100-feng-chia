import sqlite3
from app.models import get_db_connection

class Match:
    @staticmethod
    def create(driver_ride_id, passenger_ride_id):
        """
        建立新的共乘申請（預設狀態為 pending）。
        """
        try:
            with get_db_connection() as conn:
                cursor = conn.cursor()
                # 檢查是否已存在相同的匹配申請
                cursor.execute(
                    "SELECT id FROM matches WHERE driver_ride_id = ? AND passenger_ride_id = ?",
                    (driver_ride_id, passenger_ride_id)
                )
                existing = cursor.fetchone()
                if existing:
                    return existing['id']

                cursor.execute(
                    "INSERT INTO matches (driver_ride_id, passenger_ride_id, status) VALUES (?, ?, 'pending')",
                    (driver_ride_id, passenger_ride_id)
                )
                conn.commit()
                return cursor.lastrowid
        except Exception as e:
            print(f"Error creating match: {e}")
            return None

    @staticmethod
    def get_by_id(match_id):
        """
        取得單筆匹配詳細資料，包含雙方的行程與使用者資料。
        """
        try:
            with get_db_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """SELECT m.*,
                       dr.start_point, dr.destination, dr.departure_time, dr.seats as driver_seats, dr.user_id as driver_user_id,
                       pr.seats as passenger_seats, pr.user_id as passenger_user_id,
                       du.name as driver_name, du.phone as driver_phone,
                       pu.name as passenger_name, pu.phone as passenger_phone
                       FROM matches m
                       JOIN rides dr ON m.driver_ride_id = dr.id
                       JOIN rides pr ON m.passenger_ride_id = pr.id
                       JOIN users du ON dr.user_id = du.id
                       JOIN users pu ON pr.user_id = pu.id
                       WHERE m.id = ?""",
                    (match_id,)
                )
                return cursor.fetchone()
        except Exception as e:
            print(f"Error getting match {match_id}: {e}")
            return None

    @staticmethod
    def update_status(match_id, status):
        """
        更新匹配狀態。如果狀態變更為 'accepted'，則自動將關聯的兩個行程狀態改為 'matched'。
        如果狀態為 'completed'，則將兩個行程狀態改為 'completed'。
        """
        try:
            with get_db_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "UPDATE matches SET status = ? WHERE id = ?",
                    (status, match_id)
                )
                
                # 取得這筆匹配對應的行程 ID
                cursor.execute(
                    "SELECT driver_ride_id, passenger_ride_id FROM matches WHERE id = ?",
                    (match_id,)
                )
                match_row = cursor.fetchone()
                
                if match_row:
                    driver_ride_id = match_row['driver_ride_id']
                    passenger_ride_id = match_row['passenger_ride_id']
                    
                    if status == 'accepted':
                        # 將兩個行程都設為 matched
                        cursor.execute("UPDATE rides SET status = 'matched' WHERE id IN (?, ?)", (driver_ride_id, passenger_ride_id))
                    elif status == 'completed':
                        # 將兩個行程都設為 completed
                        cursor.execute("UPDATE rides SET status = 'completed' WHERE id IN (?, ?)", (driver_ride_id, passenger_ride_id))
                    elif status == 'rejected':
                        # 如果拒絕，將兩個行程設回 open，好讓其他乘客/司機可以申請
                        cursor.execute("UPDATE rides SET status = 'open' WHERE id IN (?, ?)", (driver_ride_id, passenger_ride_id))
                
                conn.commit()
                return True
        except Exception as e:
            print(f"Error updating match status: {e}")
            return False

    @staticmethod
    def get_user_matches(user_id):
        """
        查詢與某使用者相關的所有匹配行程（作為司機或作為乘客）。
        """
        try:
            with get_db_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """SELECT m.*,
                       dr.start_point, dr.destination, dr.departure_time, dr.user_id as driver_user_id,
                       pr.user_id as passenger_user_id,
                       du.name as driver_name, pu.name as passenger_name
                       FROM matches m
                       JOIN rides dr ON m.driver_ride_id = dr.id
                       JOIN rides pr ON m.passenger_ride_id = pr.id
                       JOIN users du ON dr.user_id = du.id
                       JOIN users pu ON pr.user_id = pu.id
                       WHERE dr.user_id = ? OR pr.user_id = ?
                       ORDER BY m.created_at DESC""",
                    (user_id, user_id)
                )
                return cursor.fetchall()
        except Exception as e:
            print(f"Error getting user matches: {e}")
            return []
