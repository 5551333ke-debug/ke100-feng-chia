"""
啟動 Flask + Cloudflare Tunnel，自動印出公開網址。
使用方式：python start_public.py
"""
import subprocess
import threading
import time
import re
import os
import sys
from werkzeug.security import generate_password_hash
from app import create_app, init_db

# 找已下載的 cloudflared.exe 路徑
def find_cloudflared():
    # flask-cloudflared 通常把它放在 home dir 下
    possible = [
        os.path.join(os.path.expanduser("~"), ".cloudflared", "cloudflared.exe"),
        os.path.join(os.path.expanduser("~"), "cloudflared.exe"),
    ]
    # 也搜尋 pyngrok 路徑附近
    for root, dirs, files in os.walk(os.path.expanduser("~")):
        for f in files:
            if f == "cloudflared.exe":
                return os.path.join(root, f)
        # 不往太深層找
        if root.count(os.sep) - os.path.expanduser("~").count(os.sep) > 4:
            break
    return None

def seed_data():
    from app.models import get_db_connection
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(id) FROM users")
        if cursor.fetchone()[0] > 0:
            return
        pwd = generate_password_hash("password123")
        card_dummy = "https://picsum.photos/400/250"
        users = [
            ("d1101234", "d1101234@mail.fcu.edu.tw", pwd, "周佳叡", "0911222333", card_dummy),
            ("d1105678", "d1105678@mail.fcu.edu.tw", pwd, "林采辰", "0922333444", card_dummy),
            ("d1109999", "d1109999@mail.fcu.edu.tw", pwd, "劉宥君", "0933444555", card_dummy),
            ("d1108888", "d1108888@mail.fcu.edu.tw", pwd, "柯芊渝", "0944555666", card_dummy),
            ("d1107777", "d1107777@mail.fcu.edu.tw", pwd, "鍾沐庭", "0955666777", card_dummy),
        ]
        cursor.executemany(
            "INSERT INTO users (student_id, email, password_hash, name, phone, student_card_url) VALUES (?, ?, ?, ?, ?, ?)",
            users,
        )
        cursor.execute("INSERT INTO rides (user_id, type, start_point, destination, departure_time, seats, status) VALUES (1, 'offer', '逢甲大學', '台中高鐵站', '2026-06-25 14:00:00', 3, 'open')")
        cursor.execute("INSERT INTO rides (user_id, type, start_point, destination, departure_time, seats, status) VALUES (2, 'request', '逢甲大學', '台中高鐵站', '2026-06-25 14:30:00', 1, 'open')")
        cursor.execute("INSERT INTO rides (user_id, type, start_point, destination, departure_time, seats, status) VALUES (3, 'offer', '台中火車站', '逢甲大學', '2026-06-25 18:00:00', 4, 'open')")
        cursor.execute("INSERT INTO rides (user_id, type, start_point, destination, departure_time, seats, status) VALUES (4, 'request', '台中火車站', '逢甲大學', '2026-06-25 18:15:00', 2, 'open')")
        cursor.execute("INSERT INTO rides (user_id, type, start_point, destination, departure_time, seats, status) VALUES (1, 'offer', '逢甲大學', '台北車站', '2026-06-10 09:00:00', 3, 'completed')")
        cursor.execute("INSERT INTO rides (user_id, type, start_point, destination, departure_time, seats, status) VALUES (5, 'request', '逢甲大學', '台北車站', '2026-06-10 09:00:00', 1, 'completed')")
        cursor.execute("INSERT INTO matches (driver_ride_id, passenger_ride_id, status) VALUES (5, 6, 'completed')")
        cursor.execute("INSERT INTO ratings (match_id, evaluator_id, evaluatee_id, stars, comment) VALUES (1, 5, 1, 5, '司機開車非常穩，準時碰面，大推！')")
        cursor.execute("INSERT INTO notifications (user_id, message, is_read) VALUES (1, '歡迎使用逢甲大學生共乘平台！', 0)")
        conn.commit()

def start_tunnel(port=5000):
    """以 subprocess 啟動 cloudflared tunnel 並印出公開 URL"""
    cf_path = find_cloudflared()
    if not cf_path:
        print("[!] 找不到 cloudflared.exe，請先執行一次 start_public_cf.py 或手動下載。")
        return

    print(f"[*] 使用 cloudflared: {cf_path}")
    proc = subprocess.Popen(
        [cf_path, "tunnel", "--url", f"http://localhost:{port}"],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
    )

    url_found = False
    for line in proc.stdout:
        sys.stdout.write(line)
        sys.stdout.flush()
        if not url_found:
            match = re.search(r"https://[a-z0-9\-]+\.trycloudflare\.com", line)
            if match:
                url = match.group(0)
                url_found = True
                print("\n" + "=" * 60)
                print("  公開網址（所有人都可以點開）：")
                print(f"\n     >>> {url} <<<\n")
                print("  測試帳號（密碼均為 password123）：")
                print("    周佳叡 d1101234 / 林采辰 d1105678")
                print("    劉宥君 d1109999 / 柯芊渝 d1108888 / 鍾沐庭 d1107777")
                print("=" * 60 + "\n")

if __name__ == "__main__":
    app = create_app()
    print("Initializing database...")
    init_db(app)
    seed_data()
    print("Database ready.\n")

    # 在背景執行 tunnel
    t = threading.Thread(target=start_tunnel, args=(5000,), daemon=True)
    t.start()

    print("Starting Flask on port 5000...")
    print("(Cloudflare tunnel URL will appear above in a few seconds)\n")
    app.run(port=5000, debug=False, use_reloader=False)
