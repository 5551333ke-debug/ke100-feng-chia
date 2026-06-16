import os
from werkzeug.security import generate_password_hash
from app import create_app, init_db
from app.models import get_db_connection

def seed_data():
    """
    為系統寫入測試資料 (Seed Data)。
    包含 5 位逢甲學生、4 個行程、1 組已完成的共乘匹配與評價，以便立即可看展示效果。
    """
    with get_db_connection() as conn:
        cursor = conn.cursor()
        
        # 檢查是否已有資料，防重複寫入
        cursor.execute("SELECT COUNT(id) FROM users")
        if cursor.fetchone()[0] > 0:
            print("資料庫已有測試資料，跳過 seeding。")
            return
            
        print("開始寫入測試資料...")
        
        # 1. 寫入使用者 (密碼皆為 password123)
        pwd = generate_password_hash("password123")
        card_dummy = "https://picsum.photos/400/250"
        users = [
            ("d1101234", "d1101234@mail.fcu.edu.tw", pwd, "周佳叡", "0911222333", card_dummy),
            ("d1105678", "d1105678@mail.fcu.edu.tw", pwd, "林采辰", "0922333444", card_dummy),
            ("d1109999", "d1109999@mail.fcu.edu.tw", pwd, "劉宥君", "0933444555", card_dummy),
            ("d1108888", "d1108888@mail.fcu.edu.tw", pwd, "柯芊渝", "0944555666", card_dummy),
            ("d1107777", "d1107777@mail.fcu.edu.tw", pwd, "鍾沐庭", "0955666777", card_dummy)
        ]
        cursor.executemany(
            "INSERT INTO users (student_id, email, password_hash, name, phone, student_card_url) VALUES (?, ?, ?, ?, ?, ?)",
            users
        )
        
        # 獲取寫入後的 ID
        cursor.execute("SELECT id, name FROM users")
        user_ids = {row['name']: row['id'] for row in cursor.fetchall()}
        
        # 2. 寫入行程 (Rides)
        # 2.1 匹配組 1：逢甲 ➔ 台中高鐵 (時間相差 30 分鐘，將會智慧媒合)
        # 司機 周佳叡 (d1101234)
        cursor.execute(
            """INSERT INTO rides (user_id, type, start_point, destination, departure_time, seats, status)
               VALUES (?, 'offer', '逢甲大學', '台中高鐵站', '2026-06-25 14:00:00', 3, 'open')""",
            (user_ids["周佳叡"],)
        )
        # 乘客 林采辰 (d1105678)
        cursor.execute(
            """INSERT INTO rides (user_id, type, start_point, destination, departure_time, seats, status)
               VALUES (?, 'request', '逢甲大學', '台中高鐵站', '2026-06-25 14:30:00', 1, 'open')""",
            (user_ids["林采辰"],)
        )
        
        # 2.2 匹配組 2：台中火車站 ➔ 逢甲大學 (時間相差 15 分鐘)
        # 司機 劉宥君 (d1109999)
        cursor.execute(
            """INSERT INTO rides (user_id, type, start_point, destination, departure_time, seats, status)
               VALUES (?, 'offer', '台中火車站', '逢甲大學', '2026-06-25 18:00:00', 4, 'open')""",
            (user_ids["劉宥君"],)
        )
        # 乘客 柯芊渝 (d1108888)
        cursor.execute(
            """INSERT INTO rides (user_id, type, start_point, destination, departure_time, seats, status)
               VALUES (?, 'request', '台中火車站', '逢甲大學', '2026-06-25 18:15:00', 2, 'open')""",
            (user_ids["柯芊渝"],)
        )
        
        # 2.3 歷史已完成組：逢甲 ➔ 台北車站 (用來展示歷史評價)
        # 司機 周佳叡 (d1101234)
        cursor.execute(
            """INSERT INTO rides (user_id, type, start_point, destination, departure_time, seats, status)
               VALUES (?, 'offer', '逢甲大學', '台北車站', '2026-06-10 09:00:00', 3, 'completed')""",
            (user_ids["周佳叡"],)
        )
        ride_offer_completed = cursor.lastrowid
        
        # 乘客 鍾沐庭 (d1107777)
        cursor.execute(
            """INSERT INTO rides (user_id, type, start_point, destination, departure_time, seats, status)
               VALUES (?, 'request', '逢甲大學', '台北車站', '2026-06-10 09:00:00', 1, 'completed')""",
            (user_ids["鍾沐庭"],)
        )
        ride_request_completed = cursor.lastrowid
        
        # 3. 寫入 Match
        cursor.execute(
            """INSERT INTO matches (driver_ride_id, passenger_ride_id, status)
               VALUES (?, ?, 'completed')""",
            (ride_offer_completed, ride_request_completed)
        )
        match_completed_id = cursor.lastrowid
        
        # 4. 寫入 Rating (鍾沐庭評價周佳叡，給予 5 星評價)
        cursor.execute(
            """INSERT INTO ratings (match_id, evaluator_id, evaluatee_id, stars, comment)
               VALUES (?, ?, ?, 5, '司機開車非常穩，而且準時在逢甲門口碰面，人超好，大推！')""",
            (match_completed_id, user_ids["鍾沐庭"], user_ids["周佳叡"])
        )
        
        # 5. 寫入系統通知
        cursor.execute(
            """INSERT INTO notifications (user_id, message, is_read)
               VALUES (?, '歡迎使用逢甲大學生共乘平台！您可以前往個人檔案查看您目前的歷史評分。', 0)""",
            (user_ids["周佳叡"],)
        )
        
        conn.commit()
        print("測試資料寫入成功！")

if __name__ == '__main__':
    app = create_app()
    # 確保資料庫結構被正確初始化
    print("正在初始化資料庫...")
    init_db(app)
    # 注入測試資料
    seed_data()
    
    print("\n系統準備就緒！正在啟動 Flask 服務...")
    app.run(debug=True, port=5000)
