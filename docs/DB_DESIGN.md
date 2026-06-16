# 逢甲大學生搭車共乘平台 資料庫設計 (DB_DESIGN)

## 1. ER 圖 (實體關係圖)

以下使用 Mermaid `erDiagram` 展示資料表間的關聯。使用者可以發布多個行程，行程之間可以產生多對多的匹配關係，同時使用者在匹配完成後可撰寫評價，並且在狀態變更時接收多個通知。

```mermaid
erDiagram
    USERS ||--o{ RIDES : "發布"
    USERS ||--o{ NOTIFICATIONS : "接收"
    USERS ||--o{ RATINGS : "給予評價 (evaluator)"
    USERS ||--o{ RATINGS : "收到評價 (evaluatee)"
    RIDES ||--o{ MATCHES : "對應 offer 行程"
    RIDES ||--o{ MATCHES : "對應 request 行程"
    MATCHES ||--o| RATINGS : "結案評價"
    
    USERS {
        int id PK
        string student_id "學號 (唯一)"
        string email "逢甲學校信箱"
        string password_hash "密碼雜湊值"
        string name "姓名"
        string phone "聯絡電話"
        string student_card_url "學生證照片網址"
        datetime created_at
    }

    RIDES {
        int id PK
        int user_id FK "發布者 ID"
        string type "行程類型 (offer:司機 / request:乘客)"
        string start_point "出發地"
        string destination "目的地"
        datetime departure_time "出發時間"
        int seats "空位數/乘車人數"
        string status "狀態 (open/matched/completed/cancelled)"
        datetime created_at
    }

    MATCHES {
        int id PK
        int driver_ride_id FK "司機行程 ID"
        int passenger_ride_id FK "乘客行程 ID"
        string status "匹配狀態 (pending/accepted/rejected/completed)"
        datetime created_at
    }

    NOTIFICATIONS {
        int id PK
        int user_id FK "接收者 ID"
        string message "通知訊息內容"
        int is_read "已讀狀態 (0:未讀, 1:已讀)"
        datetime created_at
    }

    RATINGS {
        int id PK
        int match_id FK "對應匹配 ID"
        int evaluator_id FK "評價者 ID"
        int evaluatee_id FK "受評者 ID"
        int stars "星等 (1-5)"
        string comment "文字評語"
        datetime created_at
    }
```

---

## 2. 資料表詳細說明

### `users` (使用者資料表)
| 欄位名稱 | 資料型別 | 屬性 | 說明 |
| --- | --- | --- | --- |
| `id` | INTEGER | PRIMARY KEY, AUTOINCREMENT | 流水號 |
| `student_id` | TEXT | UNIQUE, NOT NULL | 學號 (例如 d1101234) |
| `email` | TEXT | UNIQUE, NOT NULL | 逢甲信箱 (@fcu.edu.tw 或 @mail.fcu.edu.tw) |
| `password_hash` | TEXT | NOT NULL | 雜湊後密碼 |
| `name` | TEXT | NOT NULL | 姓名 |
| `phone` | TEXT | NOT NULL | 電話，方便共乘時聯繫 |
| `student_card_url` | TEXT | | 學生證照片連結網址 |
| `created_at` | TEXT | DEFAULT CURRENT_TIMESTAMP | 帳號創立時間 |

### `rides` (共乘行程資料表)
| 欄位名稱 | 資料型別 | 屬性 | 說明 |
| --- | --- | --- | --- |
| `id` | INTEGER | PRIMARY KEY, AUTOINCREMENT | 流水號 |
| `user_id` | INTEGER | FOREIGN KEY (users.id), NOT NULL | 行程發布者 ID |
| `type` | TEXT | NOT NULL | 行程類別：`offer` (司機提供空位), `request` (乘客尋找司機) |
| `start_point` | TEXT | NOT NULL | 出發地點 |
| `destination` | TEXT | NOT NULL | 目的地點 |
| `departure_time` | TEXT | NOT NULL | 出發時間 (儲存為 ISO YYYY-MM-DD HH:MM 格式) |
| `seats` | INTEGER | NOT NULL | `type=offer` 為剩餘空位，`type=request` 為乘車人數 |
| `status` | TEXT | NOT NULL | 狀態：`open` (開啟中), `matched` (已媒合), `completed` (已結束), `cancelled` (已取消) |
| `created_at` | TEXT | DEFAULT CURRENT_TIMESTAMP | 建立時間 |

### `matches` (共乘匹配與申請資料表)
| 欄位名稱 | 資料型別 | 屬性 | 說明 |
| --- | --- | --- | --- |
| `id` | INTEGER | PRIMARY KEY, AUTOINCREMENT | 流水號 |
| `driver_ride_id`| INTEGER | FOREIGN KEY (rides.id), NOT NULL | 司機行程 ID |
| `passenger_ride_id`| INTEGER | FOREIGN KEY (rides.id), NOT NULL | 乘客行程 ID |
| `status` | TEXT | NOT NULL | 狀態：`pending` (審核中), `accepted` (已接受), `rejected` (已拒絕), `completed` (已完成) |
| `created_at` | TEXT | DEFAULT CURRENT_TIMESTAMP | 建立時間 |

### `notifications` (通知訊息資料表)
| 欄位名稱 | 資料型別 | 屬性 | 說明 |
| --- | --- | --- | --- |
| `id` | INTEGER | PRIMARY KEY, AUTOINCREMENT | 流水號 |
| `user_id` | INTEGER | FOREIGN KEY (users.id), NOT NULL | 接收通知的使用者 ID |
| `message` | TEXT | NOT NULL | 通知內文 |
| `is_read` | INTEGER | DEFAULT 0, NOT NULL | 已讀狀態 (0: 未讀, 1: 已讀) |
| `created_at` | TEXT | DEFAULT CURRENT_TIMESTAMP | 建立時間 |

### `ratings` (信任評價資料表)
| 欄位名稱 | 資料型別 | 屬性 | 說明 |
| --- | --- | --- | --- |
| `id` | INTEGER | PRIMARY KEY, AUTOINCREMENT | 流水號 |
| `match_id` | INTEGER | FOREIGN KEY (matches.id), NOT NULL | 對應的匹配事件 ID |
| `evaluator_id` | INTEGER | FOREIGN KEY (users.id), NOT NULL | 給出評分的人 ID |
| `evaluatee_id` | INTEGER | FOREIGN KEY (users.id), NOT NULL | 接受評分的人 ID |
| `stars` | INTEGER | CHECK (stars BETWEEN 1 AND 5), NOT NULL| 評分星等 (1 到 5 星) |
| `comment` | TEXT | | 文字說明與評論 |
| `created_at` | TEXT | DEFAULT CURRENT_TIMESTAMP | 評價時間 |
