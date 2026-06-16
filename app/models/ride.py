import sqlite3
from app.models import get_db_connection

class Ride:
    @staticmethod
    def create(user_id, type, start_point, destination, departure_time, seats):
        """
        發布新行程。
        :param user_id: 發布者 ID
        :param type: 'offer' (司機) 或 'request' (乘客)
        :param start_point: 出發地
        :param destination: 目的地
        :param departure_time: 出發時間 (格式 YYYY-MM-DD HH:MM)
        :param seats: 空位數或需求人數
        :return: 新行程 ID 或 None
        """
        try:
            # 標準化時間格式：若含有 'T' 則替換為空格，以便 SQLite 時間函數比對
            formatted_time = departure_time.replace('T', ' ')
            if len(formatted_time) == 16: # 確保有秒數或一致格式
                formatted_time += ":00"

            with get_db_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """INSERT INTO rides (user_id, type, start_point, destination, departure_time, seats, status)
                       VALUES (?, ?, ?, ?, ?, ?, 'open')""",
                    (user_id, type, start_point.strip(), destination.strip(), formatted_time, seats)
                )
                conn.commit()
                return cursor.lastrowid
        except Exception as e:
            print(f"Error creating ride: {e}")
            return None

    @staticmethod
    def get_by_id(ride_id):
        """
        取得單筆行程，並連同發布者的姓名與電話一併查出。
        """
        try:
            with get_db_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """SELECT r.*, u.name as user_name, u.phone as user_phone, u.student_id as user_student_id
                       FROM rides r
                       JOIN users u ON r.user_id = u.id
                       WHERE r.id = ?""",
                    (ride_id,)
                )
                return cursor.fetchone()
        except Exception as e:
            print(f"Error getting ride {ride_id}: {e}")
            return None

    @staticmethod
    def get_all(filters=None):
        """
        獲取行程列表，支援篩選。
        :param filters: dict, 支援 type, start_point, destination, date, status 等篩選
        """
        try:
            query = """SELECT r.*, u.name as user_name
                       FROM rides r
                       JOIN users u ON r.user_id = u.id
                       WHERE 1=1"""
            params = []

            if filters:
                if filters.get('type'):
                    query += " AND r.type = ?"
                    params.append(filters['type'])
                if filters.get('start_point'):
                    query += " AND r.start_point LIKE ?"
                    params.append(f"%{filters['start_point'].strip()}%")
                if filters.get('destination'):
                    query += " AND r.destination LIKE ?"
                    params.append(f"%{filters['destination'].strip()}%")
                if filters.get('date'):
                    query += " AND date(r.departure_time) = date(?)"
                    params.append(filters['date'])
                if filters.get('status'):
                    query += " AND r.status = ?"
                    params.append(filters['status'])
                else:
                    query += " AND r.status = 'open'"
                if filters.get('exclude_user_id'):
                    query += " AND r.user_id != ?"
                    params.append(filters['exclude_user_id'])

            query += " ORDER BY r.departure_time ASC"

            with get_db_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(query, params)
                return cursor.fetchall()
        except Exception as e:
            print(f"Error getting rides: {e}")
            return []

    @staticmethod
    def update(ride_id, data):
        """
        更新行程資料。
        """
        try:
            fields = []
            params = []
            for k, v in data.items():
                if k == 'departure_time':
                    v = v.replace('T', ' ')
                    if len(v) == 16:
                        v += ":00"
                fields.append(f"{k} = ?")
                params.append(v)
            params.append(ride_id)

            query = f"UPDATE rides SET {', '.join(fields)} WHERE id = ?"
            with get_db_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(query, params)
                conn.commit()
                return cursor.rowcount > 0
        except Exception as e:
            print(f"Error updating ride {ride_id}: {e}")
            return False

    @staticmethod
    def delete(ride_id):
        """
        刪除（取消）行程。
        """
        try:
            with get_db_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("DELETE FROM rides WHERE id = ?", (ride_id,))
                conn.commit()
                return cursor.rowcount > 0
        except Exception as e:
            print(f"Error deleting ride {ride_id}: {e}")
            return False

    @staticmethod
    def get_matches(ride_id):
        """
        智慧匹配演算法：
        尋找與指定行程起點、終點相同，狀態為 open，發布者不同，
        且出發時間相差在正負 2 小時（7200 秒）內的對應行程。
        """
        try:
            ride = Ride.get_by_id(ride_id)
            if not ride:
                return []

            target_type = 'request' if ride['type'] == 'offer' else 'offer'
            target_time = ride['departure_time']

            # 智慧匹配 SQL，使用 strftime('%s') 計算秒數差距
            query = """
                SELECT r.*, u.name as user_name,
                ABS(strftime('%s', r.departure_time) - strftime('%s', ?)) as time_diff
                FROM rides r
                JOIN users u ON r.user_id = u.id
                WHERE r.type = ?
                  AND r.status = 'open'
                  AND r.user_id != ?
                  AND r.start_point = ?
                  AND r.destination = ?
                  AND ABS(strftime('%s', r.departure_time) - strftime('%s', ?)) <= 7200
                ORDER BY time_diff ASC
            """
            params = [target_time, target_type, ride['user_id'], ride['start_point'], ride['destination'], target_time]

            with get_db_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(query, params)
                return cursor.fetchall()
        except Exception as e:
            print(f"Error matching rides for {ride_id}: {e}")
            return []
