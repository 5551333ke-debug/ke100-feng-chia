# 逢甲大學生搭車共乘平台 流程圖設計 (FLOWCHART)

## 1. 使用者操作流程 (User Flow)

此流程圖展示學生從註冊、登入系統，到發布行程、參與匹配、申請共乘、完成行程與留下評價的完整旅程。

```mermaid
flowchart TD
    Start([開啟網站]) --> CheckAuth{是否已登入？}
    CheckAuth -->|否| Login[登入頁面]
    Login --> Register{無帳號？}
    Register -->|是| RegForm[學號信箱註冊驗證]
    RegForm --> Login
    Register -->|否| Login
    CheckAuth -->|是| Dashboard[共乘大廳 Dashboard]
    
    Dashboard --> Action{執行什麼操作？}
    
    %% 行程發布與管理
    Action -->|發布行程| CreateRide[填寫行程表單]
    CreateRide -->|時間/空位防呆驗證| SaveRide[儲存行程至 DB]
    SaveRide --> Dashboard
    
    %% 匹配共乘
    Action -->|查看我的行程與匹配| MatchPage[匹配推薦頁面]
    MatchPage -->|智慧推薦相似行程| ApplyMatch[點擊申請共乘]
    ApplyMatch --> NotifyOwner[發送通知給行程擁有者]
    
    %% 處理申請與完成
    Action -->|查看通知中心| ViewNotification[瀏覽通知列表]
    ViewNotification -->|同意共乘申請| ConfirmMatch[接受申請，更新為 matched]
    ConfirmMatch --> NotifyUser[發送通知：匹配成功]
    
    %% 結案與評價
    Action -->|查看行程詳情| RideDetail[行程詳情頁面]
    RideDetail -->|已抵達/完成共乘| CompleteRide[標記行程為 completed]
    CompleteRide --> RatingForm[填寫星等與評論]
    RatingForm --> ProfileUpdate[更新使用者平均星等與評語]
    ProfileUpdate --> End([共乘結束])
```

---

## 2. 系統序列圖 (Sequence Diagram)

此圖描述「乘客申請共乘」、「司機接受申請」到「即時通知發送」的資料流向。

### 乘客申請共乘資料流
```mermaid
sequenceDiagram
    actor Passenger as 乘客瀏覽器
    participant Route as Flask Route
    participant Model as Match & Notification Model
    participant DB as SQLite 資料庫

    Passenger->>Route: POST /rides/matches/<id>/apply
    Route->>Model: Match.create(driver_ride_id, passenger_ride_id)
    Model->>DB: INSERT INTO matches (status='pending')
    DB-->>Model: 回傳 match_id
    Route->>Model: Notification.send(driver_id, '有新的共乘申請！')
    Model->>DB: INSERT INTO notifications (message, is_read=0)
    DB-->>Route: 成功
    Route-->>Passenger: 重導向至 /rides 並以 Flash Message 顯示成功
```

### 司機即時輪詢通知資料流
```mermaid
sequenceDiagram
    actor Driver as 司機瀏覽器 (JS Polling)
    participant Route as Flask Route (/notifications/poll)
    participant Model as Notification Model
    participant DB as SQLite 資料庫

    loop 每 5 秒一次
        Driver->>Route: GET /notifications/poll
        Route->>Model: Notification.get_unread(driver_id)
        Model->>DB: SELECT * FROM notifications WHERE is_read=0
        DB-->>Model: 回傳未讀列表
        Model-->>Route: 轉為 JSON 格式
        Route-->>Driver: JSON 資料 (含有 '有新的共乘申請！')
        Note over Driver: JS 檢測到新通知，渲染 Toast 提示與標記數
    end
```

---

## 3. 功能清單與 URL 對照表

| 功能模組 | 操作名稱 | HTTP 方法 | URL 路徑 | 對應模板 / 響應 |
| --- | --- | --- | --- | --- |
| **會員管理** | 登入頁面 | GET | `/auth/login` | `auth/login.html` |
| | 執行登入 | POST | `/auth/login` | 重導向至 `/` |
| | 註冊頁面 | GET | `/auth/register` | `auth/register.html` |
| | 執行註冊 | POST | `/auth/register` | 重導向至 `/auth/login` |
| | 執行登出 | POST | `/auth/logout` | 重導向至 `/auth/login` |
| | 個人檔案 | GET | `/auth/profile` | `auth/profile.html` |
| **行程管理** | 共乘大廳 | GET | `/` | `rides/index.html` |
| | 發布行程頁 | GET | `/rides/new` | `rides/create.html` |
| | 執行發布 | POST | `/rides/new` | 重導向至 `/` |
| | 編輯行程頁 | GET | `/rides/<id>/edit` | `rides/create.html` (帶入舊值) |
| | 執行編輯 | POST | `/rides/<id>/edit` | 重導向至 `/` |
| | 取消/刪除行程| POST | `/rides/<id>/delete` | 重導向至 `/` |
| | 行程詳情頁 | GET | `/rides/<id>` | `rides/detail.html` |
| **智慧匹配** | 匹配推薦頁 | GET | `/rides/<id>/matches` | `rides/matches.html` |
| | 申請共乘 | POST | `/rides/matches/<id>/apply` | 重導向至 `/rides/<id>` |
| | 接受共乘申請 | POST | `/rides/matches/<id>/accept` | 重導向至 `/` |
| | 拒絕共乘申請 | POST | `/rides/matches/<id>/reject` | 重導向至 `/` |
| | 標記共乘完成 | POST | `/rides/<id>/complete` | 重導向至 `/rides/<id>` |
| **即時通知** | 讀取所有通知 | GET | `/notifications` | `base.html` 內的側欄渲染 |
| | 輪詢未讀通知 | GET | `/notifications/poll` | JSON 格式未讀通知列表 |
| | 標記通知已讀 | POST | `/notifications/<id>/read` | JSON 成功響應 |
| **評分機制** | 提交星等與評價| POST | `/ratings/submit` | 重導向至 `/auth/profile` |
